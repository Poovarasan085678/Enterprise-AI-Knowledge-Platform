import redis
from app.core.config import settings
from app.core.logger import logger

_redis_client = None


def get_redis():
    """Singleton Redis connection."""
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            decode_responses=True,  # returns str, not bytes
        )
        try:
            _redis_client.ping()
            logger.info("Connected to Redis")
        except redis.ConnectionError as e:
            logger.error(f"Redis connection failed: {e}")
    return _redis_client