"""Tests for Open-Meteo parsing, caching, error handling, and demo isolation."""

import httpx
import pytest

from app.core.config import Settings
from app.services.air_quality_service import AirQualityService


SAMPLE_AQ_JSON = {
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

SAMPLE_WX_JSON = {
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
async def test_parse_valid_open_meteo_response(monkeypatch):
    service = AirQualityService(Settings(GEMINI_API_KEY="", DATA_GOV_IN_API_KEY=""))

    async def fake_fetch(lat: float, lon: float):
        return SAMPLE_AQ_JSON, SAMPLE_WX_JSON

    monkeypatch.setattr(service, "_fetch_open_meteo", fake_fetch)

    snap = await service.get_air_quality(28.6139, 77.2090, city_name="Delhi")
    assert snap.status == "ok"
    assert snap.pollutants.pm2_5 == 110.0
    # 1500 ug/m3 CO converts to 1.5 mg/m3
    assert snap.pollutants.co == 1.5
    assert snap.weather.temperature_c == 21.4
    assert snap.indian_aqi is not None and 201 <= snap.indian_aqi <= 300
    assert snap.category.category == "Poor"
    assert snap.provenance.is_model_estimate is True
    assert snap.provenance.is_official_observation is False
    assert snap.provenance.is_demo_data is False
    assert len(snap.hourly_forecast) == 3


@pytest.mark.anyio
async def test_timeout_returns_unavailable_without_fake_data(monkeypatch):
    service = AirQualityService(Settings(GEMINI_API_KEY=""))

    async def failing_fetch(lat: float, lon: float):
        raise httpx.ReadTimeout("Timed out")

    monkeypatch.setattr(service, "_fetch_open_meteo", failing_fetch)

    snap = await service.get_air_quality(28.6139, 77.2090, city_name="Delhi", use_demo_if_unavailable=False)
    assert snap.status == "unavailable"
    assert snap.indian_aqi is None
    assert snap.pollutants.pm2_5 is None
    assert snap.provenance.source_type == "unavailable"
    assert snap.provenance.is_demo_data is False


@pytest.mark.anyio
async def test_explicit_demo_fallback_is_clearly_flagged(monkeypatch):
    service = AirQualityService(Settings(GEMINI_API_KEY=""))

    async def failing_fetch(lat: float, lon: float):
        raise httpx.ConnectError("Offline")

    monkeypatch.setattr(service, "_fetch_open_meteo", failing_fetch)

    snap = await service.get_air_quality(28.6139, 77.2090, city_name="Delhi", use_demo_if_unavailable=True)
    assert snap.status == "ok"
    assert snap.provenance.is_demo_data is True
    assert snap.provenance.source_type == "demo_snapshot"
    assert "DEMO" in snap.provenance.primary_provider
