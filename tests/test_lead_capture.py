"""
Unit tests for lead capture flow.

Tests the handle_lead node with partial/complete lead data,
email validation, and mock_lead_capture invocation.
"""

import pytest
from unittest.mock import patch, MagicMock
from langchain_core.messages import HumanMessage, AIMessage

from agent.nodes import handle_lead
from agent.tools import validate_email, mock_lead_capture
from agent.state import AgentState


def create_test_state(
    lead_data=None,
    awaiting_field=None,
    messages=None
) -> AgentState:
    """Helper to create test state with custom lead_data."""
    if lead_data is None:
        lead_data = {"name": None, "email": None, "platform": None}
    if messages is None:
        messages = []
    
    return {
        "messages": messages,
        "intent": "high_intent",
        "lead_data": lead_data,
        "lead_captured": False,
        "awaiting_field": awaiting_field,
        "rag_context": "",
    }


def test_lead_not_triggered_without_all_fields():
    """Test that lead capture is not triggered with only partial data."""
    state = create_test_state(
        lead_data={"name": "John Doe", "email": None, "platform": None},
        awaiting_field="email",
        messages=[HumanMessage(content="")]
    )
    
    result = handle_lead(state)
    
    assert result["lead_captured"] is False
    assert result["awaiting_field"] == "email"


@patch("agent.nodes.mock_lead_capture")
def test_lead_triggered_with_all_fields(mock_capture):
    """Test that lead capture is triggered when all fields present."""
    mock_capture.return_value = {"status": "success", "lead_id": "LEAD-12345"}
    
    state = create_test_state(
        lead_data={"name": "John Doe", "email": "john@example.com", "platform": "WhatsApp"},
        awaiting_field=None,
        messages=[HumanMessage(content="")]
    )
    
    result = handle_lead(state)
    
    assert result["lead_captured"] is True
    mock_capture.assert_called_once_with("John Doe", "john@example.com", "WhatsApp")


def test_lead_collection_name_first():
    """Test that name is requested first."""
    state = create_test_state(
        lead_data={"name": None, "email": None, "platform": None},
        awaiting_field=None,
        messages=[HumanMessage(content="I want to sign up")]
    )
    
    result = handle_lead(state)
    
    assert result["awaiting_field"] == "name"
    assert "name" in result["messages"][0].content.lower()


def test_lead_collection_email_second():
    """Test that email is requested after name."""
    state = create_test_state(
        lead_data={"name": "Jane Smith", "email": None, "platform": None},
        awaiting_field="name",
        messages=[HumanMessage(content="Jane Smith")]
    )
    
    result = handle_lead(state)
    
    assert result["lead_data"]["name"] == "Jane Smith"
    assert result["awaiting_field"] == "email"


def test_invalid_email_not_accepted():
    """Test that invalid email is rejected and field is re-requested."""
    state = create_test_state(
        lead_data={"name": "John Doe", "email": None, "platform": None},
        awaiting_field="email",
        messages=[HumanMessage(content="notanemail")]
    )
    
    result = handle_lead(state)
    
    assert result["lead_data"]["email"] is None
    assert result["awaiting_field"] == "email"
    assert "valid email" in result["messages"][0].content.lower()


def test_valid_email_accepted():
    """Test that valid email is accepted."""
    state = create_test_state(
        lead_data={"name": "John Doe", "email": None, "platform": None},
        awaiting_field="email",
        messages=[HumanMessage(content="john.doe@company.com")]
    )
    
    result = handle_lead(state)
    
    assert result["lead_data"]["email"] == "john.doe@company.com"
    assert result["awaiting_field"] == "platform"


def test_validate_email_valid_formats():
    """Test email validation with valid formats."""
    assert validate_email("user@example.com") is True
    assert validate_email("john.doe@company.co.uk") is True
    assert validate_email("test+tag@domain.org") is True


def test_validate_email_invalid_formats():
    """Test email validation with invalid formats."""
    assert validate_email("notanemail") is False
    assert validate_email("@example.com") is False
    assert validate_email("user@") is False
    assert validate_email("user @example.com") is False


def test_mock_lead_capture_success():
    """Test successful lead capture."""
    result = mock_lead_capture("John Doe", "john@example.com", "WhatsApp")
    
    assert result["status"] == "success"
    assert "LEAD-" in result["lead_id"]


def test_mock_lead_capture_guards_against_none():
    """Test that mock_lead_capture asserts on None values."""
    with pytest.raises(AssertionError):
        mock_lead_capture(None, "john@example.com", "WhatsApp")
    
    with pytest.raises(AssertionError):
        mock_lead_capture("John Doe", None, "WhatsApp")
    
    with pytest.raises(AssertionError):
        mock_lead_capture("John Doe", "john@example.com", None)


def test_mock_lead_capture_guards_against_empty_strings():
    """Test that mock_lead_capture asserts on empty strings."""
    with pytest.raises(AssertionError):
        mock_lead_capture("", "john@example.com", "WhatsApp")
