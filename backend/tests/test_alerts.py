"""Tests for Module G: threshold-based smart alerts."""

from app.models.air_quality import HourlyForecastPoint, PollutantReadings, WeatherReadings
from app.services.alert_service import generate_smart_alerts

SEVERE_INDIAN_AQI = 415
GOOD_INDIAN_AQI = 35


def test_alerts_trigger_for_severe_and_stagnant_conditions() -> None:
    """Verify severe AQI, PM2.5, stagnant wind, and cleaner-window alerts trigger."""
    pollutants = PollutantReadings(pm2_5=265.0, pm10=380.0, no2=85.0, o3=35.0, co=2.1)
    weather = WeatherReadings(temperature_c=14.0, humidity_pct=82.0, wind_speed_kmh=3.5)
    hourly = [
        HourlyForecastPoint(time="2026-11-26T18:00", indian_aqi=420, pm2_5=270.0),
        HourlyForecastPoint(time="2026-11-26T14:00", indian_aqi=195, pm2_5=88.0),
    ]
    alerts = generate_smart_alerts(SEVERE_INDIAN_AQI, pollutants, weather, hourly)
    ids = {alert.id for alert in alerts}
    assert "aqi-severe" in ids
    assert "pm25-elevated" in ids
    assert "stagnant-dispersion" in ids
    assert "forecast-cleaner-window" in ids


def test_no_alerts_when_air_is_good_and_windy() -> None:
    """Verify no alerts are raised under clean, well-dispersed conditions."""
    pollutants = PollutantReadings(pm2_5=18.0, pm10=32.0, no2=20.0, o3=28.0, co=0.4)
    weather = WeatherReadings(temperature_c=26.0, humidity_pct=50.0, wind_speed_kmh=14.0)
    hourly = [HourlyForecastPoint(time="2026-11-26T14:00", indian_aqi=35, pm2_5=18.0)]
    alerts = generate_smart_alerts(GOOD_INDIAN_AQI, pollutants, weather, hourly)
    assert alerts == []
