from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import (
    process_chat,
    get_user_sessions,
    get_session_messages,
)

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return process_chat(
        query=request.query,
        session_id=request.session_id,
        top_k=request.top_k,
        user=current_user,
        db=db,
    )


@router.get("/sessions")
def get_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sessions = get_user_sessions(current_user, db)
    return {"total": len(sessions), "sessions": sessions}


@router.get("/sessions/{session_id}/messages")
def get_messages(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    messages = get_session_messages(session_id, current_user, db)
    return {"total": len(messages), "messages": messages}