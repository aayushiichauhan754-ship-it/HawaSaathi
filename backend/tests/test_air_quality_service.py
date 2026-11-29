"""Tests for Open-Meteo parsing, caching, error handling, and demo isolation."""

from typing import Any, Dict, Tuple

import httpx
import pytest

from app.core.config import Settings
from app.services.air_quality_service import AirQualityService

DELHI_LATITUDE = 28.6139
DELHI_LONGITUDE = 77.2090
EXPECTED_PM25 = 110.0
EXPECTED_CO_MG = 1.5
EXPECTED_TEMP_C = 21.4
EXPECTED_POOR_AQI_MIN = 201
EXPECTED_POOR_AQI_MAX = 300
EXPECTED_HOURLY_POINTS = 3

SAMPLE_AQ_JSON: Dict[str, Any] = {
    "current": {
        "time": "2026-11-26T14:00",
        "pm2_5": 110.0,
        "pm10": 180.0,
        "carbon_monoxide": 1500.0,
        "nitrogen_dioxide": 55.0,
        "ozone": 48.0,
        "european_aqi": 82,
        "us_aqi": 179,
    },
    "hourly": {
        "time": ["2026-11-26T14:00", "2026-11-26T15:00", "2026-11-26T16:00"],
        "pm2_5": [110.0, 95.0, 88.0],
        "pm10": [180.0, 160.0, 145.0],
        "carbon_monoxide": [1500.0, 1400.0, 1300.0],
        "nitrogen_dioxide": [55.0, 50.0, 48.0],
        "ozone": [48.0, 52.0, 50.0],
        "european_aqi": [82, 75, 70],
        "us_aqi": [179, 171, 168],
    },
}

SAMPLE_WX_JSON: Dict[str, Any] = {
    "current": {
        "time": "2026-11-26T14:00",
        "temperature_2m": 21.4,
        "relative_humidity_2m": 58.0,
        "wind_speed_10m": 5.2,
    },
    "hourly": {
        "time": ["2026-11-26T14:00", "2026-11-26T15:00", "2026-11-26T16:00"],
        "temperature_2m": [21.4, 21.8, 20.9],
        "relative_humidity_2m": [58.0, 56.0, 60.0],
        "wind_speed_10m": [5.2, 6.4, 5.8],
    },
}


@pytest.mark.anyio
async def test_parse_valid_open_meteo_response(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify valid Open-Meteo payloads parse into a model-estimate snapshot.

    Args:
        monkeypatch: Pytest fixture used to stub upstream Open-Meteo HTTP calls.
    """
    service = AirQualityService(Settings(GEMINI_API_KEY="", DATA_GOV_IN_API_KEY=""))

    async def _fake_fetch(_lat: float, _lon: float) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Return deterministic Open-Meteo air quality and weather payloads.

        Args:
            _lat: Target latitude (unused in stub).
            _lon: Target longitude (unused in stub).

        Returns:
            Tuple of stubbed air quality and weather response dictionaries.
        """
        return SAMPLE_AQ_JSON, SAMPLE_WX_JSON

    monkeypatch.setattr(service, "_fetch_open_meteo", _fake_fetch)

    snap = await service.get_air_quality(DELHI_LATITUDE, DELHI_LONGITUDE, city_name="Delhi")
    assert snap.status == "ok"
    assert snap.pollutants.pm2_5 == EXPECTED_PM25
    assert snap.pollutants.co == EXPECTED_CO_MG
    assert snap.weather.temperature_c == EXPECTED_TEMP_C
    assert snap.indian_aqi is not None
    assert EXPECTED_POOR_AQI_MIN <= snap.indian_aqi <= EXPECTED_POOR_AQI_MAX
    assert snap.category.category == "Poor"
    assert snap.provenance.is_model_estimate is True
    assert snap.provenance.is_official_observation is False
    assert snap.provenance.is_demo_data is False
    assert len(snap.hourly_forecast) == EXPECTED_HOURLY_POINTS


@pytest.mark.anyio
async def test_timeout_returns_unavailable_without_fake_data(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify upstream timeouts return an honest unavailable state without fake AQI.

    Args:
        monkeypatch: Pytest fixture used to simulate an upstream read timeout.
    """
    service = AirQualityService(Settings(GEMINI_API_KEY=""))

    async def _failing_fetch(_lat: float, _lon: float) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Raise ``httpx.ReadTimeout`` to simulate an upstream timeout.

        Args:
            _lat: Target latitude (unused in stub).
            _lon: Target longitude (unused in stub).

        Returns:
            Never returns; raises ``httpx.ReadTimeout``.
        """
        raise httpx.ReadTimeout("Timed out")

    monkeypatch.setattr(service, "_fetch_open_meteo", _failing_fetch)

    snap = await service.get_air_quality(
        DELHI_LATITUDE,
        DELHI_LONGITUDE,
        city_name="Delhi",
        use_demo_if_unavailable=False,
    )
    assert snap.status == "unavailable"
    assert snap.indian_aqi is None
    assert snap.pollutants.pm2_5 is None
    assert snap.provenance.source_type == "unavailable"
    assert snap.provenance.is_demo_data is False


@pytest.mark.anyio
async def test_explicit_demo_fallback_is_clearly_flagged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify opt-in demo fallback clearly marks provenance as demo data.

    Args:
        monkeypatch: Pytest fixture used to simulate an upstream connection failure.
    """
    service = AirQualityService(Settings(GEMINI_API_KEY=""))

    async def _failing_fetch(_lat: float, _lon: float) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Raise ``httpx.ConnectError`` to simulate offline connectivity.

        Args:
            _lat: Target latitude (unused in stub).
            _lon: Target longitude (unused in stub).

        Returns:
            Never returns; raises ``httpx.ConnectError``.
        """
        raise httpx.ConnectError("Offline")

    monkeypatch.setattr(service, "_fetch_open_meteo", _failing_fetch)

    snap = await service.get_air_quality(
        DELHI_LATITUDE,
        DELHI_LONGITUDE,
        city_name="Delhi",
        use_demo_if_unavailable=True,
    )
    assert snap.status == "ok"
    assert snap.provenance.is_demo_data is True
    assert snap.provenance.source_type == "demo_snapshot"
    assert "DEMO" in snap.provenance.primary_provider
