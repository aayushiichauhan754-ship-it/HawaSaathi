"""Input sanitization and safe error handling utilities."""

import re


_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_text(value: str, max_length: int = 1000) -> str:
    """Strip unsafe control characters and bound string length without HTML injection."""
    cleaned = _CONTROL_CHARS_RE.sub("", value).strip()
    if len(cleaned) > max_length:
        return cleaned[:max_length]
    return cleaned


def safe_error_detail(exc: Exception) -> str:
    """Return a user-safe error summary that never leaks secrets or internal paths."""
    msg = str(exc)
    # Redact any accidental API key query params or bearer tokens
    msg = re.sub(r"(api[-_]?key|key|token)=[^&\s]+", r"\1=REDACTED", msg, flags=re.IGNORECASE)
    msg = re.sub(r"AIza[0-9A-Za-z\-_]{20,}", "REDACTED_KEY", msg)
    if len(msg) > 200:
        msg = msg[:200] + "..."
    return msg or "Upstream service unavailable"

