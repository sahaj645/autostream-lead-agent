"""
Unit tests for intent classification node.

Tests the classify_intent function with mocked LLM responses.
"""

import pytest
from unittest.mock import patch, MagicMock
from langchain_core.messages import HumanMessage

from agent.nodes import classify_intent
from agent.state import AgentState


def create_test_state(messages=None) -> AgentState:
    """Helper to create test state."""
    if messages is None:
        messages = []
    return {
        "messages": messages,
        "intent": "unknown",
        "lead_data": {"name": None, "email": None, "platform": None},
        "lead_captured": False,
        "awaiting_field": None,
        "rag_context": "",
    }


@patch("agent.nodes._llm")
def test_greeting_classified_correctly(mock_llm):
    """Test that greeting is correctly classified."""
    mock_llm.invoke.return_value = MagicMock(content="greeting")
    
    state = create_test_state(messages=[HumanMessage(content="Hello there!")])
    result = classify_intent(state)
    
    assert result["intent"] == "greeting"


@patch("agent.nodes._llm")
def test_inquiry_classified_correctly(mock_llm):
    """Test that inquiry is correctly classified."""
    mock_llm.invoke.return_value = MagicMock(content="inquiry")
    
    state = create_test_state(messages=[
        HumanMessage(content="How much does the Pro plan cost?")
    ])
    result = classify_intent(state)
    
    assert result["intent"] == "inquiry"


@patch("agent.nodes._llm")
def test_high_intent_classified_correctly(mock_llm):
    """Test that high_intent is correctly classified."""
    mock_llm.invoke.return_value = MagicMock(content="high_intent")
    
    state = create_test_state(messages=[
        HumanMessage(content="I want to sign up now!")
    ])
    result = classify_intent(state)
    
    assert result["intent"] == "high_intent"


@patch("agent.nodes._llm")
def test_unexpected_llm_response_defaults_to_inquiry(mock_llm):
    """Test that unexpected LLM response defaults to inquiry."""
    mock_llm.invoke.return_value = MagicMock(content="something_random")
    
    state = create_test_state(messages=[
        HumanMessage(content="Tell me about your product")
    ])
    result = classify_intent(state)
    
    assert result["intent"] == "inquiry"


def test_empty_messages_defaults_to_inquiry():
    """Test that empty message list defaults to inquiry."""
    state = create_test_state(messages=[])
    result = classify_intent(state)
    
    assert result["intent"] == "inquiry"
