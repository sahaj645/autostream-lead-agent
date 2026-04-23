"""
Unit tests for RAG retrieval.

Tests the retrieve function with various keywords and fallback scenarios.
"""

import pytest
from agent.rag import retrieve, load_knowledge_base


def test_retrieve_pricing_query():
    """Test retrieval with pricing-related query."""
    kb = load_knowledge_base()
    result = retrieve("how much does the pro plan cost", kb)
    
    assert "Pro" in result or "79" in result
    assert len(result) > 0


def test_retrieve_refund_query():
    """Test retrieval with refund policy query."""
    kb = load_knowledge_base()
    result = retrieve("refund policy", kb)
    
    assert "7 days" in result or "refund" in result.lower()
    assert len(result) > 0


def test_retrieve_feature_query():
    """Test retrieval with feature-related query."""
    kb = load_knowledge_base()
    result = retrieve("what features are included", kb)
    
    assert len(result) > 0


def test_retrieve_4k_query():
    """Test retrieval with 4K resolution query."""
    kb = load_knowledge_base()
    result = retrieve("can I export in 4K", kb)
    
    assert "4K" in result or "resolution" in result
    assert len(result) > 0


def test_retrieve_fallback():
    """Test that fallback returns product overview for unmatched query."""
    kb = load_knowledge_base()
    result = retrieve("hello world random query", kb)
    
    # Should return product overview
    assert "AutoStream" in result
    assert len(result) > 0


def test_retrieve_support_query():
    """Test retrieval with support-related query."""
    kb = load_knowledge_base()
    result = retrieve("what support do you offer", kb)
    
    assert "support" in result.lower() or "24/7" in result
    assert len(result) > 0


def test_retrieve_trial_query():
    """Test retrieval with trial-related query."""
    kb = load_knowledge_base()
    result = retrieve("do you have a free trial", kb)
    
    assert "trial" in result.lower() or "14" in result
    assert len(result) > 0
