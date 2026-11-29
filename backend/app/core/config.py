"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Dict, List, TypedDict

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_APP_PORT = 8000
DEFAULT_GEMINI_TIMEOUT_SECONDS = 15.0
DEFAULT_HTTP_TIMEOUT_SECONDS = 10.0
DEFAULT_AIR_QUALITY_CACHE_TTL_SECONDS = 600
DEFAULT_GEOCODING_CACHE_TTL_SECONDS = 86400
DEFAULT_DATA_RATE_LIMIT_PER_MINUTE = 60
DEFAULT_AI_RATE_LIMIT_PER_MINUTE = 10
DEFAULT_HEALTH_RATE_LIMIT_PER_MINUTE = 100
RATE_LIMIT_MIN_REQUESTS = 1
ROOT_ENV_PARENT_LEVEL = 3

COMMUTE_PETROL_CAR_SOLO_KG_PER_KM = 0.192
COMMUTE_DIESEL_CAR_SOLO_KG_PER_KM = 0.171
COMMUTE_TWO_WHEELER_PETROL_KG_PER_KM = 0.058
COMMUTE_AUTO_RICKSHAW_CNG_KG_PER_KM = 0.072
COMMUTE_CARPOOL_2_KG_PER_KM = 0.096
COMMUTE_CARPOOL_3_KG_PER_KM = 0.064
COMMUTE_CITY_BUS_KG_PER_KM = 0.045
COMMUTE_METRO_RAIL_KG_PER_KM = 0.028
COMMUTE_EV_TWO_WHEELER_KG_PER_KM = 0.018
COMMUTE_ZERO_EMISSION_KG_PER_KM = 0.0
ELECTRICITY_KG_CO2E_PER_KWH = 0.716
WASTE_BURNING_KG_CO2E_PER_KG = 1.45
WASTE_COMPOST_KG_CO2E_PER_KG = 0.08
LPG_KG_CO2E_PER_KG = 2.98

ROOT_ENV_PATH = Path(__file__).resolve().parents[ROOT_ENV_PARENT_LEVEL] / ".env"


class EmissionFactorsConfig(TypedDict):
    """Typed structure for transparent India-calibrated emission factors."""

    commute_kg_co2e_per_km: Dict[str, float]
    electricity_kg_co2e_per_kwh: float
    waste_burning_kg_co2e_per_kg: float
    waste_compost_kg_co2e_per_kg: float
    lpg_kg_co2e_per_kg: float


class Settings(BaseSettings):
    """Centralized configuration for the HawaSaathi backend."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_ENV_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "HawaSaathi API"
    app_version: str = "1.0.0"
    app_env: str = Field(default="development", alias="APP_ENV")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=DEFAULT_APP_PORT, alias="APP_PORT")
    cors_origins_raw: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="CORS_ORIGINS",
    )
    force_https_in_production: bool = Field(
        default=True,
        alias="FORCE_HTTPS_IN_PRODUCTION",
    )

    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")
    gemini_timeout_seconds: float = Field(
        default=DEFAULT_GEMINI_TIMEOUT_SECONDS,
        alias="GEMINI_TIMEOUT_SECONDS",
    )

    open_meteo_aqi_url: str = "https://air-quality-api.open-meteo.com/v1/air-quality"
    open_meteo_weather_url: str = "https://api.open-meteo.com/v1/forecast"
    open_meteo_geocoding_url: str = "https://geocoding-api.open-meteo.com/v1/search"
    data_gov_in_cpcb_url: str = (
        "https://api.data.gov.in/resource/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69"
    )
    data_gov_in_api_key: str = Field(default="", alias="DATA_GOV_IN_API_KEY")
    http_timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS

    air_quality_cache_ttl_seconds: int = Field(
        default=DEFAULT_AIR_QUALITY_CACHE_TTL_SECONDS,
        alias="AIR_QUALITY_CACHE_TTL_SECONDS",
    )
    geocoding_cache_ttl_seconds: int = Field(
        default=DEFAULT_GEOCODING_CACHE_TTL_SECONDS,
        alias="GEOCODING_CACHE_TTL_SECONDS",
    )
    data_rate_limit_per_minute: int = Field(
        default=DEFAULT_DATA_RATE_LIMIT_PER_MINUTE,
        ge=RATE_LIMIT_MIN_REQUESTS,
        alias="DATA_RATE_LIMIT_PER_MINUTE",
    )
    ai_rate_limit_per_minute: int = Field(
        default=DEFAULT_AI_RATE_LIMIT_PER_MINUTE,
        ge=RATE_LIMIT_MIN_REQUESTS,
        alias="AI_RATE_LIMIT_PER_MINUTE",
    )
    health_rate_limit_per_minute: int = Field(
        default=DEFAULT_HEALTH_RATE_LIMIT_PER_MINUTE,
        ge=RATE_LIMIT_MIN_REQUESTS,
        alias="HEALTH_RATE_LIMIT_PER_MINUTE",
    )

    @property
    def is_production(self) -> bool:
        """Check whether the application is running in production mode.

        Returns:
            ``True`` when ``APP_ENV`` is configured as ``"production"``.
        """
        return self.app_env.strip().lower() == "production"

    @property
    def cors_origins(self) -> List[str]:
        """Parse explicit allowed HTTP/HTTPS CORS origins, excluding wildcards.

        Returns:
            Ordered list of sanitized origin URLs without trailing slashes.
        """
        origins: List[str] = []
        for raw_origin in self.cors_origins_raw.split(","):
            origin = raw_origin.strip().rstrip("/")
            if not origin or origin == "*":
                continue
            if origin.startswith("https://") or origin.startswith("http://"):
                origins.append(origin)
        return origins

    @property
    def gemini_configured(self) -> bool:
        """Check whether a non-empty Gemini API key is configured.

        Returns:
            ``True`` when ``GEMINI_API_KEY`` contains non-whitespace characters.
        """
        return bool(self.gemini_api_key and self.gemini_api_key.strip())

    @property
    def cpcb_configured(self) -> bool:
        """Check whether a data.gov.in CPCB API key is configured.

        Returns:
            ``True`` when ``DATA_GOV_IN_API_KEY`` contains non-whitespace characters.
        """
        return bool(self.data_gov_in_api_key and self.data_gov_in_api_key.strip())


EMISSION_FACTORS: EmissionFactorsConfig = {
    "commute_kg_co2e_per_km": {
        "petrol_car_solo": COMMUTE_PETROL_CAR_SOLO_KG_PER_KM,
        "diesel_car_solo": COMMUTE_DIESEL_CAR_SOLO_KG_PER_KM,
        "two_wheeler_petrol": COMMUTE_TWO_WHEELER_PETROL_KG_PER_KM,
        "auto_rickshaw_cng": COMMUTE_AUTO_RICKSHAW_CNG_KG_PER_KM,
        "carpool_2_person": COMMUTE_CARPOOL_2_KG_PER_KM,
        "carpool_3_person": COMMUTE_CARPOOL_3_KG_PER_KM,
        "city_bus": COMMUTE_CITY_BUS_KG_PER_KM,
        "metro_rail": COMMUTE_METRO_RAIL_KG_PER_KM,
        "ev_two_wheeler": COMMUTE_EV_TWO_WHEELER_KG_PER_KM,
        "bicycle_or_walk": COMMUTE_ZERO_EMISSION_KG_PER_KM,
    },
    "electricity_kg_co2e_per_kwh": ELECTRICITY_KG_CO2E_PER_KWH,
    "waste_burning_kg_co2e_per_kg": WASTE_BURNING_KG_CO2E_PER_KG,
    "waste_compost_kg_co2e_per_kg": WASTE_COMPOST_KG_CO2E_PER_KG,
    "lpg_kg_co2e_per_kg": LPG_KG_CO2E_PER_KG,
}


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings singleton.

    Returns:
        Singleton :class:`Settings` instance loaded from environment config.
    """
    return Settings()
