"""
LangGraph StateGraph definition for the AutoStream agent.

Builds the state machine with conditional intent routing,
RAG retrieval, and stateful lead collection flow.
Uses MemorySaver for cross-turn state persistence via thread_id.
"""

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from agent.state import AgentState
from agent.nodes import (
    classify_intent,
    rag_retrieval,
    handle_greeting,
    handle_inquiry,
    handle_lead,
)


def create_initial_state() -> AgentState:
    """
    Factory function to create a fresh agent state.
    
    Returns:
        Initialized AgentState with empty messages and default values.
    """
    return {
        "messages": [],
        "intent": "unknown",
        "lead_data": {"name": None, "email": None, "platform": None},
        "lead_captured": False,
        "awaiting_field": None,
        "rag_context": "",
    }


def route_intent(state: AgentState) -> str:
    """
    Conditional edge router based on classified intent.
    
    Args:
        state: Current agent state with intent field populated.
        
    Returns:
        Next node name: "handle_greeting", "handle_lead", or "rag_retrieval".
    """
    intent = state.get("intent", "inquiry")
    
    if intent == "greeting":
        return "handle_greeting"
    elif intent == "high_intent":
        return "handle_lead"
    else:
        return "rag_retrieval"


def build_graph() -> tuple:
    """
    Build and compile the LangGraph StateGraph with MemorySaver.
    
    Returns:
        Tuple of (compiled_app, create_initial_state function).
    """
    # Create the graph
    graph = StateGraph(AgentState)
    
    # Add all nodes
    graph.add_node("classify_intent", classify_intent)
    graph.add_node("rag_retrieval", rag_retrieval)
    graph.add_node("handle_greeting", handle_greeting)
    graph.add_node("handle_inquiry", handle_inquiry)
    graph.add_node("handle_lead", handle_lead)
    
    # Set entry point
    graph.set_entry_point("classify_intent")
    
    # Add conditional edge from classify_intent
    graph.add_conditional_edges("classify_intent", route_intent)
    
    # Add terminal edges
    graph.add_edge("rag_retrieval", "handle_inquiry")
    graph.add_edge("handle_greeting", END)
    graph.add_edge("handle_inquiry", END)
    graph.add_edge("handle_lead", END)
    
    # Compile with MemorySaver for cross-turn persistence
    checkpointer = MemorySaver()
    app = graph.compile(checkpointer=checkpointer)
    
    return app, create_initial_state


# Build the graph once at module import
app, create_initial_state = build_graph()
