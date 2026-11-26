"""Shared pytest fixtures for HawaSaathi backend tests."""

import pytest
from app.core.rate_limit import get_ai_rate_limiter


@pytest.fixture
def anyio_backend():
    """Run anyio async tests on asyncio backend only."""
    return "asyncio"


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Ensure AI rate limiter does not leak state across test modules."""
    limiter = get_ai_rate_limiter()
    limiter.reset()
    yield
    limiter.reset()
