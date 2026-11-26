"""Models for air quality observations, forecasts, locations, and smart alerts."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


AqiCategoryName = Literal[
    "Good",
    "Satisfactory",
    "Moderately Polluted",
    "Poor",
    "Very Poor",
    "Severe",
    "Unavailable",
]

DataSourceType = Literal[
    "model_estimate",
    "official_cpcb",
    "hybrid",
    "demo_snapshot",
    "unavailable",
]


class LocationResult(BaseModel):
    """Geocoded location entry."""

    name: str
    state: Optional[str] = None
    country: str = "India"
    country_code: Optional[str] = "IN"
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    timezone: Optional[str] = "Asia/Kolkata"
    population: Optional[int] = None


class PollutantReadings(BaseModel):
    """Current pollutant concentrations with units."""

    pm2_5: Optional[float] = Field(default=None, description="ug/m3")
    pm10: Optional[float] = Field(default=None, description="ug/m3")
    no2: Optional[float] = Field(default=None, description="ug/m3")
    o3: Optional[float] = Field(default=None, description="ug/m3")
    co: Optional[float] = Field(default=None, description="mg/m3 (converted from ug/m3 when needed)")


class WeatherReadings(BaseModel):
    """Current surface meteorological measurements."""

    temperature_c: Optional[float] = None
    humidity_pct: Optional[float] = None
    wind_speed_kmh: Optional[float] = None


class HourlyForecastPoint(BaseModel):
    """Single hourly air quality and weather forecast point."""

    time: str
    indian_aqi: Optional[int] = None
    us_aqi: Optional[int] = None
    pm2_5: Optional[float] = None
    pm10: Optional[float] = None
    no2: Optional[float] = None
    o3: Optional[float] = None
    co_mg_m3: Optional[float] = None
    temperature_c: Optional[float] = None
    humidity_pct: Optional[float] = None
    wind_speed_kmh: Optional[float] = None


class AqiCategoryInfo(BaseModel):
    """Structured AQI category classification and accessible guidance."""

    category: AqiCategoryName
    color_hex: str
    badge_tone: Literal["good", "satisfactory", "moderate", "poor", "very_poor", "severe", "neutral"]
    icon_name: str
    short_guidance: str
    dominant_pollutant: Optional[str] = None


class SmartAlert(BaseModel):
    """Threshold-based environmental alert with transparent reasoning."""

    id: str
    severity: Literal["info", "advisory", "warning", "critical"]
    title: str
    reason: str
    trigger_metric: str
    trigger_value: Optional[float] = None
    threshold_value: Optional[float] = None
    suggested_action: str
    time_window: Optional[str] = None


class CpcbStationSnapshot(BaseModel):
    """Official CPCB ground monitoring snapshot when available."""

    station_name: str
    city: str
    state: Optional[str] = None
    last_update: Optional[str] = None
    pollutant_id: Optional[str] = None
    pollutant_avg: Optional[float] = None
    source_label: str = "Official CPCB Ground Station (data.gov.in)"


class DataProvenance(BaseModel):
    """Explicit transparency about data origin, freshness, and limitations."""

    source_type: DataSourceType
    primary_provider: str
    is_official_observation: bool
    is_model_estimate: bool
    is_demo_data: bool = False
    freshness_label: str
    last_updated_iso: Optional[str] = None
    limitations_note: str


class AirQualitySnapshot(BaseModel):
    """Complete air quality, weather, forecast, and alert payload for a location."""

    status: Literal["ok", "unavailable"] = "ok"
    error_message: Optional[str] = None
    location: LocationResult
    indian_aqi: Optional[int] = None
    us_aqi: Optional[int] = None
    european_aqi: Optional[int] = None
    category: AqiCategoryInfo
    pollutants: PollutantReadings
    weather: WeatherReadings
    hourly_forecast: List[HourlyForecastPoint] = Field(default_factory=list)
    alerts: List[SmartAlert] = Field(default_factory=list)
    cpcb_station: Optional[CpcbStationSnapshot] = None
    provenance: DataProvenance
    best_outdoor_window: Optional[str] = None
    peak_pollution_window: Optional[str] = None

