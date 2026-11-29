"""Core configuration, caching, rate-limiting, and security utilities."""

from app.core.cache import TTLCache
from app.core.config import EMISSION_FACTORS, Settings, get_settings
from app.core.rate_limit import (
    SlidingWindowRateLimiter,
    enforce_ai_rate_limit,
    enforce_rate_limit,
    get_ai_rate_limiter,
    get_rate_limiter,
    rate_limit_ai,
    rate_limit_data,
    rate_limit_health,
    reset_all_rate_limiters,
)
from app.core.security import (
    safe_error_detail,
    sanitize_request_id,
    sanitize_text,
    strip_control_characters,
    strip_html,
    validate_city_name,
    validate_latitude,
    validate_longitude,
    validate_safe_identifier,
)

__all__ = [
    "EMISSION_FACTORS",
    "Settings",
    "SlidingWindowRateLimiter",
    "TTLCache",
    "enforce_ai_rate_limit",
    "enforce_rate_limit",
    "get_ai_rate_limiter",
    "get_rate_limiter",
    "get_settings",
    "rate_limit_ai",
    "rate_limit_data",
    "rate_limit_health",
    "reset_all_rate_limiters",
    "safe_error_detail",
    "sanitize_request_id",
    "sanitize_text",
    "strip_control_characters",
    "strip_html",
    "validate_city_name",
    "validate_latitude",
    "validate_longitude",
    "validate_safe_identifier",
]
