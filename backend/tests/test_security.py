"""Tests for HTTP security headers, rate limiting, HTTPS redirect, CORS, and input validation."""

import math
from typing import Optional

from fastapi.testclient import TestClient
import pytest

from app.api import routes
from app.core.config import Settings
from app.core.rate_limit import reset_all_rate_limiters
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
from app.main import SECURITY_HEADERS, create_app
from app.models.air_quality import AirQualitySnapshot, LocationResult
from app.models.chat import ChatMessageInput, ChatRequest
from app.models.routine import RoutinePreferences

HTTP_OK_STATUS = 200
HTTP_REDIRECT_STATUS = 307
HTTP_VALIDATION_ERROR_STATUS = 422
HTTP_RATE_LIMIT_STATUS = 429

SHORT_TRUNCATE_LENGTH = 5
CITY_MAX_LENGTH = 100
CITY_OVERSIZED_LENGTH = 101
LONG_ERROR_INPUT_LENGTH = 250
EXPECTED_TRUNCATED_ERROR_LENGTH = 203
CHAT_OVERSIZED_MESSAGE_LENGTH = 2001

DELHI_LAT = 28.6139
DELHI_LON = 77.2090
INVALID_LOW_LAT = -91.0
INVALID_HIGH_LAT = 91.0
INVALID_LOW_LON = -181.0
INVALID_HIGH_LON = 181.0
API_BAD_LAT = 95.0
API_BAD_LON = -185.0
API_VALID_LAT = 28.6
API_VALID_LON = 77.2

TIER_LIMIT_AI = 10
TIER_LIMIT_DATA = 60
TIER_LIMIT_HEALTH = 100

XSS_SQLI_PAYLOADS = (
    "<script>alert(1)</script>",
    "<img src=x onerror=alert(1)>",
    "Delhi<svg onload=alert(1)>",
    "Delhi'; DROP TABLE users; --",
    "' OR '1'='1",
    "1 UNION SELECT * FROM secrets",
    "Delhi_Underscore",
)
IDENTIFIER_BAD_PAYLOADS = (
    "<script>alert(1)</script>",
    "Delhi'; DROP TABLE users; --",
    "' OR '1'='1",
    "bad id with spaces",
)
API_BAD_PAYLOADS = ("<script>alert(1)</script>", "Delhi'; DROP TABLE cities;--", "' OR '1'='1")


def test_sanitize_text_strips_control_chars_html_and_bounds_length() -> None:
    """Verify ``sanitize_text`` removes control chars, strips HTML, and caps length."""
    dirty = "  Delhi\x00\x07\x1b Air\x7f Quality  "
    assert strip_control_characters("a\x00b\x1fc") == "abc"
    assert sanitize_text(dirty) == "Delhi Air Quality"

    xss = "<script>alert('xss')</script><style>body{}</style><b>Hello</b> <img src=x onerror=alert(1)>"
    assert strip_html(xss) == "Hello "
    assert sanitize_text(xss) == "Hello"

    assert sanitize_text("<b>Hello</b>", strip_html_tags=False) == "<b>Hello</b>"
    assert sanitize_text("abcdefghij", max_length=SHORT_TRUNCATE_LENGTH) == "abcde"


def test_validate_city_name_and_safe_identifier_block_xss_and_sqli() -> None:
    """Verify strict character allowlists reject XSS, SQLi, and oversized inputs."""
    assert validate_city_name("  New Delhi-1  ") == "New Delhi-1"
    assert validate_city_name("A" * CITY_MAX_LENGTH) == "A" * CITY_MAX_LENGTH
    assert validate_safe_identifier("carpool-2-days_v1") == "carpool-2-days_v1"

    for payload in XSS_SQLI_PAYLOADS:
        with pytest.raises(ValueError):
            validate_city_name(payload)

    for payload in IDENTIFIER_BAD_PAYLOADS:
        with pytest.raises(ValueError):
            validate_safe_identifier(payload)

    with pytest.raises(ValueError):
        validate_city_name("")
    with pytest.raises(ValueError):
        validate_city_name("A" * CITY_OVERSIZED_LENGTH)


def test_coordinate_and_request_id_validators() -> None:
    """Verify coordinate range guards and X-Request-ID sanitization rules."""
    assert validate_latitude(DELHI_LAT) == DELHI_LAT
    assert validate_longitude(DELHI_LON) == DELHI_LON

    for bad in (INVALID_LOW_LAT, INVALID_HIGH_LAT, math.nan, math.inf):
        with pytest.raises(ValueError):
            validate_latitude(bad)

    for bad in (INVALID_LOW_LON, INVALID_HIGH_LON, math.nan, -math.inf):
        with pytest.raises(ValueError):
            validate_longitude(bad)

    assert sanitize_request_id("req-123_abc.1") == "req-123_abc.1"
    assert sanitize_request_id("<script>bad</script>") is None
    assert sanitize_request_id(None) is None


def test_safe_error_detail_redacts_secrets_paths_and_truncates() -> None:
    """Verify ``safe_error_detail`` redacts secrets, filesystem paths, and bounds length."""
    exc = RuntimeError(
        "Failed https://api.example.com?api_key=secret123&token=tok_abc&password=pw "
        "Authorization: Bearer abc.def.ghi key AIzaSyDummyKeyValue1234567890 "
        "at C:\\Users\\admin\\app.py and /app/backend/secret.py"
    )
    detail = safe_error_detail(exc)
    for leaked in ("secret123", "tok_abc", "pw", "abc.def.ghi", "AIzaSyDummyKeyValue1234567890", "admin"):
        assert leaked not in detail
    assert "api_key=REDACTED" in detail
    assert "token=REDACTED" in detail
    assert "Bearer REDACTED" in detail
    assert "REDACTED_KEY" in detail
    assert "[PATH]" in detail

    truncated = safe_error_detail(ValueError("x" * LONG_ERROR_INPUT_LENGTH))
    assert len(truncated) == EXPECTED_TRUNCATED_ERROR_LENGTH
    assert truncated.endswith("...")
    assert safe_error_detail(RuntimeError("")) == "Upstream service unavailable"


def test_security_headers_and_request_id_middleware() -> None:
    """Verify every response contains expected security headers and safe request IDs."""
    client = TestClient(create_app())
    resp = client.get("/api/v1/health")
    assert resp.status_code == HTTP_OK_STATUS

    for header_name, expected_val in SECURITY_HEADERS.items():
        assert resp.headers.get(header_name) == expected_val
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert resp.headers["X-XSS-Protection"] == "0"
    assert resp.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert resp.headers["Permissions-Policy"] == "camera=(), microphone=(), geolocation=(self)"
    assert resp.headers["Strict-Transport-Security"] == "max-age=31536000; includeSubDomains"
    assert "default-src 'self'" in resp.headers["Content-Security-Policy"]

    generated_id = resp.headers.get("X-Request-ID")
    assert generated_id is not None and len(generated_id) > 0
    assert client.get("/api/v1/health", headers={"X-Request-ID": "trace-abc-123"}).headers.get("X-Request-ID") == "trace-abc-123"
    malicious = client.get("/api/v1/health", headers={"X-Request-ID": "<script>evil</script>"})
    assert malicious.headers.get("X-Request-ID") != "<script>evil</script>"


def _assert_prod_https_and_cors(prod_client: TestClient) -> None:
    """Assert HTTP-to-HTTPS redirect and CORS allow/deny behavior in production.

    Args:
        prod_client: ``TestClient`` configured with production security settings.
    """
    redirect_resp = prod_client.get("/api/v1/locations/popular", follow_redirects=False)
    assert redirect_resp.status_code == HTTP_REDIRECT_STATUS
    assert redirect_resp.headers["location"].startswith("https://hawasaathi.example.com/")
    assert redirect_resp.headers.get("X-Frame-Options") == "DENY"

    proxied_resp = prod_client.get(
        "/api/v1/locations/popular",
        headers={"X-Forwarded-Proto": "https", "Origin": "https://hawasaathi.example.com"},
    )
    assert proxied_resp.status_code == HTTP_OK_STATUS
    assert proxied_resp.headers.get("access-control-allow-origin") == "https://hawasaathi.example.com"

    disallowed_resp = prod_client.get(
        "/api/v1/locations/popular",
        headers={"X-Forwarded-Proto": "https", "Origin": "https://evil.example.net"},
    )
    assert disallowed_resp.headers.get("access-control-allow-origin") is None


def test_production_https_redirect_and_cors_explicit_origins() -> None:
    """Verify wildcard CORS stripping, HTTPS redirects, and local health exemptions."""
    prod_settings = Settings(
        APP_ENV="production",
        FORCE_HTTPS_IN_PRODUCTION=True,
        CORS_ORIGINS="*,https://hawasaathi.example.com/,http://localhost:5173",
    )
    assert prod_settings.cors_origins == ["https://hawasaathi.example.com", "http://localhost:5173"]
    assert "*" not in prod_settings.cors_origins

    prod_client = TestClient(create_app(settings=prod_settings), base_url="http://hawasaathi.example.com")
    _assert_prod_https_and_cors(prod_client)

    local_client = TestClient(create_app(settings=prod_settings), base_url="http://127.0.0.1:8000")
    assert local_client.get("/api/v1/health").status_code == HTTP_OK_STATUS


def _assert_ai_tier_limit(client: TestClient) -> None:
    """Verify AI tier allows configured requests and rejects overflow with 429.

    Args:
        client: FastAPI ``TestClient`` bound to custom tier limits.
    """
    reset_all_rate_limiters()
    for idx in range(TIER_LIMIT_AI):
        ok_ai = client.post(
            "/api/v1/assistant/chat",
            json={
                "message": f"How is air quality today {idx}?",
                "latitude": DELHI_LAT,
                "longitude": DELHI_LON,
                "city_name": "Delhi",
            },
        )
        assert ok_ai.status_code == HTTP_OK_STATUS
    blocked_ai = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Blocked 11th AI call", "latitude": DELHI_LAT, "longitude": DELHI_LON, "city_name": "Delhi"},
    )
    assert blocked_ai.status_code == HTTP_RATE_LIMIT_STATUS
    assert blocked_ai.headers.get("Retry-After") == "60"


def _assert_endpoint_tier_limit(client: TestClient, path: str, limit: int) -> None:
    """Verify GET endpoint tier enforces ``limit`` requests before returning HTTP 429.

    Args:
        client: FastAPI ``TestClient`` bound to custom tier limits.
        path: Endpoint path to probe.
        limit: Allowed request count per minute.
    """
    reset_all_rate_limiters()
    for _ in range(limit):
        assert client.get(path).status_code == HTTP_OK_STATUS
    blocked = client.get(path)
    assert blocked.status_code == HTTP_RATE_LIMIT_STATUS
    assert blocked.headers.get("Retry-After") == "60"


def _install_fake_aq(monkeypatch: pytest.MonkeyPatch) -> None:
    """Patch ``routes._aq_service.get_air_quality`` with an offline demo stub.

    Args:
        monkeypatch: Pytest fixture used to override the air-quality service coroutine.
    """

    async def _fake_aq(
        latitude: float,
        longitude: float,
        city_name: Optional[str] = None,
        state: Optional[str] = None,
        force_refresh: bool = False,
        use_demo_if_unavailable: bool = False,
    ) -> AirQualitySnapshot:
        """Return deterministic demo snapshot without external network calls.

        Args:
            latitude: Requested latitude.
            longitude: Requested longitude.
            city_name: Optional city name.
            state: Optional state name (unused).
            force_refresh: Cache bypass flag (unused).
            use_demo_if_unavailable: Demo fallback flag (unused).

        Returns:
            Sample winter smog ``AirQualitySnapshot``.
        """
        del state, force_refresh, use_demo_if_unavailable
        return routes._aq_service.build_demo_snapshot(
            LocationResult(name=city_name or "Delhi", latitude=latitude, longitude=longitude)
        )

    monkeypatch.setattr(routes._aq_service, "get_air_quality", _fake_aq)


def test_tiered_rate_limits_enforced_on_all_endpoint_groups(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify separate AI, data, and health rate limit quotas are enforced via HTTP.

    Args:
        monkeypatch: Pytest fixture used to override settings and stub AQI lookups.
    """
    custom_settings = Settings(
        DATA_RATE_LIMIT_PER_MINUTE=TIER_LIMIT_DATA,
        AI_RATE_LIMIT_PER_MINUTE=TIER_LIMIT_AI,
        HEALTH_RATE_LIMIT_PER_MINUTE=TIER_LIMIT_HEALTH,
    )
    monkeypatch.setattr("app.core.rate_limit.get_settings", lambda: custom_settings)
    _install_fake_aq(monkeypatch)
    client = TestClient(create_app(settings=custom_settings))
    _assert_ai_tier_limit(client)
    _assert_endpoint_tier_limit(client, "/api/v1/locations/popular", TIER_LIMIT_DATA)
    _assert_endpoint_tier_limit(client, "/api/v1/health", TIER_LIMIT_HEALTH)


def test_chat_routine_and_api_input_sanitization_and_limits() -> None:
    """Verify chat and routine request models sanitize nested fields and enforce bounds."""
    chat_req = ChatRequest(
        message="  <script>alert(1)</script>How is <b>AQI</b>\x00 today?  ",
        latitude=DELHI_LAT,
        longitude=DELHI_LON,
        city_name="New Delhi-1\x07",
        history=[ChatMessageInput(role="user", content="<img src=x onerror=alert(1)>Hi\x00")],
    )
    assert chat_req.message == "How is AQI today?"
    assert chat_req.city_name == "New Delhi-1"
    assert chat_req.history[0].content == "Hi"

    with pytest.raises(ValueError):
        ChatRequest(
            message="x" * CHAT_OVERSIZED_MESSAGE_LENGTH,
            latitude=DELHI_LAT,
            longitude=DELHI_LON,
            city_name="Delhi",
        )

    prefs = RoutinePreferences(household_routine="<script>bad()</script>Morning\x00 walk")
    assert prefs.household_routine == "Morning walk"


def test_api_blocks_xss_sqli_and_oversized_city_inputs() -> None:
    """Verify API endpoints reject XSS, SQLi, oversized search terms, and bad coordinates."""
    client = TestClient(create_app())

    for payload in API_BAD_PAYLOADS:
        log_resp = client.post(
            "/api/v1/community/log",
            json={"challenge_id": "carpool-2-days", "completed": True, "city_name": payload},
        )
        assert log_resp.status_code == HTTP_VALIDATION_ERROR_STATUS

        bad_id_resp = client.post(
            "/api/v1/community/log",
            json={"challenge_id": payload, "completed": True, "city_name": "Delhi"},
        )
        assert bad_id_resp.status_code == HTTP_VALIDATION_ERROR_STATUS

    oversized_search = client.get("/api/v1/locations/search", params={"q": "A" * CITY_OVERSIZED_LENGTH})
    assert oversized_search.status_code == HTTP_VALIDATION_ERROR_STATUS

    invalid_lat = client.get("/api/v1/air-quality", params={"latitude": API_BAD_LAT, "longitude": API_VALID_LON})
    assert invalid_lat.status_code == HTTP_VALIDATION_ERROR_STATUS

    invalid_lon = client.get("/api/v1/air-quality", params={"latitude": API_VALID_LAT, "longitude": API_BAD_LON})
    assert invalid_lon.status_code == HTTP_VALIDATION_ERROR_STATUS
