import time
import logging
from typing import Dict, Any, Optional
from app.config import settings

logger = logging.getLogger(__name__)

_QUERY_CACHE_INSTANCE: Optional["QueryCache"] = None


class QueryCache:
    """
    In-memory LRU query & embedding cache for DocuMind.
    Caches query vectors and repeat search results to optimize query throughput.
    """

    def __init__(self, max_size: int = 500, ttl_seconds: int = settings.CACHE_TTL_SECONDS):
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        # Mapping: cache_key -> (timestamp, data_payload)
        self.cache: Dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        if not settings.ENABLE_QUERY_CACHE or key not in self.cache:
            return None

        ts, payload = self.cache[key]
        if (time.time() - ts) > self.ttl_seconds:
            del self.cache[key]
            return None

        return payload

    def set(self, key: str, payload: Any) -> None:
        if not settings.ENABLE_QUERY_CACHE:
            return

        if len(self.cache) >= self.max_size:
            # Evict oldest entry
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k][0])
            del self.cache[oldest_key]

        self.cache[key] = (time.time(), payload)

    def clear(self) -> None:
        self.cache.clear()
        logger.info("Cleared query cache.")


def get_query_cache() -> QueryCache:
    global _QUERY_CACHE_INSTANCE
    if _QUERY_CACHE_INSTANCE is None:
        _QUERY_CACHE_INSTANCE = QueryCache()
    return _QUERY_CACHE_INSTANCE
