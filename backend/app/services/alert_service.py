"""Threshold-based smart alerts derived strictly from real or explicitly labeled forecast data."""

import logging
from typing import List, Literal, Optional, Tuple

from app.models.air_quality import (
    HourlyForecastPoint,
    PollutantReadings,
    SmartAlert,
    WeatherReadings,
)

logger = logging.getLogger(__name__)

AQI_SEVERE_THRESHOLD = 400
AQI_VERY_POOR_THRESHOLD = 300
AQI_POOR_THRESHOLD = 200
AQI_STAGNANT_MIN_THRESHOLD = 150

PM25_ELEVATED_THRESHOLD = 90.0
PM25_WARNING_THRESHOLD = 120.0
NAAQS_PM25_24H_STANDARD = 60.0

STAGNANT_WIND_SPEED_KMH = 6.0

FORECAST_HORIZON_HOURS = 24
FORECAST_SPIKE_DELTA_THRESHOLD = 45
FORECAST_VERY_POOR_MIN_AQI = 301
FORECAST_CLEANER_DROP_THRESHOLD = 40
FORECAST_CLEANER_MAX_AQI = 200

FALLBACK_MIN_AQI = 999
FALLBACK_MAX_AQI = 0
TIME_HHMM_LENGTH = 5
ROUND_DECIMALS = 1

AlertSeverity = Literal["info", "advisory", "warning", "critical"]
AqiAlertSpec = Tuple[int, str, AlertSeverity, str, str, str, str]

_AQI_ALERT_SPECS: Tuple[AqiAlertSpec, ...] = (
    (
        AQI_SEVERE_THRESHOLD,
        "aqi-severe",
        "critical",
        "Severe Air Pollution Episode",
        "exceeding the Severe threshold (>400).",
        "Avoid prolonged outdoor exertion, keep windows sealed during haze peaks, and reduce indoor smoke sources.",
        "Immediate",
    ),
    (
        AQI_VERY_POOR_THRESHOLD,
        "aqi-very-poor",
        "warning",
        "Very Poor Air Quality Advisory",
        "above the Very Poor threshold (>300).",
        "Move morning/evening walks indoors and choose metro/carpool over open two-wheeler commutes.",
        "Current conditions",
    ),
    (
        AQI_POOR_THRESHOLD,
        "aqi-poor",
        "advisory",
        "Elevated Pollution Levels",
        "exceeding the Poor threshold (>200).",
        "Limit high-intensity outdoor workouts and keep indoor cooking exhaust running.",
        "Current conditions",
    ),
)


def _build_aqi_threshold_alert(indian_aqi: int) -> Optional[SmartAlert]:
    """Build an alert when current Indian NAQI exceeds Poor/Very Poor/Severe thresholds.

    Args:
        indian_aqi: Current estimated Indian NAQI score.

    Returns:
        Matching ``SmartAlert`` if a threshold is crossed, otherwise ``None``.
    """
    for threshold, alert_id, severity, title, suffix, action, window in _AQI_ALERT_SPECS:
        if indian_aqi > threshold:
            return SmartAlert(
                id=alert_id,
                severity=severity,
                title=title,
                reason=f"Estimated Indian AQI is {indian_aqi}, {suffix}",
                trigger_metric="Indian NAQI",
                trigger_value=float(indian_aqi),
                threshold_value=float(threshold),
                suggested_action=action,
                time_window=window,
            )
    return None


def _build_pm25_alert(pm2_5: Optional[float]) -> Optional[SmartAlert]:
    """Build an alert when fine particulate matter exceeds the elevated threshold.

    Args:
        pm2_5: Current PM2.5 concentration in ug/m3.

    Returns:
        ``SmartAlert`` if PM2.5 exceeds ``PM25_ELEVATED_THRESHOLD``, otherwise ``None``.
    """
    if pm2_5 is None or pm2_5 <= PM25_ELEVATED_THRESHOLD:
        return None
    severity: AlertSeverity = "warning" if pm2_5 > PM25_WARNING_THRESHOLD else "advisory"
    return SmartAlert(
        id="pm25-elevated",
        severity=severity,
        title="High Fine Particulate (PM2.5) Concentration",
        reason=f"PM2.5 is {pm2_5:.1f} ug/m3, above India's 24-hr standard of {int(NAAQS_PM25_24H_STANDARD)} ug/m3.",
        trigger_metric="PM2.5 (ug/m3)",
        trigger_value=round(pm2_5, ROUND_DECIMALS),
        threshold_value=PM25_ELEVATED_THRESHOLD,
        suggested_action="Use a fitted N95/KN95 mask during roadside travel and damp-mop indoor floors.",
        time_window="Current conditions",
    )


def _build_stagnant_wind_alert(indian_aqi: int, wind_speed_kmh: Optional[float]) -> Optional[SmartAlert]:
    """Build a dispersion advisory when calm wind coincides with elevated AQI.

    Args:
        indian_aqi: Current estimated Indian NAQI score.
        wind_speed_kmh: Surface wind speed in km/h.

    Returns:
        ``SmartAlert`` for low dispersion if conditions match, otherwise ``None``.
    """
    calm = wind_speed_kmh is not None and wind_speed_kmh < STAGNANT_WIND_SPEED_KMH
    if not calm or indian_aqi <= AQI_STAGNANT_MIN_THRESHOLD:
        return None
    reason = f"Surface wind is calm at {wind_speed_kmh:.1f} km/h while AQI is {indian_aqi}; low wind slows smog dispersion."
    return SmartAlert(
        id="stagnant-dispersion",
        severity="info",
        title="Low Wind Dispersion Conditions",
        reason=reason,
        trigger_metric="Wind speed (km/h)",
        trigger_value=round(wind_speed_kmh, ROUND_DECIMALS),
        threshold_value=STAGNANT_WIND_SPEED_KMH,
        suggested_action="Wait until afternoon warmth (12 PM - 4 PM) if you need brief cross-ventilation.",
        time_window="Next 6 hours",
    )


def _build_peak_forecast_alert(indian_aqi: int, peak_pt: HourlyForecastPoint) -> Optional[SmartAlert]:
    """Build a forecast spike alert when an upcoming hour peaks significantly.

    Args:
        indian_aqi: Current estimated Indian NAQI score.
        peak_pt: Hourly forecast point with maximum predicted AQI.

    Returns:
        ``SmartAlert`` if a major peak is forecasted, otherwise ``None``.
    """
    peak_aqi = peak_pt.indian_aqi
    if peak_aqi is None or (peak_aqi - indian_aqi < FORECAST_SPIKE_DELTA_THRESHOLD and peak_aqi < FORECAST_VERY_POOR_MIN_AQI):
        return None
    peak_hour = peak_pt.time.split("T")[-1][:TIME_HHMM_LENGTH]
    severity: AlertSeverity = "warning" if peak_aqi >= FORECAST_VERY_POOR_MIN_AQI else "advisory"
    threshold = float(max(indian_aqi + FORECAST_SPIKE_DELTA_THRESHOLD, FORECAST_VERY_POOR_MIN_AQI))
    return SmartAlert(
        id="forecast-peak-smog",
        severity=severity,
        title="Upcoming Poor Air-Quality Window",
        reason=f"Hourly forecast indicates Indian AQI peaking around {peak_aqi} near {peak_hour} local time.",
        trigger_metric="24h Forecast Peak AQI",
        trigger_value=float(peak_aqi),
        threshold_value=threshold,
        suggested_action="Schedule errands and outdoor transit away from this peak window where feasible.",
        time_window=f"Around {peak_hour}",
    )


def _build_cleaner_window_alert(indian_aqi: int, min_pt: HourlyForecastPoint) -> Optional[SmartAlert]:
    """Build an informational alert when a significantly cleaner window is forecast.

    Args:
        indian_aqi: Current estimated Indian NAQI score.
        min_pt: Hourly forecast point with minimum predicted AQI.

    Returns:
        ``SmartAlert`` if a cleaner outdoor window is expected, otherwise ``None``.
    """
    min_aqi = min_pt.indian_aqi
    if min_aqi is None or min_aqi > FORECAST_CLEANER_MAX_AQI or (indian_aqi - min_aqi < FORECAST_CLEANER_DROP_THRESHOLD):
        return None
    best_hour = min_pt.time.split("T")[-1][:TIME_HHMM_LENGTH]
    return SmartAlert(
        id="forecast-cleaner-window",
        severity="info",
        title="Cleaner Air Window Forecasted",
        reason=f"Forecast indicates AQI dipping to ~{min_aqi} around {best_hour} local time, improving dispersion.",
        trigger_metric="24h Forecast Minimum AQI",
        trigger_value=float(min_aqi),
        threshold_value=float(indian_aqi - FORECAST_CLEANER_DROP_THRESHOLD),
        suggested_action="Use this cleaner window for brief ventilation or essential outdoor errands.",
        time_window=f"Around {best_hour}",
    )


def _build_forecast_alerts(
    indian_aqi: int,
    hourly_forecast: List[HourlyForecastPoint],
) -> List[SmartAlert]:
    """Evaluate the 24-hour forecast for upcoming smog peaks or cleaner windows.

    Args:
        indian_aqi: Current estimated Indian NAQI score.
        hourly_forecast: Hourly forecast sequence.

    Returns:
        List of forecast-driven ``SmartAlert`` entries.
    """
    valid_forecast = [
        pt for pt in hourly_forecast[:FORECAST_HORIZON_HOURS] if pt.indian_aqi is not None
    ]
    if not valid_forecast:
        return []

    peak_pt = max(valid_forecast, key=lambda pt: pt.indian_aqi or FALLBACK_MAX_AQI)
    min_pt = min(valid_forecast, key=lambda pt: pt.indian_aqi or FALLBACK_MIN_AQI)

    candidates = (
        _build_peak_forecast_alert(indian_aqi, peak_pt),
        _build_cleaner_window_alert(indian_aqi, min_pt),
    )
    return [alert for alert in candidates if alert is not None]


def generate_smart_alerts(
    indian_aqi: Optional[int],
    pollutants: PollutantReadings,
    weather: WeatherReadings,
    hourly_forecast: List[HourlyForecastPoint],
) -> List[SmartAlert]:
    """Generate transparent, threshold-driven alerts explaining why each triggered.

    Args:
        indian_aqi: Current estimated Indian NAQI value, or ``None``.
        pollutants: Current pollutant readings.
        weather: Current surface weather readings.
        hourly_forecast: Upcoming hourly forecast points.

    Returns:
        Ordered list of triggered ``SmartAlert`` objects.
    """
    if indian_aqi is None:
        return []

    candidates = (
        _build_aqi_threshold_alert(indian_aqi),
        _build_pm25_alert(pollutants.pm2_5),
        _build_stagnant_wind_alert(indian_aqi, weather.wind_speed_kmh),
    )
    alerts: List[SmartAlert] = [alert for alert in candidates if alert is not None]
    alerts.extend(_build_forecast_alerts(indian_aqi, hourly_forecast))
    logger.debug("Generated %d smart alert(s) for Indian AQI %d", len(alerts), indian_aqi)
    return alerts
