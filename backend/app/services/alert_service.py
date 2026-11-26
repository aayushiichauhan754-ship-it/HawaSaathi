"""Threshold-based smart alerts derived strictly from real or explicitly labeled forecast data."""

from typing import List, Optional
from app.models.air_quality import (
    HourlyForecastPoint,
    PollutantReadings,
    SmartAlert,
    WeatherReadings,
)


def generate_smart_alerts(
    indian_aqi: Optional[int],
    pollutants: PollutantReadings,
    weather: WeatherReadings,
    hourly_forecast: List[HourlyForecastPoint],
) -> List[SmartAlert]:
    """Generate transparent, threshold-driven alerts explaining why each alert triggered."""
    alerts: List[SmartAlert] = []

    if indian_aqi is None:
        return alerts

    # 1. Current AQI threshold alert
    if indian_aqi > 400:
        alerts.append(
            SmartAlert(
                id="aqi-severe",
                severity="critical",
                title="Severe Air Pollution Episode",
                reason=f"Estimated Indian AQI is {indian_aqi}, exceeding the Severe threshold (>400).",
                trigger_metric="Indian NAQI",
                trigger_value=float(indian_aqi),
                threshold_value=400.0,
                suggested_action="Avoid prolonged outdoor exertion, keep windows sealed during haze peaks, and reduce indoor smoke sources.",
                time_window="Immediate",
            )
        )
    elif indian_aqi > 300:
        alerts.append(
            SmartAlert(
                id="aqi-very-poor",
                severity="warning",
                title="Very Poor Air Quality Advisory",
                reason=f"Estimated Indian AQI is {indian_aqi}, above the Very Poor threshold (>300).",
                trigger_metric="Indian NAQI",
                trigger_value=float(indian_aqi),
                threshold_value=300.0,
                suggested_action="Move morning/evening walks indoors and choose metro/carpool over open two-wheeler commutes.",
                time_window="Current conditions",
            )
        )
    elif indian_aqi > 200:
        alerts.append(
            SmartAlert(
                id="aqi-poor",
                severity="advisory",
                title="Elevated Pollution Levels",
                reason=f"Estimated Indian AQI is {indian_aqi}, exceeding the Poor threshold (>200).",
                trigger_metric="Indian NAQI",
                trigger_value=float(indian_aqi),
                threshold_value=200.0,
                suggested_action="Limit high-intensity outdoor workouts and keep indoor cooking exhaust running.",
                time_window="Current conditions",
            )
        )

    # 2. Fine particulate (PM2.5) threshold alert
    if pollutants.pm2_5 is not None and pollutants.pm2_5 > 90.0:
        alerts.append(
            SmartAlert(
                id="pm25-elevated",
                severity="warning" if pollutants.pm2_5 > 120.0 else "advisory",
                title="High Fine Particulate (PM2.5) Concentration",
                reason=f"PM2.5 is {pollutants.pm2_5:.1f} ug/m3, well above India's 24-hr NAAQS standard of 60 ug/m3.",
                trigger_metric="PM2.5 (ug/m3)",
                trigger_value=round(pollutants.pm2_5, 1),
                threshold_value=90.0,
                suggested_action="Use a well-fitted N95/KN95 mask during unavoidable roadside travel and damp-mop indoor floors.",
                time_window="Current conditions",
            )
        )

    # 3. Winter inversion / stagnant wind alert
    if (
        weather.wind_speed_kmh is not None
        and weather.wind_speed_kmh < 6.0
        and indian_aqi > 150
    ):
        alerts.append(
            SmartAlert(
                id="stagnant-dispersion",
                severity="info",
                title="Low Wind Dispersion Conditions",
                reason=(
                    f"Surface wind is calm at {weather.wind_speed_kmh:.1f} km/h while AQI is {indian_aqi}. "
                    "Low wind slows pollutant dispersion and can trap morning/evening smog."
                ),
                trigger_metric="Wind speed (km/h)",
                trigger_value=round(weather.wind_speed_kmh, 1),
                threshold_value=6.0,
                suggested_action="Wait until afternoon warmth (typically 12 PM - 4 PM) if you need brief cross-ventilation.",
                time_window="Next 6 hours",
            )
        )

    # 4. Forecast deterioration / spike alert in next 24h
    valid_forecast = [pt for pt in hourly_forecast[:24] if pt.indian_aqi is not None]
    if valid_forecast:
        peak_pt = max(valid_forecast, key=lambda p: p.indian_aqi or 0)
        min_pt = min(valid_forecast, key=lambda p: p.indian_aqi or 999)
        if peak_pt.indian_aqi is not None and (
            peak_pt.indian_aqi - indian_aqi >= 45 or peak_pt.indian_aqi >= 301
        ):
            peak_hour = peak_pt.time.split("T")[-1][:5]
            alerts.append(
                SmartAlert(
                    id="forecast-peak-smog",
                    severity="warning" if peak_pt.indian_aqi >= 301 else "advisory",
                    title="Upcoming Poor Air-Quality Window",
                    reason=(
                        f"Hourly forecast indicates Indian AQI peaking around {peak_pt.indian_aqi} "
                        f"near {peak_hour} local time."
                    ),
                    trigger_metric="24h Forecast Peak AQI",
                    trigger_value=float(peak_pt.indian_aqi),
                    threshold_value=float(max(indian_aqi + 45, 301)),
                    suggested_action="Schedule errands and outdoor transit away from this peak window where feasible.",
                    time_window=f"Around {peak_hour}",
                )
            )
        if (
            min_pt.indian_aqi is not None
            and indian_aqi - min_pt.indian_aqi >= 40
            and min_pt.indian_aqi <= 200
        ):
            best_hour = min_pt.time.split("T")[-1][:5]
            alerts.append(
                SmartAlert(
                    id="forecast-cleaner-window",
                    severity="info",
                    title="Cleaner Air Window Forecasted",
                    reason=(
                        f"Forecast indicates AQI dipping to ~{min_pt.indian_aqi} around {best_hour} local time, "
                        "offering comparatively better dispersion."
                    ),
                    trigger_metric="24h Forecast Minimum AQI",
                    trigger_value=float(min_pt.indian_aqi),
                    threshold_value=float(indian_aqi - 40),
                    suggested_action="Use this cleaner window for brief household ventilation or essential outdoor errands.",
                    time_window=f"Around {best_hour}",
                )
            )

    return alerts

