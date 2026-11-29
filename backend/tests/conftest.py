"""Shared pytest fixtures for HawaSaathi backend tests."""

from typing import Iterator

import pytest

from app.core.rate_limit import reset_all_rate_limiters


@pytest.fixture
def anyio_backend() -> str:
    """Run anyio async tests on the asyncio backend only.

    Returns:
        Name of the async backend (``"asyncio"``).
    """
    return "asyncio"


@pytest.fixture(autouse=True)
def reset_rate_limiter() -> Iterator[None]:
    """Ensure no rate limiter tier leaks state across test cases.

    Returns:
        Iterator yielding control to each test case after resetting counters.
    """
    reset_all_rate_limiters()
    yield
    reset_all_rate_limiters()
