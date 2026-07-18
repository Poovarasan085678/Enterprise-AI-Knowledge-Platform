import redis
from fastapi import APIRouter
from sqlalchemy import text
from app.database import SessionLocal
from app.core.config import settings
from app.core.logger import logger

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/")
def health_check():
    return {"status": "healthy"}


@router.get("/detailed")
def detailed_health():
    health = {
        "api": "healthy",
        "database": "unknown",
        "redis": "unknown",
        "embedding_model": "unknown",
        "llm": "unknown",
    }

    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        health["database"] = "healthy"
    except Exception as e:
        health["database"] = f"unhealthy: {str(e)}"

    try:
        r = redis.Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT)
        r.ping()
        health["redis"] = "healthy"
    except Exception as e:
        health["redis"] = f"unhealthy: {str(e)}"

    try:
        from embeddings.embedding_model import get_model
        model = get_model()
        health["embedding_model"] = "healthy" if model else "not loaded"
    except Exception as e:
        health["embedding_model"] = f"unhealthy: {str(e)}"

    try:
        from llm.local_llm import get_llm
        llm = get_llm(settings.LLM_MODEL_PATH)
        health["llm"] = "healthy" if llm.is_loaded else "model file not found"
    except Exception as e:
        health["llm"] = f"unhealthy: {str(e)}"

    health["overall"] = "healthy" if all(v == "healthy" for v in health.values()) else "degraded"
    return health