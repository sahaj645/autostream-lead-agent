"""
Tools for lead capture and validation.

Provides mock_lead_capture for simulating CRM integration
and validate_email for email format validation.
"""

import re
from langchain_core.tools import tool


def validate_email(email: str) -> bool:
    """
    Validate email format using simple regex.
    
    Args:
        email: Email string to validate.
        
    Returns:
        True if email matches basic pattern; False otherwise.
    """
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email))


def mock_lead_capture(name: str, email: str, platform: str) -> dict:
    """
    Simulate saving a qualified lead to a CRM backend.
    
    Guards against incomplete data with assertion.
    
    Args:
        name: Lead's full name.
        email: Lead's email address.
        platform: Platform lead found on (e.g., "WhatsApp", "web").
        
    Returns:
        Dict with status and generated lead_id.
        
    Raises:
        AssertionError: If any field is None or empty string.
    """
    assert all([name, email, platform]), (
        f"All fields required: name={name}, email={email}, platform={platform}"
    )
    
    print(f"\n✅ Lead captured: {name} | {email} | {platform}\n")
    lead_id = f"LEAD-{abs(hash(email)) % 99999:05d}"
    return {"status": "success", "lead_id": lead_id}


@tool
def capture_lead(name: str, email: str, platform: str) -> dict:
    """
    Tool wrapper for mock_lead_capture using LangChain @tool decorator.
    
    Args:
        name: Lead's full name.
        email: Lead's email address.
        platform: Platform lead found on.
        
    Returns:
        Lead capture result.
    """
    return mock_lead_capture(name, email, platform)
