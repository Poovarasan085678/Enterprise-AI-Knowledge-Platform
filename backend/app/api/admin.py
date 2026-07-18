from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.api.deps import get_admin_user
from app.models.user import User
from app.models.document import Document
from app.models.chunk import Chunk
from app.models.embedding import Embedding
from app.models.chat import ChatSession, ChatMessage
from app.models.evaluation import Evaluation
from app.core.cache import cache

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/stats")
def platform_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    return {
        "users": db.query(User).count(),
        "documents": db.query(Document).count(),
        "chunks": db.query(Chunk).count(),
        "embeddings": db.query(Embedding).count(),
        "chat_sessions": db.query(ChatSession).count(),
        "chat_messages": db.query(ChatMessage).count(),
        "evaluations": db.query(Evaluation).count(),
    }


@router.get("/users")
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    users = db.query(User).all()
    return {
        "total": len(users),
        "users": [
            {
                "id": u.id,
                "email": u.email,
                "username": u.username,
                "role": u.role,
                "is_active": u.is_active,
                "created_at": u.created_at,
            }
            for u in users
        ]
    }


@router.patch("/users/{user_id}/deactivate")
def deactivate_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return {"error": "User not found"}
    user.is_active = False
    db.commit()
    return {"message": f"User {user.email} deactivated"}


@router.get("/document-summary")
def document_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    try:
        result = db.execute(text("SELECT * FROM document_summary")).fetchall()
        return {
            "total": len(result),
            "documents": [dict(row._mapping) for row in result]
        }
    except Exception as e:
        return {"error": str(e), "message": "Run docker compose up to create views"}


@router.get("/user-activity")
def user_activity(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    try:
        result = db.execute(text("SELECT * FROM user_activity")).fetchall()
        return {
            "total": len(result),
            "users": [dict(row._mapping) for row in result]
        }
    except Exception as e:
        return {"error": str(e), "message": "Run docker compose up to create views"}


@router.get("/cache/stats")
def cache_stats(
    current_user: User = Depends(get_admin_user),
):
    """Get Redis cache statistics."""
    return cache.get_stats()


@router.delete("/cache/flush")
def flush_cache(
    current_user: User = Depends(get_admin_user),
):
    """Clear all cache — admin only."""
    cache.flush()
    return {"message": "Cache flushed successfully"}