import json
from typing import List, Dict
from app.core.redis_client import get_redis
from app.core.logger import logger

SHORT_TERM_LIMIT = 5           # last N messages kept in Redis
SHORT_TERM_TTL_SECONDS = 3600  # expire after 1 hour of inactivity


def _redis_key(session_id: int) -> str:
    return f"chat:session:{session_id}:messages"


def add_message_to_memory(session_id: int, role: str, content: str) -> None:
    """Push a message into short-term (Redis) memory. Keeps only the last N."""
    r = get_redis()
    if r is None:
        return

    key = _redis_key(session_id)
    message = json.dumps({"role": role, "content": content})

    try:
        r.rpush(key, message)
        r.ltrim(key, -SHORT_TERM_LIMIT, -1)
        r.expire(key, SHORT_TERM_TTL_SECONDS)
    except Exception as e:
        logger.error(f"Failed to write to Redis memory: {e}")


def get_short_term_memory(session_id: int) -> List[Dict[str, str]]:
    """Retrieve the last few messages for this session from Redis."""
    r = get_redis()
    if r is None:
        return []

    key = _redis_key(session_id)
    try:
        raw_messages = r.lrange(key, 0, -1)
        return [json.loads(m) for m in raw_messages]
    except Exception as e:
        logger.error(f"Failed to read from Redis memory: {e}")
        return []


def get_long_term_history(session_id: int, db) -> List[Dict[str, str]]:
    """
    Pull older messages (everything before the short-term window)
    from PostgreSQL — the durable, complete record.
    """
    from app.models.chat import ChatMessage

    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    if len(messages) <= SHORT_TERM_LIMIT:
        return []

    older = messages[:-SHORT_TERM_LIMIT]
    return [{"role": m.role, "content": m.content} for m in older]


def clear_session_memory(session_id: int) -> None:
    """Clear short-term memory for a session (e.g. explicit reset)."""
    r = get_redis()
    if r is None:
        return
    r.delete(_redis_key(session_id))