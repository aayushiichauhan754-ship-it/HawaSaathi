"""Unit tests for Indian CPCB NAQI calculation and classification."""

from app.models.air_quality import PollutantReadings
from app.services.aqi_classifier import (
    classify_indian_aqi,
    compute_indian_aqi,
    compute_sub_index,
)


def test_sub_index_pm25_boundaries():
    assert compute_sub_index("pm2_5", 0.0) == 0
    assert compute_sub_index("pm2_5", 30.0) == 50
    assert compute_sub_index("pm2_5", 60.0) == 100
    assert compute_sub_index("pm2_5", 90.0) == 200
    assert compute_sub_index("pm2_5", 120.0) == 300
    assert compute_sub_index("pm2_5", 250.0) == 400
    assert compute_sub_index("pm2_5", 450.0) == 500


def test_sub_index_handles_invalid_and_missing():
    assert compute_sub_index("pm2_5", None) is None
    assert compute_sub_index("pm2_5", -5.0) is None
    assert compute_sub_index("unknown_gas", 20.0) is None


def test_compute_indian_aqi_picks_dominant_pollutant():
    readings = PollutantReadings(pm2_5=150.0, pm10=120.0, no2=40.0, o3=30.0, co=1.2)
    aqi, dominant = compute_indian_aqi(readings)
    assert aqi is not None and 301 <= aqi <= 400
    assert dominant == "PM2.5"


def test_compute_indian_aqi_empty_readings():
    aqi, dominant = compute_indian_aqi(PollutantReadings())
    assert aqi is None
    assert dominant is None


def test_classify_indian_aqi_all_categories():
    assert classify_indian_aqi(None).category == "Unavailable"
    assert classify_indian_aqi(35).category == "Good"
    assert classify_indian_aqi(85).category == "Satisfactory"
    assert classify_indian_aqi(160).category == "Moderately Polluted"
    assert classify_indian_aqi(240).category == "Poor"
    assert classify_indian_aqi(350).category == "Very Poor"
    assert classify_indian_aqi(440).category == "Severe"

