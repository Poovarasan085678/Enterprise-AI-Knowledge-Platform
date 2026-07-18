import json
from typing import Any, Optional
from app.core.redis_client import get_redis
from app.core.logger import logger


class RedisCache:
    """
    Generic Redis caching layer. Reduces DB/compute load for
    frequently-accessed, slow-to-compute data.
    """

    def get(self, key: str) -> Optional[Any]:
        r = get_redis()
        if r is None:
            return None
        try:
            value = r.get(key)
            if value:
                logger.debug(f"Cache HIT: {key}")
                return json.loads(value)
            logger.debug(f"Cache MISS: {key}")
            return None
        except Exception as e:
            logger.warning(f"Cache get failed: {e}")
            return None

    def set(self, key: str, value: Any, ttl: int = 300) -> bool:
        r = get_redis()
        if r is None:
            return False
        try:
            r.setex(key, ttl, json.dumps(value, default=str))
            logger.debug(f"Cache SET: {key} (TTL: {ttl}s)")
            return True
        except Exception as e:
            logger.warning(f"Cache set failed: {e}")
            return False

    def delete(self, key: str) -> bool:
        r = get_redis()
        if r is None:
            return False
        try:
            r.delete(key)
            logger.debug(f"Cache DELETE: {key}")
            return True
        except Exception as e:
            logger.warning(f"Cache delete failed: {e}")
            return False

    def delete_pattern(self, pattern: str) -> int:
        r = get_redis()
        if r is None:
            return 0
        try:
            keys = r.keys(pattern)
            if keys:
                r.delete(*keys)
            logger.debug(f"Cache DELETE pattern: {pattern} ({len(keys)} keys)")
            return len(keys)
        except Exception as e:
            logger.warning(f"Cache delete pattern failed: {e}")
            return 0

    def get_stats(self) -> dict:
        r = get_redis()
        if r is None:
            return {"error": "Redis not connected"}
        try:
            info = r.info()
            return {
                "connected_clients": info.get("connected_clients"),
                "used_memory_human": info.get("used_memory_human"),
                "total_commands_processed": info.get("total_commands_processed"),
                "keyspace_hits": info.get("keyspace_hits"),
                "keyspace_misses": info.get("keyspace_misses"),
                "total_keys": r.dbsize(),
            }
        except Exception as e:
            return {"error": str(e)}

    def flush(self) -> bool:
        r = get_redis()
        if r is None:
            return False
        try:
            r.flushdb()
            logger.info("Cache flushed")
            return True
        except Exception as e:
            logger.warning(f"Cache flush failed: {e}")
            return False


cache = RedisCache()


def eval_summary_key() -> str:
    return "eval:summary"

def search_key(query: str, top_k: int) -> str:
    return f"search:{hash(query)}:{top_k}"

def doc_list_key(user_id: int) -> str:
    return f"docs:user:{user_id}"

def doc_chunks_key(doc_id: int) -> str:
    return f"chunks:doc:{doc_id}"