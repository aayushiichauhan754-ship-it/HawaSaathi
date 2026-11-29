"""Tests for thread-safe in-memory TTL cache."""

import pytest

import app.core.cache as cache_module
from app.core.cache import TTLCache

DEFAULT_TEST_TTL_SECONDS = 60
DEFAULT_TEST_MAX_ENTRIES = 10
SMALL_CACHE_CAPACITY = 2
INITIAL_CLOCK_SECONDS = 100.0
BEFORE_EXPIRY_SECONDS = 109.9
AT_EXPIRY_SECONDS = 110.0
SHORT_TTL_SECONDS = 5
LONG_TTL_SECONDS = 30
CUSTOM_CLOCK_START = 50.0
CUSTOM_CLOCK_AFTER_SHORT = 56.0
EVICT_TEST_TTL_LONG = 100
EVICT_CLOCK_START = 10.0
EVICT_CLOCK_SECOND = 11.0
EVICT_CLOCK_AFTER_EXPIRY = 16.0
EVICT_CLOCK_FULL = 17.0
OVERWRITE_VALUE_A_OLD = 1
OVERWRITE_VALUE_B = 2
OVERWRITE_VALUE_A_NEW = 10
CLOCK_STEP_ONE = 1.0
CLOCK_STEP_TWO = 2.0
CLOCK_STEP_THREE = 3.0


def test_cache_set_and_get() -> None:
    """Verify basic key storage and retrieval in ``TTLCache``."""
    cache: TTLCache[str] = TTLCache(ttl_seconds=DEFAULT_TEST_TTL_SECONDS, max_entries=DEFAULT_TEST_MAX_ENTRIES)
    cache.set("delhi", "aqi-250")
    assert cache.get("delhi") == "aqi-250"


def test_cache_missing_key_returns_none() -> None:
    """Verify querying a missing cache key returns ``None``."""
    cache: TTLCache[dict] = TTLCache(ttl_seconds=DEFAULT_TEST_TTL_SECONDS, max_entries=DEFAULT_TEST_MAX_ENTRIES)
    assert cache.get("nonexistent") is None


def test_cache_expiration_removes_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify cached values expire once elapsed time meets the configured TTL.

    Args:
        monkeypatch: Pytest fixture used to control monotonic timestamps.
    """
    now = [INITIAL_CLOCK_SECONDS]
    monkeypatch.setattr(cache_module.time, "monotonic", lambda: now[0])

    cache: TTLCache[str] = TTLCache(ttl_seconds=DEFAULT_TEST_MAX_ENTRIES, max_entries=DEFAULT_TEST_MAX_ENTRIES)
    cache.set("key1", "val1")
    assert cache.get("key1") == "val1"

    now[0] = BEFORE_EXPIRY_SECONDS
    assert cache.get("key1") == "val1"

    now[0] = AT_EXPIRY_SECONDS
    assert cache.get("key1") is None


def test_cache_custom_ttl_override(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify per-entry ``ttl_seconds`` overrides the cache instance default.

    Args:
        monkeypatch: Pytest fixture used to advance the simulated clock.
    """
    now = [CUSTOM_CLOCK_START]
    monkeypatch.setattr(cache_module.time, "monotonic", lambda: now[0])

    cache: TTLCache[str] = TTLCache(ttl_seconds=DEFAULT_TEST_TTL_SECONDS, max_entries=DEFAULT_TEST_MAX_ENTRIES)
    cache.set("short", "v1", ttl_seconds=SHORT_TTL_SECONDS)
    cache.set("long", "v2", ttl_seconds=LONG_TTL_SECONDS)

    now[0] = CUSTOM_CLOCK_AFTER_SHORT
    assert cache.get("short") is None
    assert cache.get("long") == "v2"


def test_cache_eviction_prefers_expired_then_oldest(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify eviction clears expired entries before removing the oldest active item.

    Args:
        monkeypatch: Pytest fixture used to simulate cache insertion timestamps.
    """
    now = [EVICT_CLOCK_START]
    monkeypatch.setattr(cache_module.time, "monotonic", lambda: now[0])

    cache: TTLCache[str] = TTLCache(ttl_seconds=EVICT_TEST_TTL_LONG, max_entries=SMALL_CACHE_CAPACITY)
    cache.set("k1", "v1", ttl_seconds=SHORT_TTL_SECONDS)
    now[0] = EVICT_CLOCK_SECOND
    cache.set("k2", "v2", ttl_seconds=EVICT_TEST_TTL_LONG)

    now[0] = EVICT_CLOCK_AFTER_EXPIRY
    cache.set("k3", "v3", ttl_seconds=EVICT_TEST_TTL_LONG)
    assert cache.get("k1") is None
    assert cache.get("k2") == "v2"
    assert cache.get("k3") == "v3"

    now[0] = EVICT_CLOCK_FULL
    cache.set("k4", "v4", ttl_seconds=EVICT_TEST_TTL_LONG)
    assert cache.get("k2") is None
    assert cache.get("k3") == "v3"
    assert cache.get("k4") == "v4"


def test_cache_overwrite_existing_key_does_not_evict_others(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify overwriting an existing key preserves remaining entries within capacity.

    Args:
        monkeypatch: Pytest fixture used to control monotonic clock readings.
    """
    now = [CLOCK_STEP_ONE]
    monkeypatch.setattr(cache_module.time, "monotonic", lambda: now[0])

    cache: TTLCache[int] = TTLCache(ttl_seconds=DEFAULT_TEST_TTL_SECONDS, max_entries=SMALL_CACHE_CAPACITY)
    cache.set("a", OVERWRITE_VALUE_A_OLD)
    now[0] = CLOCK_STEP_TWO
    cache.set("b", OVERWRITE_VALUE_B)
    now[0] = CLOCK_STEP_THREE
    cache.set("a", OVERWRITE_VALUE_A_NEW)

    assert cache.get("a") == OVERWRITE_VALUE_A_NEW
    assert cache.get("b") == OVERWRITE_VALUE_B


def test_cache_clear_and_minimum_bounds() -> None:
    """Verify minimum TTL/capacity clamping and full cache clearing."""
    cache: TTLCache[str] = TTLCache(ttl_seconds=0, max_entries=0)
    cache.set("only", "one", ttl_seconds=0)
    assert cache.get("only") == "one"
    cache.clear()
    assert cache.get("only") is None
