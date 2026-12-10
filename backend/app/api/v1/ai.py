"""
AI API Router:
1. Public / Multi-role Company Assistant with RAG (`/assistant/chat`)
2. Admin-Only AI Chat with Database (Text-to-SQL Analytics Assistant) (`/admin-sql/chat`)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from jose import JWTError, jwt

from backend.app.config import settings
from backend.app.database.session import get_db
from backend.app.models.user import User, UserRole
from backend.app.security.auth import get_current_user, get_current_active_user, oauth2_scheme
from backend.app.services.text_to_sql_service import (
    process_admin_question,
    get_conversation_history,
    clear_conversation_history
)
from backend.app.services.company_rag_service import ask_company_assistant

router = APIRouter()


class PublicChatRequest(BaseModel):
    message: str


class AdminSqlChatRequest(BaseModel):
    question: str


def get_optional_user(
    request: Request,
    header_token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """Extract user if valid auth token is present, otherwise gracefully return None."""
    actual_token = header_token or request.cookies.get("token")
    if not actual_token:
        return None
    try:
        payload = jwt.decode(actual_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if not email:
            return None
        return db.query(User).filter(User.email == email).first()
    except Exception:
        return None


def require_admin_user(current_user: User = Depends(get_current_active_user)) -> User:
    """Enforce strict admin authorization on Text-to-SQL endpoints."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: AI Database Analytics Assistant is strictly restricted to Admin users."
        )
    return current_user


# ─── 1. PUBLIC & MULTI-ROLE COMPANY ASSISTANT (RAG) ───────────

@router.post("/assistant/chat")
def public_ai_assistant(
    payload: PublicChatRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user)
):
    """
    Public and multi-role chatbot with RAG.
    Answers company queries, recommends jobs, guides candidates on registration & KYC.
    """
    msg = payload.message.strip()
    if not msg:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    role_str = current_user.role.value if (current_user and hasattr(current_user, "role")) else "Visitor"
    res = ask_company_assistant(db=db, message=msg, role=role_str)
    return res


# ─── 2. ADMIN-ONLY TEXT-TO-SQL CHAT WITH DATABASE ─────────────

@router.post("/admin-sql/chat")
def admin_sql_chat(
    payload: AdminSqlChatRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin_user)
):
    """
    Admin-only Conversational Text-to-SQL Assistant:
    1. Converts natural language question to PostgreSQL SELECT query using Llama 3.3.
    2. Enforces SQLGlot AST syntax and strict DQL-only validation.
    3. Validates table and column names against live database schema.
    4. Auto-corrects recoverable errors (up to 3 retries).
    5. Safely executes read-only query on PostgreSQL.
    6. Synthesizes human-readable natural language response.
    """
    q = payload.question.strip()
    if not q:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    result = process_admin_question(db=db, user_id=admin.id, question=q)
    return result


@router.get("/admin-sql/history")
def admin_sql_history(
    admin: User = Depends(require_admin_user)
):
    """Retrieve conversational chat history for the authenticated admin."""
    history = get_conversation_history(admin.id)
    return {"history": history}


# ─── 3. DEDICATED LANGCHAIN LCEL ENDPOINTS ───────────────────

@router.get("/langchain/status")
def langchain_status():
    """Returns LangChain framework configuration, active Groq LLM, and pipeline health."""
    from backend.app.services.langchain_service import get_langchain_llm
    llm = get_langchain_llm()
    is_ready = llm is not None
    return {
        "framework": "LangChain",
        "langchain_version": "1.2.13",
        "provider": "Groq",
        "model": getattr(settings, "GROQ_MODEL", "qwen/qwen3.8-27b"),
        "status": "ready" if is_ready else "offline_fallback",
        "features": [
            "LCEL RAG Pipeline (Prompt | ChatGroq | StrOutputParser)",
            "PostgreSQL Schema In-Context Text-to-SQL",
            "Bilingual Localization Support (Marathi & English)"
        ]
    }


@router.post("/langchain/chat")
def langchain_chat(
    payload: PublicChatRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user)
):
    """Direct LangChain LCEL RAG execution endpoint."""
    msg = payload.message.strip()
    if not msg:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    role_str = current_user.role.value if (current_user and hasattr(current_user, "role")) else "Visitor"
    res = ask_company_assistant(db=db, message=msg, role=role_str)
    res["framework"] = "LangChain LCEL"
    return res
