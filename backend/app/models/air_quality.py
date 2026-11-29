"""Models for air quality observations, forecasts, locations, and smart alerts."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator

from app.core.security import (
    CITY_NAME_MAX_LENGTH,
    MAX_LATITUDE,
    MAX_LONGITUDE,
    MIN_LATITUDE,
    MIN_LONGITUDE,
    sanitize_text,
    validate_latitude,
    validate_longitude,
)

COUNTRY_CODE_MAX_LENGTH = 10
TIMEZONE_MAX_LENGTH = 64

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

    name: str = Field(..., min_length=1, max_length=CITY_NAME_MAX_LENGTH)
    state: Optional[str] = Field(default=None, max_length=CITY_NAME_MAX_LENGTH)
    country: str = Field(default="India", max_length=CITY_NAME_MAX_LENGTH)
    country_code: Optional[str] = Field(default="IN", max_length=COUNTRY_CODE_MAX_LENGTH)
    latitude: float = Field(..., ge=MIN_LATITUDE, le=MAX_LATITUDE, allow_inf_nan=False)
    longitude: float = Field(..., ge=MIN_LONGITUDE, le=MAX_LONGITUDE, allow_inf_nan=False)
    timezone: Optional[str] = Field(default="Asia/Kolkata", max_length=TIMEZONE_MAX_LENGTH)
    population: Optional[int] = None

    @field_validator("name", "state", "country", "country_code", "timezone", mode="before")
    @classmethod
    def _clean_text_fields(cls, value: Optional[str]) -> Optional[str]:
        """Sanitize location string fields against control chars and markup tags.

        Args:
            value: Raw field value before Pydantic type coercion.

        Returns:
            Sanitized string value or ``None`` when omitted.
        """
        if value is None:
            return None
        if not isinstance(value, str):
            return value
        return sanitize_text(value, max_length=CITY_NAME_MAX_LENGTH, strip_html_tags=True)

    @field_validator("latitude")
    @classmethod
    def _check_lat(cls, value: float) -> float:
        """Validate latitude finiteness and bounds.

        Args:
            value: Candidate latitude value.

        Returns:
            Validated latitude float.
        """
        return validate_latitude(value)

    @field_validator("longitude")
    @classmethod
    def _check_lon(cls, value: float) -> float:
        """Validate longitude finiteness and bounds.

        Args:
            value: Candidate longitude value.

        Returns:
            Validated longitude float.
        """
        return validate_longitude(value)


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
