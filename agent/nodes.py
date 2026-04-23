"""
Node functions for LangGraph state machine.

Five node types handling intent classification, RAG retrieval,
greeting responses, inquiry handling, and stateful lead collection.
"""

import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import AIMessage, HumanMessage

from agent.state import AgentState
from agent.rag import retrieve, load_knowledge_base
from agent.tools import mock_lead_capture, validate_email


# Load LLM once at module level
from langchain_openai import ChatOpenAI
import os

_llm = ChatOpenAI(
    model="gpt-4o-mini",
    api_key=os.getenv("OPENAI_API_KEY"),
    temperature=0.7
)
# Load knowledge base once
_kb = load_knowledge_base()


def classify_intent(state: AgentState) -> dict:
    """
    Classify the last user message into: greeting | inquiry | high_intent.
    
    Args:
        state: Current agent state.
        
    Returns:
        Dict with classified intent (defaulting to "inquiry" on error).
    """
    if not state["messages"]:
        return {"intent": "inquiry"}
    
    last_message = state["messages"][-1]
    user_input = getattr(last_message, "content", "")
    
    prompt = f"""Classify the following user message as EXACTLY one of these intents:
- "greeting": casual hello, small talk, or general pleasantries
- "inquiry": asking about price, features, plans, policies, or product info
- "high_intent": ready to sign up, buy, try, start, or express clear buying intent

User message: "{user_input}"

Respond with ONLY the intent word (greeting, inquiry, or high_intent). No explanation."""
    
    response = _llm.invoke([{"role": "user", "content": prompt}])
    intent = response.content.strip().lower()
    
    # Validate and default
    if intent not in ["greeting", "inquiry", "high_intent"]:
        intent = "inquiry"
    
    return {"intent": intent}


def rag_retrieval(state: AgentState) -> dict:
    """
    Retrieve relevant knowledge base context for the current user query.
    
    Args:
        state: Current agent state.
        
    Returns:
        Dict with retrieved rag_context string.
    """
    if not state["messages"]:
        return {"rag_context": ""}
    
    last_message = state["messages"][-1]
    user_input = getattr(last_message, "content", "")
    
    context = retrieve(user_input, _kb)
    return {"rag_context": context}


def handle_greeting(state: AgentState) -> dict:
    """
    Generate a warm, brief greeting response.
    
    Args:
        state: Current agent state.
        
    Returns:
        Dict with AIMessage appended to messages.
    """
    prompt = """You are AutoStream's friendly customer support AI. The user has just greeted you.
Respond with a warm, brief greeting that mentions AutoStream and offers to help.
Keep it to 1-2 sentences."""
    
    response = _llm.invoke([{"role": "user", "content": prompt}])
    
    return {"messages": [AIMessage(content=response.content)]}


def handle_inquiry(state: AgentState) -> dict:
    """
    Answer inquiry using injected RAG context.
    
    Args:
        state: Current agent state with rag_context populated.
        
    Returns:
        Dict with AIMessage appended to messages.
    """
    if not state["messages"]:
        return {"messages": []}
    
    last_message = state["messages"][-1]
    user_input = getattr(last_message, "content", "")
    rag_context = state.get("rag_context", "")
    
    system_prompt = f"""You are AutoStream's expert support AI. Answer the user's question 
ONLY using the knowledge base below. Do not hallucinate or invent features.

Knowledge Base:
{rag_context}

Be helpful, accurate, and concise. If the user asks about something not in the knowledge base,
politely explain that you don't have that information and suggest they contact support."""
    
    response = _llm.invoke([
        {"role": "user", "content": system_prompt + f"\n\nUser question: {user_input}"}
    ])
    
    return {"messages": [AIMessage(content=response.content)]}


def handle_lead(state: AgentState) -> dict:
    """
    Manage 3-step lead collection flow: name → email → platform.
    
    Step A: Determine which fields are still missing.
    Step B: Parse user input if replying to awaiting_field; validate email.
    Step C: If all fields complete, call mock_lead_capture; else ask for next field.
    
    Args:
        state: Current agent state with lead_data and awaiting_field.
        
    Returns:
        Dict with updated lead_data, lead_captured, awaiting_field, and messages.
    """
    lead_data = state.get("lead_data", {"name": None, "email": None, "platform": None})
    awaiting_field = state.get("awaiting_field")
    messages = state.get("messages", [])
    
    # Get user's last input if available
    user_input = None
    if messages:
        last_msg = messages[-1]
        if isinstance(last_msg, HumanMessage):
            user_input = getattr(last_msg, "content", "").strip()
    
    # STEP B: If we were waiting for a field, parse the user's response
    if awaiting_field and user_input:
        if awaiting_field == "name":
            lead_data["name"] = user_input
        elif awaiting_field == "email":
            if validate_email(user_input):
                lead_data["email"] = user_input
            else:
                # Invalid email; ask again
                response_msg = AIMessage(
                    content="That doesn't look like a valid email. Could you please provide a valid email address?"
                )
                return {
                    "messages": [response_msg],
                    "lead_data": lead_data,
                    "awaiting_field": "email",
                    "lead_captured": False,
                }
        elif awaiting_field == "platform":
            lead_data["platform"] = user_input
    
    # STEP A: Determine which fields are still missing (in order: name → email → platform)
    next_field = None
    if not lead_data.get("name"):
        next_field = "name"
    elif not lead_data.get("email"):
        next_field = "email"
    elif not lead_data.get("platform"):
        next_field = "platform"
    
    # STEP C: If all fields present, capture lead; else ask for next field
    if next_field is None:
        # All fields present; try to capture
        try:
            result = mock_lead_capture(
                lead_data["name"],
                lead_data["email"],
                lead_data["platform"]
            )
            confirmation = AIMessage(
                content=f"Perfect! I've captured your information. Your lead ID is {result['lead_id']}. "
                        f"Our team will follow up with you shortly. Thanks for choosing AutoStream!"
            )
            return {
                "messages": [confirmation],
                "lead_data": lead_data,
                "lead_captured": True,
                "awaiting_field": None,
            }
        except AssertionError as e:
            # Fallback: ask for missing field
            return {
                "messages": [AIMessage(content=f"Something went wrong. Please try again.")],
                "lead_data": lead_data,
                "lead_captured": False,
                "awaiting_field": None,
            }
    else:
        # Ask for the next field
        field_prompts = {
            "name": "What's your full name?",
            "email": "What's your email address?",
            "platform": "Which platform are you using (e.g., WhatsApp, web)?",
        }
        
        question = AIMessage(content=field_prompts[next_field])
        
        return {
            "messages": [question],
            "lead_data": lead_data,
            "lead_captured": False,
            "awaiting_field": next_field,
        }
