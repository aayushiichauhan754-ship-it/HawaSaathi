"""Input sanitization, strict validation, and safe error handling utilities."""

import logging
import math
import re
from typing import Optional

logger = logging.getLogger(__name__)

DEFAULT_MAX_TEXT_LENGTH = 1000
CITY_NAME_MAX_LENGTH = 100
SAFE_IDENTIFIER_MAX_LENGTH = 64
MIN_LATITUDE = -90.0
MAX_LATITUDE = 90.0
MIN_LONGITUDE = -180.0
MAX_LONGITUDE = 180.0
ERROR_DETAIL_MAX_LENGTH = 200
MIN_API_KEY_SUFFIX_LENGTH = 20

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
_HTML_SCRIPT_STYLE_RE = re.compile(
    r"<\s*(script|style)[^>]*>.*?<\s*/\s*\1\s*>",
    re.IGNORECASE | re.DOTALL,
)
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_CITY_NAME_RE = re.compile(r"^[A-Za-z0-9 \-]+$")
_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._\-]{1,64}$")
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_\-]+$")
_KEY_PARAM_RE = re.compile(r"(api[-_]?key|key|token|secret|password)=[^&\s]+", re.IGNORECASE)
_BEARER_TOKEN_RE = re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)
_GOOGLE_API_KEY_RE = re.compile(rf"AIza[0-9A-Za-z\-_]{{{MIN_API_KEY_SUFFIX_LENGTH},}}")
_WINDOWS_PATH_RE = re.compile(r"[A-Za-z]:\\[^\s'\"]+")
_POSIX_PATH_RE = re.compile(r"/(?:app|home|usr|var|etc|tmp)/[^\s'\"]+")


def strip_control_characters(value: str) -> str:
    """Remove unsafe ASCII and C1 control characters from string input.

    Args:
        value: Raw input string to clean.

    Returns:
        String with control characters removed.
    """
    return _CONTROL_CHARS_RE.sub("", value)


def strip_html(value: str) -> str:
    """Remove HTML tags and embedded script or style blocks from text.

    Args:
        value: Raw text that may contain markup tags.

    Returns:
        Plain text with script/style elements and HTML tags stripped.
    """
    without_scripts = _HTML_SCRIPT_STYLE_RE.sub("", value)
    return _HTML_TAG_RE.sub("", without_scripts)


def sanitize_text(
    value: str,
    max_length: int = DEFAULT_MAX_TEXT_LENGTH,
    strip_html_tags: bool = True,
) -> str:
    """Strip unsafe control characters, optionally remove HTML, and bound length.

    Args:
        value: Raw user text input.
        max_length: Maximum allowed length of the returned string.
        strip_html_tags: Whether to strip HTML tags and script/style blocks.

    Returns:
        Trimmed, sanitized string capped at ``max_length`` characters.
    """
    cleaned = strip_control_characters(value)
    if strip_html_tags:
        cleaned = strip_html(cleaned)
    cleaned = cleaned.strip()
    if len(cleaned) > max_length:
        return cleaned[:max_length]
    return cleaned


def validate_city_name(value: str, max_length: int = CITY_NAME_MAX_LENGTH) -> str:
    """Validate and normalize a city name against strict character rules.

    Args:
        value: Candidate city name input.
        max_length: Maximum allowed length after trimming.

    Returns:
        Normalized city name string.

    Raises:
        ValueError: If the city name is empty, too long, or contains disallowed characters.
    """
    cleaned = strip_control_characters(value).strip()
    if not cleaned:
        raise ValueError("City name must not be empty.")
    if len(cleaned) > max_length:
        raise ValueError(f"City name must be at most {max_length} characters.")
    if not _CITY_NAME_RE.fullmatch(cleaned):
        logger.warning("Rejected invalid city name pattern of length %d", len(cleaned))
        raise ValueError("City name may only contain letters, numbers, spaces, and hyphens.")
    return cleaned


def validate_safe_identifier(value: str, max_length: int = SAFE_IDENTIFIER_MAX_LENGTH) -> str:
    """Validate slug-like identifiers such as challenge IDs.

    Args:
        value: Identifier value to check.
        max_length: Maximum allowed character length.

    Returns:
        Normalized identifier string.

    Raises:
        ValueError: If the identifier is empty, exceeds ``max_length``, or uses unsafe chars.
    """
    cleaned = strip_control_characters(value).strip()
    if not cleaned or len(cleaned) > max_length or not _SAFE_ID_RE.fullmatch(cleaned):
        logger.warning("Rejected invalid identifier pattern")
        raise ValueError("Invalid identifier format.")
    return cleaned


def validate_latitude(value: float) -> float:
    """Validate that latitude is finite and within ``[-90.0, 90.0]``.

    Args:
        value: Latitude coordinate in decimal degrees.

    Returns:
        Validated finite latitude float.

    Raises:
        ValueError: If ``value`` is non-finite or outside geographic latitude bounds.
    """
    if not math.isfinite(value) or value < MIN_LATITUDE or value > MAX_LATITUDE:
        raise ValueError("Latitude must be between -90.0 and 90.0.")
    return value


def validate_longitude(value: float) -> float:
    """Validate that longitude is finite and within ``[-180.0, 180.0]``.

    Args:
        value: Longitude coordinate in decimal degrees.

    Returns:
        Validated finite longitude float.

    Raises:
        ValueError: If ``value`` is non-finite or outside geographic longitude bounds.
    """
    if not math.isfinite(value) or value < MIN_LONGITUDE or value > MAX_LONGITUDE:
        raise ValueError("Longitude must be between -180.0 and 180.0.")
    return value


def sanitize_request_id(value: Optional[str]) -> Optional[str]:
    """Validate an incoming ``X-Request-ID`` header value.

    Args:
        value: Raw header string or ``None``.

    Returns:
        Sanitized request ID if it matches the safe pattern, else ``None``.
    """
    if not value:
        return None
    cleaned = strip_control_characters(value).strip()
    if _REQUEST_ID_RE.fullmatch(cleaned):
        return cleaned
    return None


def safe_error_detail(exc: Exception) -> str:
    """Build a user-safe error summary without leaking secrets or internal paths.

    Args:
        exc: Exception instance to format safely.

    Returns:
        Redacted, bounded summary message safe for API responses and logs.
    """
    msg = strip_control_characters(str(exc))
    msg = _KEY_PARAM_RE.sub(r"\1=REDACTED", msg)
    msg = _BEARER_TOKEN_RE.sub("Bearer REDACTED", msg)
    msg = _GOOGLE_API_KEY_RE.sub("REDACTED_KEY", msg)
    msg = _WINDOWS_PATH_RE.sub("[PATH]", msg)
    msg = _POSIX_PATH_RE.sub("[PATH]", msg)
    if len(msg) > ERROR_DETAIL_MAX_LENGTH:
        msg = f"{msg[:ERROR_DETAIL_MAX_LENGTH]}..."
    return msg or "Upstream service unavailable"
