"""Thread-safe in-memory TTL cache to reduce redundant upstream API requests."""

from dataclasses import dataclass
import threading
import time
from typing import Any, Dict, Generic, Optional, TypeVar

T = TypeVar("T")


@dataclass
class _CacheEntry(Generic[T]):
    value: T
    expires_at: float
    created_at: float


class TTLCache(Generic[T]):
    """Simple bounded TTL cache with expiration timestamps."""

    def __init__(self, ttl_seconds: int = 600, max_entries: int = 256) -> None:
        self._ttl_seconds = max(1, ttl_seconds)
        self._max_entries = max(1, max_entries)
        self._store: Dict[str, _CacheEntry[T]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[T]:
        """Return cached value if present and not expired, otherwise None."""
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
        """Store a value with an optional override TTL."""
        now = time.monotonic()
        ttl = self._ttl_seconds if ttl_seconds is None else max(1, ttl_seconds)
        with self._lock:
            if len(self._store) >= self._max_entries and key not in self._store:
                self._evict_oldest_locked()
            self._store[key] = _CacheEntry(
                value=value,
                expires_at=now + ttl,
                created_at=now,
            )

    def clear(self) -> None:
        """Remove all entries from cache."""
        with self._lock:
            self._store.clear()

    def _evict_oldest_locked(self) -> None:
        """Evict expired entries first, then oldest entry if still full."""
        now = time.monotonic()
        expired_keys = [k for k, v in self._store.items() if now >= v.expires_at]
        for k in expired_keys:
            del self._store[k]
        if len(self._store) >= self._max_entries and self._store:
            oldest_key = min(self._store.items(), key=lambda item: item[1].created_at)[0]
            del self._store[oldest_key]

