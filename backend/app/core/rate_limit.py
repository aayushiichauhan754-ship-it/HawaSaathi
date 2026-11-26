"""Sliding-window rate limiter for AI endpoints."""

from collections import deque
import threading
import time
from typing import Deque, Dict
from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """In-memory per-client sliding-window rate limiter."""

    def __init__(self, max_requests: int = 20, window_seconds: int = 60) -> None:
        self._max_requests = max(1, max_requests)
        self._window_seconds = max(1, window_seconds)
        self._hits: Dict[str, Deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, client_key: str) -> bool:
        """Record a request for client_key; return True if allowed, False if limited."""
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            queue = self._hits.setdefault(client_key, deque())
            while queue and queue[0] <= cutoff:
                queue.popleft()
            if len(queue) >= self._max_requests:
                return False
            queue.append(now)
            return True

    def reset(self) -> None:
        """Clear tracked rate-limit history (useful for tests)."""
        with self._lock:
            self._hits.clear()


_ai_limiter: SlidingWindowRateLimiter | None = None


def get_ai_rate_limiter(max_per_minute: int = 20) -> SlidingWindowRateLimiter:
    """Return shared rate limiter instance for AI endpoints."""
    global _ai_limiter
    if _ai_limiter is None:
        _ai_limiter = SlidingWindowRateLimiter(max_requests=max_per_minute, window_seconds=60)
    return _ai_limiter


def enforce_ai_rate_limit(request: Request, max_per_minute: int = 20) -> None:
    """FastAPI helper that raises HTTP 429 when client exceeds AI rate limit."""
    client_host = request.client.host if request.client else "anonymous"
    limiter = get_ai_rate_limiter(max_per_minute=max_per_minute)
    if not limiter.check(client_host):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                "Rate limit exceeded for AI requests. Please wait a minute "
                "before sending another request."
            ),
        )

