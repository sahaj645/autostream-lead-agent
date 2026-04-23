"""
AgentState TypedDict definition for LangGraph state management.

Defines the complete state schema flowing through all agent nodes,
including message history, classification, lead data, and RAG context.
"""

from typing import Annotated
from typing_extensions import TypedDict

from langchain_core.messages import BaseMessage

class AgentState(TypedDict):
    """
    Complete agent state for the LangGraph state machine.
    
    Attributes:
        messages: Conversation history with reducer to merge new messages.
        intent: Classified intent from "greeting", "inquiry", "high_intent".
        lead_data: Dictionary with name, email, platform (all str|None).
        lead_captured: Flag indicating if mock_lead_capture has been called.
        awaiting_field: Current field being requested from user (if any).
        rag_context: Retrieved knowledge base context for current turn.
    """
    messages: list[BaseMessage]
    intent: str
    lead_data: dict  # {"name": str|None, "email": str|None, "platform": str|None}
    lead_captured: bool
    awaiting_field: str | None
    rag_context: str
