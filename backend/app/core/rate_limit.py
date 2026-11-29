"""Sliding-window rate limiter across data, AI, and health API tiers."""

from collections import deque
import logging
import threading
import time
from typing import Deque, Dict

from fastapi import HTTPException, Request, status

from app.core.config import get_settings

logger = logging.getLogger(__name__)

DEFAULT_MAX_REQUESTS = 60
DEFAULT_AI_MAX_REQUESTS = 10
DEFAULT_WINDOW_SECONDS = 60
DEFAULT_MAX_CLIENTS = 10000
MIN_REQUEST_LIMIT = 1
MIN_WINDOW_SECONDS = 1
MIN_MAX_CLIENTS = 100
RETRY_AFTER_SECONDS_STR = "60"


class SlidingWindowRateLimiter:
    """Thread-safe in-memory per-client sliding-window rate limiter."""

    def __init__(
        self,
        max_requests: int = DEFAULT_MAX_REQUESTS,
        window_seconds: int = DEFAULT_WINDOW_SECONDS,
        max_clients: int = DEFAULT_MAX_CLIENTS,
    ) -> None:
        """Initialize the sliding-window rate limiter.

        Args:
            max_requests: Maximum permitted requests per client in each window.
            window_seconds: Rolling window duration in seconds.
            max_clients: Soft cap on distinct client keys retained before pruning.
        """
        self._max_requests = max(MIN_REQUEST_LIMIT, max_requests)
        self._window_seconds = max(MIN_WINDOW_SECONDS, window_seconds)
        self._max_clients = max(MIN_MAX_CLIENTS, max_clients)
        self._hits: Dict[str, Deque[float]] = {}
        self._lock = threading.Lock()

    @property
    def max_requests(self) -> int:
        """Return the configured maximum requests per rolling window.

        Returns:
            Maximum request threshold per client.
        """
        return self._max_requests

    def check(self, client_key: str) -> bool:
        """Record a request timestamp for a client if within quota.

        Args:
            client_key: Identifier for the requesting client (e.g. IP address).

        Returns:
            ``True`` if the request is allowed; ``False`` if the quota is exhausted.
        """
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            if len(self._hits) >= self._max_clients and client_key not in self._hits:
                self._prune_expired_locked(cutoff)
            queue = self._hits.setdefault(client_key, deque())
            while queue and queue[0] <= cutoff:
                queue.popleft()
            if len(queue) >= self._max_requests:
                return False
            queue.append(now)
            return True

    def reset(self) -> None:
        """Clear all tracked client request history."""
        with self._lock:
            self._hits.clear()

    def _prune_expired_locked(self, cutoff: float) -> None:
        """Evict expired timestamps and empty client queues under the lock.

        Args:
            cutoff: Monotonic timestamp cutoff strictly older than the active window.
        """
        stale_keys = []
        for key, queue in self._hits.items():
            while queue and queue[0] <= cutoff:
                queue.popleft()
            if not queue:
                stale_keys.append(key)
        for key in stale_keys:
            del self._hits[key]


_limiters: Dict[str, SlidingWindowRateLimiter] = {}
_limiter_lock = threading.Lock()


def get_rate_limiter(
    tier: str = "data",
    max_per_minute: int = DEFAULT_MAX_REQUESTS,
) -> SlidingWindowRateLimiter:
    """Return the shared rate limiter instance for a named endpoint tier.

    Args:
        tier: Logical endpoint tier identifier (e.g. ``"data"``, ``"ai"``, ``"health"``).
        max_per_minute: Configured per-minute cap for that tier.

    Returns:
        Configured :class:`SlidingWindowRateLimiter` singleton for ``tier``.
    """
    normalized_limit = max(MIN_REQUEST_LIMIT, max_per_minute)
    with _limiter_lock:
        limiter = _limiters.get(tier)
        if limiter is None or limiter.max_requests != normalized_limit:
            limiter = SlidingWindowRateLimiter(
                max_requests=normalized_limit,
                window_seconds=DEFAULT_WINDOW_SECONDS,
            )
            _limiters[tier] = limiter
        return limiter


def get_ai_rate_limiter(
    max_per_minute: int = DEFAULT_AI_MAX_REQUESTS,
) -> SlidingWindowRateLimiter:
    """Return the shared rate limiter instance for AI endpoints.

    Args:
        max_per_minute: Allowed AI calls per client per minute.

    Returns:
        :class:`SlidingWindowRateLimiter` instance bound to the ``"ai"`` tier.
    """
    return get_rate_limiter(tier="ai", max_per_minute=max_per_minute)


def reset_all_rate_limiters() -> None:
    """Reset request counters across all registered tier rate limiters."""
    with _limiter_lock:
        for limiter in _limiters.values():
            limiter.reset()


def _client_identifier(request: Request) -> str:
    """Extract a stable client key from the incoming FastAPI request.

    Args:
        request: Incoming FastAPI request object.

    Returns:
        Client host IP string or ``"anonymous"`` when client metadata is absent.
    """
    return request.client.host if request.client else "anonymous"


def enforce_rate_limit(request: Request, tier: str, max_per_minute: int) -> None:
    """Check and enforce a per-tier rate limit on the incoming request.

    Args:
        request: Incoming FastAPI request object.
        tier: Rate-limit tier name.
        max_per_minute: Maximum allowed requests per minute for this tier.

    Raises:
        HTTPException: With HTTP 429 and ``Retry-After`` header if quota is exceeded.
    """
    client_key = _client_identifier(request)
    limiter = get_rate_limiter(tier=tier, max_per_minute=max_per_minute)
    if not limiter.check(client_key):
        logger.warning("Rate limit exceeded on tier=%s for client=%s", tier, client_key)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Rate limit exceeded for {tier} requests ({max_per_minute}/min). "
                "Please wait a minute before retrying."
            ),
            headers={"Retry-After": RETRY_AFTER_SECONDS_STR},
        )


def enforce_ai_rate_limit(
    request: Request,
    max_per_minute: int = DEFAULT_AI_MAX_REQUESTS,
) -> None:
    """Enforce the per-minute AI endpoint rate limit on the incoming request.

    Args:
        request: Incoming FastAPI request object.
        max_per_minute: Maximum allowed AI requests per client per minute.

    Raises:
        HTTPException: With HTTP 429 when the AI tier quota is exceeded.
    """
    enforce_rate_limit(request=request, tier="ai", max_per_minute=max_per_minute)


def rate_limit_data(request: Request) -> None:
    """FastAPI dependency enforcing the configured data endpoint rate limit.

    Args:
        request: Incoming FastAPI request object.

    Raises:
        HTTPException: With HTTP 429 when the data tier quota is exceeded.
    """
    settings = get_settings()
    enforce_rate_limit(
        request=request,
        tier="data",
        max_per_minute=settings.data_rate_limit_per_minute,
    )


def rate_limit_ai(request: Request) -> None:
    """FastAPI dependency enforcing the configured AI endpoint rate limit.

    Args:
        request: Incoming FastAPI request object.

    Raises:
        HTTPException: With HTTP 429 when the AI tier quota is exceeded.
    """
    settings = get_settings()
    enforce_rate_limit(
        request=request,
        tier="ai",
        max_per_minute=settings.ai_rate_limit_per_minute,
    )


def rate_limit_health(request: Request) -> None:
    """FastAPI dependency enforcing the configured health endpoint rate limit.

    Args:
        request: Incoming FastAPI request object.

    Raises:
        HTTPException: With HTTP 429 when the health tier quota is exceeded.
    """
    settings = get_settings()
    enforce_rate_limit(
        request=request,
        tier="health",
        max_per_minute=settings.health_rate_limit_per_minute,
    )
