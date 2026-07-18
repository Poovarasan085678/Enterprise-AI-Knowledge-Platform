import sys
import os
sys.path.append("/app")

from sqlalchemy.orm import Session
from app.models.chat import ChatSession, ChatMessage
from app.models.user import User
from app.core.logger import logger
from app.services.memory_service import (
    add_message_to_memory,
    get_short_term_memory,
    get_long_term_history,
)
from app.services.evaluation_service import save_evaluation


def get_or_create_session(
    session_id: int,
    user: User,
    db: Session,
    first_message: str = None,
) -> ChatSession:
    """Get existing session or create a new one."""
    if session_id:
        session = db.query(ChatSession).filter(
            ChatSession.id == session_id,
            ChatSession.user_id == user.id,
        ).first()
        if session:
            return session

    title = first_message[:50] + "..." if first_message and len(first_message) > 50 else (first_message or "New Chat")
    session = ChatSession(user_id=user.id, title=title)
    db.add(session)
    db.commit()
    db.refresh(session)
    logger.info(f"New chat session created: {session.id}")
    return session


def get_chat_history(session_id: int, db: Session) -> list:
    """Get all messages for a session as a list of dicts (full history from Postgres)."""
    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.created_at).all()

    return [{"role": msg.role, "content": msg.content} for msg in messages]


def save_messages(
    session_id: int,
    user_message: str,
    assistant_message: str,
    db: Session,
):
    """Save user and assistant messages to Postgres (long-term) and Redis (short-term)."""
    user_msg = ChatMessage(
        session_id=session_id,
        role="user",
        content=user_message,
    )
    assistant_msg = ChatMessage(
        session_id=session_id,
        role="assistant",
        content=assistant_message,
    )
    db.add(user_msg)
    db.add(assistant_msg)
    db.commit()
    logger.info(f"Messages saved for session {session_id}")

    add_message_to_memory(session_id, "user", user_message)
    add_message_to_memory(session_id, "assistant", assistant_message)


def process_chat(
    query: str,
    session_id: int,
    top_k: int,
    user: User,
    db: Session,
) -> dict:
    """
    Full chat processing pipeline:
    1. Get or create session
    2. Load memory: short-term (Redis) + long-term (Postgres)
    3. Run multi-agent pipeline (Router → Retriever → Reasoner → Critic)
    4. Save messages (both stores)
    5. Save evaluation record
    6. Return response
    """
    from agents.orchestrator import run_agent_pipeline

    session = get_or_create_session(session_id, user, db, query)

    long_term = get_long_term_history(session.id, db)
    short_term = get_short_term_memory(session.id)

    if not short_term:
        chat_history = get_chat_history(session.id, db)
    else:
        chat_history = long_term + short_term

    result = run_agent_pipeline(
        query=query,
        db=db,
        top_k=top_k,
        chat_history=chat_history,
    )

    save_messages(session.id, query, result["answer"], db)

    save_evaluation(
        db=db,
        session_id=session.id,
        query=query,
        answer=result["answer"],
        context_chunks=result.get("context_chunks", []),
        critique=result.get("critique"),
        latencies=result.get("latencies", {}),
    )

    return {
        "session_id": session.id,
        "query": query,
        "answer": result["answer"],
        "sources": result["sources"],
        "critique": result.get("critique"),
    }


def get_user_sessions(user: User, db: Session) -> list:
    """Get all chat sessions for a user."""
    sessions = db.query(ChatSession).filter(
        ChatSession.user_id == user.id
    ).order_by(ChatSession.created_at.desc()).all()
    return sessions


def get_session_messages(session_id: int, user: User, db: Session) -> list:
    """Get all messages for a specific session."""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == user.id,
    ).first()

    if not session:
        return []

    return db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.created_at).all()