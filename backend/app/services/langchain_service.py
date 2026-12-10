"""
LangChain Service Module for Prashant Group Workforce Recruitment & Management System.
Implements:
1. LangChain LCEL RAG Chatbot (Company Information, Job Recommendations, Onboarding Guide)
2. LangChain Text-to-SQL Query Generator with Schema Prompting
3. Unified Fallback and Memory handling.
"""

import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_groq import ChatGroq

from backend.app.config import settings

logger = logging.getLogger("langchain_service")


def get_langchain_llm(temperature: float = 0.3, max_tokens: int = 700) -> Optional[ChatGroq]:
    """Instantiate LangChain Groq Chat Model with fallback configuration."""
    api_key = getattr(settings, "GROQ_API_KEY", "").strip()
    if not api_key:
        logger.warning("GROQ_API_KEY not configured. LangChain running in offline/mock mode.")
        return None

    model_name = getattr(settings, "GROQ_MODEL", "qwen/qwen3.8-27b") or "qwen/qwen3.8-27b"
    try:
        return ChatGroq(
            api_key=api_key,
            model=model_name,
            temperature=temperature,
            max_tokens=max_tokens
        )
    except Exception as err:
        logger.error(f"Failed to initialize ChatGroq: {err}")
        return None


def execute_langchain_rag_chat(
    user_message: str,
    context: str,
    user_role: Optional[str] = "Visitor",
    system_instructions: Optional[str] = None
) -> Dict[str, Any]:
    """
    Executes a LangChain LCEL RAG pipeline:
    (PromptTemplate -> ChatGroq -> StrOutputParser)
    """
    llm = get_langchain_llm(temperature=0.3, max_tokens=650)
    if not llm:
        return {
            "success": False,
            "answer": "",
            "source": "offline_fallback",
            "framework": "langchain"
        }

    default_system = (
        "You are 'Prashant AI', the official AI assistant for Prashant Group India.\n"
        "Divisions: (1) Industrial Manpower & Staffing Solutions (Prashant Manpower Solutions Pvt. Ltd.)\n"
        "(2) Sustainable Electric Vehicles (EV L3/L5) manufactured at Baramati MIDC, Pune.\n\n"
        "Head Office: Dange Chowk, Thergaon, Pune. Facility: Baramati MIDC.\n"
        "Contacts: +91 95454 58624 | info@prashantgroupindia.in | https://prashantgroupindia.in/\n\n"
        "Guidelines:\n"
        "- Provide polite, structured, professional responses in English or Marathi based on user language.\n"
        "- Use the provided RETRIEVED CONTEXT below to answer accurately.\n"
        "- Recommend open jobs, registration steps, or contact info when relevant.\n\n"
        f"RETRIEVED KNOWLEDGE CONTEXT:\n{context}\n\n"
        f"CURRENT USER ROLE: {user_role or 'Visitor / Job Seeker'}"
    )

    system_prompt = system_instructions or default_system

    prompt_template = ChatPromptTemplate.from_messages([
        ("system", "{system_prompt}"),
        ("human", "{user_message}")
    ])

    # LangChain LCEL Chain Pipeline
    chain = prompt_template | llm | StrOutputParser()

    try:
        response_text = chain.invoke({
            "system_prompt": system_prompt,
            "user_message": user_message.strip()
        })
        
        # Clean potential think blocks
        import re
        clean_text = re.sub(r"<think>.*?</think>", "", response_text, flags=re.DOTALL).strip()
        return {
            "success": True,
            "answer": clean_text,
            "source": "langchain_groq_lcel",
            "framework": "langchain",
            "model": getattr(llm, "model_name", "groq-llm")
        }
    except Exception as err:
        logger.error(f"LangChain RAG invocation failed: {err}")
        return {
            "success": False,
            "error": str(err),
            "source": "langchain_error",
            "framework": "langchain"
        }


def execute_langchain_sql_generation(
    natural_language_question: str,
    schema_context: str
) -> Dict[str, Any]:
    """
    Executes LangChain LCEL chain to generate strict PostgreSQL DQL from natural language.
    """
    llm = get_langchain_llm(temperature=0.1, max_tokens=350)
    if not llm:
        return {
            "success": False,
            "sql": "",
            "framework": "langchain",
            "source": "offline"
        }

    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are a PostgreSQL expert for Prashant Group Management System.\n"
            "Generate ONLY a valid SQL SELECT query based on the database schema below.\n"
            "Rules:\n"
            "- Only generate SELECT statements (DQL).\n"
            "- Never generate INSERT, UPDATE, DELETE, DROP, or ALTER.\n"
            "- Return raw SQL only without markdown code blocks, backticks, or explanation.\n\n"
            "SCHEMA CONTEXT:\n{schema_context}"
        )),
        ("human", "{question}")
    ])

    chain = prompt | llm | StrOutputParser()

    try:
        raw_sql = chain.invoke({
            "schema_context": schema_context,
            "question": natural_language_question
        })
        clean_sql = raw_sql.strip().replace("```sql", "").replace("```", "").strip()
        return {
            "success": True,
            "sql": clean_sql,
            "framework": "langchain",
            "source": "langchain_sql_lcel"
        }
    except Exception as err:
        logger.error(f"LangChain SQL generation failed: {err}")
        return {
            "success": False,
            "error": str(err),
            "framework": "langchain"
        }
