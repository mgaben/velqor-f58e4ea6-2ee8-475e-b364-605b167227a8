"""
Caching utilities for the Movie AI API.

Implements semantic caching using Redis for LLM responses.
Gracefully falls back if Redis is unavailable.
"""

from typing import Optional
from app.utils.logger import setup_logger
from config.settings import (
    ENABLE_SEMANTIC_CACHE,
    REDIS_URL,
    CACHE_TTL,
    SEMANTIC_SIMILARITY_THRESHOLD,
    LLM_PROVIDER,
    OPENAI_API_KEY
)

logger = setup_logger(__name__)

# Global cache instance
_semantic_cache = None
_cache_initialized = False


def setup_semantic_cache() -> Optional[object]:
    """
    Set up semantic caching for LLM calls using Redis.

    Returns:
        Cache instance if successful, None if disabled or failed
    """
    global _semantic_cache, _cache_initialized

    # Return existing cache if already initialized
    if _cache_initialized:
        return _semantic_cache

    # Check if semantic caching is enabled
    if not ENABLE_SEMANTIC_CACHE:
        logger.info("[Cache] Semantic caching is disabled (ENABLE_SEMANTIC_CACHE=false)")
        _cache_initialized = True
        return None

    try:
        logger.info("[Cache] Initializing semantic cache with Redis...")
        logger.info(f"[Cache] Redis URL: {REDIS_URL}")
        logger.info(f"[Cache] Similarity threshold: {SEMANTIC_SIMILARITY_THRESHOLD}")

        # Import Redis and LangChain caching modules
        import redis
        from langchain_core.globals import set_llm_cache
        from langchain_community.cache import RedisSemanticCache
        from langchain_openai import OpenAIEmbeddings

        # Test Redis connection
        redis_client = redis.from_url(REDIS_URL)
        redis_client.ping()
        logger.info("[Cache] ✅ Redis connection successful")

        # Set up embeddings for semantic similarity
        # Use OpenAI embeddings if available, otherwise log warning
        if LLM_PROVIDER == "openai" and OPENAI_API_KEY:
            embeddings = OpenAIEmbeddings(openai_api_key=OPENAI_API_KEY)
            logger.info("[Cache] Using OpenAI embeddings for semantic similarity")
        else:
            logger.warning(
                "[Cache] OpenAI API key not configured. "
                "Semantic caching requires OpenAI embeddings. "
                "Continuing without semantic cache."
            )
            _cache_initialized = True
            return None

        # Create semantic cache
        # Note: TTL is not supported in RedisSemanticCache constructor
        # Cache entries will persist until manually cleared
        _semantic_cache = RedisSemanticCache(
            redis_url=REDIS_URL,
            embedding=embeddings,
            score_threshold=SEMANTIC_SIMILARITY_THRESHOLD
        )

        # Note: Cache is NOT set globally here to avoid cache collisions
        # It will be set temporarily only for intent detection
        logger.info("[Cache] ✅ Semantic cache instance created successfully")
        logger.info("[Cache] Cache will be used selectively for intent detection only")
        _cache_initialized = True

        return _semantic_cache

    except ImportError as e:
        logger.warning(f"[Cache] Required packages not installed: {e}")
        logger.warning("[Cache] Install with: pip install redis langchain-openai")
        logger.warning("[Cache] Continuing without semantic cache")
        _cache_initialized = True
        return None

    except redis.ConnectionError as e:
        logger.warning(f"[Cache] Redis connection failed: {e}")
        logger.warning("[Cache] Is Redis running? Start with: redis-server")
        logger.warning("[Cache] Continuing without semantic cache")
        _cache_initialized = True
        return None

    except Exception as e:
        logger.warning(f"[Cache] Failed to setup semantic cache: {e}")
        logger.warning("[Cache] Continuing without semantic cache")
        _cache_initialized = True
        return None


def get_cache_stats() -> dict:
    """
    Get cache statistics.

    Returns:
        Dictionary with cache stats
    """
    if not _semantic_cache:
        return {
            "enabled": False,
            "status": "disabled or unavailable"
        }

    try:
        import redis
        redis_client = redis.from_url(REDIS_URL)
        info = redis_client.info("stats")

        return {
            "enabled": True,
            "status": "active",
            "redis_connected": True,
            "keyspace_hits": info.get("keyspace_hits", 0),
            "keyspace_misses": info.get("keyspace_misses", 0),
            "total_commands": info.get("total_commands_processed", 0)
        }
    except Exception as e:
        logger.error(f"[Cache] Error getting cache stats: {e}")
        return {
            "enabled": True,
            "status": "error",
            "error": str(e)
        }


def clear_semantic_cache() -> bool:
    """
    Clear all entries from the semantic cache.

    Returns:
        True if successful, False otherwise
    """
    if not _semantic_cache:
        logger.warning("[Cache] Semantic cache not enabled, nothing to clear")
        return False

    try:
        import redis
        redis_client = redis.from_url(REDIS_URL)
        redis_client.flushdb()
        logger.info("[Cache] ✅ Semantic cache cleared successfully")
        return True
    except Exception as e:
        logger.error(f"[Cache] Error clearing cache: {e}")
        return False
