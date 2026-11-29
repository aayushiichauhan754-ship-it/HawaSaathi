"""Thread-safe in-memory TTL cache to reduce redundant upstream API requests."""

from dataclasses import dataclass
import logging
import threading
import time
from typing import Dict, Generic, Optional, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")

DEFAULT_CACHE_TTL_SECONDS = 600
DEFAULT_CACHE_MAX_ENTRIES = 256
MIN_CACHE_TTL_SECONDS = 1
MIN_CACHE_MAX_ENTRIES = 1


@dataclass
class _CacheEntry(Generic[T]):
    """Internal container storing a cached value with expiration metadata.

    Attributes:
        value: Stored payload of generic type ``T``.
        expires_at: Monotonic timestamp when this entry expires.
        created_at: Monotonic timestamp when this entry was inserted.
    """

    value: T
    expires_at: float
    created_at: float


class TTLCache(Generic[T]):
    """Simple bounded TTL cache with thread-safe expiration and eviction."""

    def __init__(
        self,
        ttl_seconds: int = DEFAULT_CACHE_TTL_SECONDS,
        max_entries: int = DEFAULT_CACHE_MAX_ENTRIES,
    ) -> None:
        """Initialize the TTL cache with bounded capacity and default TTL.

        Args:
            ttl_seconds: Default time-to-live for entries in seconds.
            max_entries: Maximum number of entries retained in memory.
        """
        self._ttl_seconds = max(MIN_CACHE_TTL_SECONDS, ttl_seconds)
        self._max_entries = max(MIN_CACHE_MAX_ENTRIES, max_entries)
        self._store: Dict[str, _CacheEntry[T]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[T]:
        """Return a cached value if present and unexpired.

        Args:
            key: Lookup key for the cached item.

        Returns:
            The stored value when found and valid, or ``None`` if absent/expired.
        """
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            if now >= entry.expires_at:
                del self._store[key]
                return None
            return entry.value

    def set(self, key: str, value: T, ttl_seconds: Optional[int] = None) -> None:
        """Store a value in the cache with an optional TTL override.

        Args:
            key: Cache key under which the value is stored.
            value: Payload to store.
            ttl_seconds: Optional custom TTL in seconds overriding the default.
        """
        now = time.monotonic()
        ttl = (
            self._ttl_seconds
            if ttl_seconds is None
            else max(MIN_CACHE_TTL_SECONDS, ttl_seconds)
        )
        with self._lock:
            if len(self._store) >= self._max_entries and key not in self._store:
                self._evict_oldest_locked()
            self._store[key] = _CacheEntry(
                value=value,
                expires_at=now + ttl,
                created_at=now,
            )

    def clear(self) -> None:
        """Remove all entries from the cache."""
        with self._lock:
            self._store.clear()
            logger.debug("Cleared all entries from TTL cache")

    def _evict_oldest_locked(self) -> None:
        """Evict expired entries first, then the oldest entry if still at capacity."""
        now = time.monotonic()
        expired_keys = [k for k, v in self._store.items() if now >= v.expires_at]
        for expired_key in expired_keys:
            del self._store[expired_key]
        if len(self._store) >= self._max_entries and self._store:
            oldest_key = min(self._store.items(), key=lambda item: item[1].created_at)[0]
            del self._store[oldest_key]
            logger.debug("Evicted oldest TTL cache entry for capacity control")
