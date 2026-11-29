"""Tests for sliding-window rate limiter and FastAPI enforcement helpers."""

from types import SimpleNamespace

from fastapi import HTTPException
import pytest

import app.core.rate_limit as rate_limit_module
from app.core.rate_limit import (
    SlidingWindowRateLimiter,
    enforce_ai_rate_limit,
    enforce_rate_limit,
    get_ai_rate_limiter,
    get_rate_limiter,
    reset_all_rate_limiters,
)

WINDOW_SECONDS = 60
LIMIT_THREE = 3
LIMIT_TWO = 2
LIMIT_FIVE = 5
CLOCK_START_LIMIT = 1000.0
CLOCK_ISOLATION_START = 2000.0
CLOCK_ISOLATION_MID = 2010.0
CLOCK_ISOLATION_RECOVERED = 2060.0
HTTP_TOO_MANY_REQUESTS = 429


def test_rate_limiter_allows_within_limit_and_blocks_over_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify requests within the limit succeed and the overflow request is rejected.

    Args:
        monkeypatch: Pytest fixture used to pin monotonic timestamps.
    """
    now = [CLOCK_START_LIMIT]
    monkeypatch.setattr(rate_limit_module.time, "monotonic", lambda: now[0])

    limiter = SlidingWindowRateLimiter(max_requests=LIMIT_THREE, window_seconds=WINDOW_SECONDS)
    assert limiter.check("client-a") is True
    assert limiter.check("client-a") is True
    assert limiter.check("client-a") is True
    assert limiter.check("client-a") is False


def test_rate_limiter_isolates_clients_and_recovers_after_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify quotas are tracked per client and recover once old entries expire.

    Args:
        monkeypatch: Pytest fixture used to advance simulated monotonic time.
    """
    now = [CLOCK_ISOLATION_START]
    monkeypatch.setattr(rate_limit_module.time, "monotonic", lambda: now[0])

    limiter = SlidingWindowRateLimiter(max_requests=LIMIT_TWO, window_seconds=WINDOW_SECONDS)
    assert limiter.check("10.0.0.1") is True
    now[0] = CLOCK_ISOLATION_MID
    assert limiter.check("10.0.0.1") is True
    assert limiter.check("10.0.0.1") is False

    assert limiter.check("10.0.0.2") is True

    now[0] = CLOCK_ISOLATION_RECOVERED
    assert limiter.check("10.0.0.1") is True
    assert limiter.check("10.0.0.1") is False


def test_rate_limiter_reset_and_reset_all() -> None:
    """Verify individual and global rate limiter reset helpers restore full quota."""
    limiter = get_rate_limiter(tier="test_tier", max_per_minute=1)
    assert limiter.check("client-x") is True
    assert limiter.check("client-x") is False

    limiter.reset()
    assert limiter.check("client-x") is True
    assert limiter.check("client-x") is False

    reset_all_rate_limiters()
    assert limiter.check("client-x") is True


def test_enforce_ai_rate_limit_raises_429_when_exceeded() -> None:
    """Verify exceeding AI rate limits raises HTTP 429 with ``Retry-After`` header."""
    reset_all_rate_limiters()
    req_with_host = SimpleNamespace(client=SimpleNamespace(host="192.168.1.50"))

    enforce_ai_rate_limit(req_with_host, max_per_minute=LIMIT_TWO)
    enforce_ai_rate_limit(req_with_host, max_per_minute=LIMIT_TWO)

    with pytest.raises(HTTPException) as exc_info:
        enforce_ai_rate_limit(req_with_host, max_per_minute=LIMIT_TWO)
    assert exc_info.value.status_code == HTTP_TOO_MANY_REQUESTS
    assert "rate limit exceeded" in exc_info.value.detail.lower()
    assert exc_info.value.headers == {"Retry-After": "60"}

    req_anonymous = SimpleNamespace(client=None)
    enforce_ai_rate_limit(req_anonymous, max_per_minute=LIMIT_TWO)

    enforce_rate_limit(req_with_host, tier="data_test", max_per_minute=LIMIT_FIVE)
    assert get_ai_rate_limiter(max_per_minute=LIMIT_TWO).max_requests == LIMIT_TWO
