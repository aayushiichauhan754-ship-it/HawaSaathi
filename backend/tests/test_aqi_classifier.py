"""Unit tests for Indian CPCB NAQI calculation and classification."""

from app.models.air_quality import PollutantReadings
from app.services.aqi_classifier import (
    classify_indian_aqi,
    compute_indian_aqi,
    compute_sub_index,
)

VERY_POOR_AQI_MIN = 301
VERY_POOR_AQI_MAX = 400
GOOD_SAMPLE_AQI = 35
SATISFACTORY_SAMPLE_AQI = 85
MODERATE_SAMPLE_AQI = 160
POOR_SAMPLE_AQI = 240
VERY_POOR_SAMPLE_AQI = 350
SEVERE_SAMPLE_AQI = 440


def test_sub_index_pm25_boundaries() -> None:
    """Verify CPCB PM2.5 breakpoint boundary values map to exact sub-indices."""
    assert compute_sub_index("pm2_5", 0.0) == 0
    assert compute_sub_index("pm2_5", 30.0) == 50
    assert compute_sub_index("pm2_5", 60.0) == 100
    assert compute_sub_index("pm2_5", 90.0) == 200
    assert compute_sub_index("pm2_5", 120.0) == 300
    assert compute_sub_index("pm2_5", 250.0) == 400
    assert compute_sub_index("pm2_5", 450.0) == 500


def test_sub_index_handles_invalid_and_missing() -> None:
    """Verify missing, negative, or unsupported pollutant concentrations return None."""
    assert compute_sub_index("pm2_5", None) is None
    assert compute_sub_index("pm2_5", -5.0) is None
    assert compute_sub_index("unknown_gas", 20.0) is None


def test_compute_indian_aqi_picks_dominant_pollutant() -> None:
    """Verify overall Indian NAQI selects the highest sub-index and dominant pollutant."""
    readings = PollutantReadings(pm2_5=150.0, pm10=120.0, no2=40.0, o3=30.0, co=1.2)
    aqi, dominant = compute_indian_aqi(readings)
    assert aqi is not None
    assert VERY_POOR_AQI_MIN <= aqi <= VERY_POOR_AQI_MAX
    assert dominant == "PM2.5"


def test_compute_indian_aqi_empty_readings() -> None:
    """Verify empty pollutant readings yield ``(None, None)``."""
    aqi, dominant = compute_indian_aqi(PollutantReadings())
    assert aqi is None
    assert dominant is None


def test_classify_indian_aqi_all_categories() -> None:
    """Verify classification across every Indian NAQI category and unavailable state."""
    assert classify_indian_aqi(None).category == "Unavailable"
    assert classify_indian_aqi(GOOD_SAMPLE_AQI).category == "Good"
    assert classify_indian_aqi(SATISFACTORY_SAMPLE_AQI).category == "Satisfactory"
    assert classify_indian_aqi(MODERATE_SAMPLE_AQI).category == "Moderately Polluted"
    assert classify_indian_aqi(POOR_SAMPLE_AQI).category == "Poor"
    assert classify_indian_aqi(VERY_POOR_SAMPLE_AQI).category == "Very Poor"
    assert classify_indian_aqi(SEVERE_SAMPLE_AQI).category == "Severe"
