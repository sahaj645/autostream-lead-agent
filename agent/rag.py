"""
RAG pipeline for AutoStream knowledge base retrieval.

Implements keyword-based retrieval (no vector DB) from knowledge_base.json.
Loaded once at module level for efficiency; provides retrieve() function
to inject context into LLM prompts without hallucination.
"""

import json
import os
from pathlib import Path


# Module-level cache for knowledge base (loaded once)
_KB_CACHE: dict | None = None


def load_knowledge_base(path: str = None) -> dict:
    """
    Load knowledge base from JSON file once.
    
    Args:
        path: Optional override path; defaults to data/knowledge_base.json.
        
    Returns:
        Parsed knowledge base dictionary.
        
    Raises:
        FileNotFoundError: If knowledge_base.json not found.
        json.JSONDecodeError: If JSON is malformed.
    """
    global _KB_CACHE
    
    if _KB_CACHE is not None:
        return _KB_CACHE
    
    if path is None:
        # Auto-resolve relative to this module's directory
        module_dir = Path(__file__).parent.parent
        path = module_dir / "data" / "knowledge_base.json"
    
    with open(path, "r", encoding="utf-8") as f:
        _KB_CACHE = json.load(f)
    
    return _KB_CACHE


def retrieve(query: str, kb: dict = None) -> str:
    """
    Keyword-based RAG retrieval from knowledge base.
    
    Matches query against predefined keywords and returns relevant KB sections.
    Falls back to product overview if no keywords match.
    
    Args:
        query: User query string to match against KB.
        kb: Knowledge base dict (defaults to loaded cache).
        
    Returns:
        Plain text summary (≤300 tokens) suitable for LLM system prompt injection.
    """
    if kb is None:
        kb = load_knowledge_base()
    
    query_lower = query.lower()
    
    # Define keyword groups and their handlers
    keywords = {
        # Pricing keywords
        ("price", "cost", "plan", "basic", "pro"): lambda: _summarize_pricing(kb),
        # Feature keywords
        ("feature", "caption", "4k", "720p", "resolution", "unlimited"): lambda: _summarize_features(kb),
        # Support keywords
        ("support", "help", "assistance"): lambda: _summarize_support(kb),
        # Policy keywords
        ("refund", "policy", "trial", "return"): lambda: _summarize_policies(kb),
    }
    
    # Check each keyword group
    for keyword_group, handler in keywords.items():
        if any(kw in query_lower for kw in keyword_group):
            return handler()
    
    # Fallback: return product overview
    return _product_overview(kb)


def _summarize_pricing(kb: dict) -> str:
    """Generate pricing summary from knowledge base."""
    pricing_text = f"AutoStream Plans:\n"
    for plan in kb["plans"]:
        pricing_text += (
            f"- {plan['name']}: ${plan['price_monthly']}/month, "
            f"{plan['videos_per_month']} videos/month, "
            f"{plan['max_resolution']} max resolution\n"
        )
    return pricing_text


def _summarize_features(kb: dict) -> str:
    """Generate features summary from knowledge base."""
    features_text = "AutoStream Features by Plan:\n"
    for plan in kb["plans"]:
        features_text += f"- {plan['name']}: {', '.join(plan['features'])}\n"
    return features_text


def _summarize_support(kb: dict) -> str:
    """Generate support summary from knowledge base."""
    support_text = f"Support Policy:\n{kb['policies']['support_policy']}\n"
    for plan in kb["plans"]:
        support_text += f"- {plan['name']}: {plan['support']}\n"
    return support_text


def _summarize_policies(kb: dict) -> str:
    """Generate policies summary from knowledge base."""
    policies = kb["policies"]
    return (
        f"AutoStream Policies:\n"
        f"- Refund: {policies['refund_policy']}\n"
        f"- Support: {policies['support_policy']}\n"
        f"- Trial: {policies['trial']}\n"
    )


def _product_overview(kb: dict) -> str:
    """Generate product overview fallback."""
    return (
        f"{kb['product']}: {kb['tagline']}\n"
        f"Plans: {', '.join([p['name'] for p in kb['plans']])}\n"
        f"Trial: {kb['policies']['trial']}"
    )
