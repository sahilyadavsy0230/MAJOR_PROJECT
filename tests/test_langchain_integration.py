"""
Tests for LangChain Integration in Prashant Group Management System.
Verifies:
1. LangChain Groq LLM initialization
2. LangChain LCEL RAG Chat Execution
3. LangChain Schema-Prompted SQL Generation
4. LangChain API Status Endpoint
"""

import pytest
from unittest.mock import MagicMock, patch
from backend.app.services.langchain_service import (
    get_langchain_llm,
    execute_langchain_rag_chat,
    execute_langchain_sql_generation
)
from backend.main import app
from fastapi.testclient import TestClient

client = TestClient(app)


def test_langchain_status_endpoint():
    """Verify that LangChain status endpoint returns valid framework metadata."""
    resp = client.get("/api/v1/ai/langchain/status")
    assert resp.status_code == 200
    data = resp.json()
    assert data["framework"] == "LangChain"
    assert "LCEL RAG Pipeline" in data["features"][0]
    assert data["status"] in ("ready", "offline_fallback")


def test_langchain_llm_instantiation():
    """Verify LangChain Groq LLM factory returns ChatGroq or None when unconfigured."""
    llm = get_langchain_llm()
    # If API key is present in .env, llm is an instance of ChatGroq
    if llm is not None:
        assert hasattr(llm, "invoke")
        assert "groq" in type(llm).__name__.lower() or "chat" in type(llm).__name__.lower()


def test_langchain_rag_chat_execution():
    """Verify that LangChain LCEL RAG executes and returns structured output."""
    res = execute_langchain_rag_chat(
        user_message="What jobs are open at Prashant Group?",
        context="Open positions: CNC Machine Operator at Baramati MIDC, Warehouse Helper at Amazon FC.",
        user_role="Candidate"
    )
    assert "success" in res
    assert "framework" in res
    assert res["framework"] == "langchain"
    if res["success"]:
        assert len(res["answer"]) > 0


def test_langchain_sql_generation():
    """Verify that LangChain SQL chain parses schema and generates DQL."""
    schema = "Table users (id INT, email VARCHAR, role VARCHAR); Table jobs (id INT, title VARCHAR, vacancies INT);"
    res = execute_langchain_sql_generation(
        natural_language_question="Show all jobs with more than 5 vacancies",
        schema_context=schema
    )
    assert "framework" in res
    assert res["framework"] == "langchain"
    if res["success"]:
        assert "SELECT" in res["sql"].upper()
