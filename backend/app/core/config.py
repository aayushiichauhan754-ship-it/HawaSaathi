"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_ENV_PATH = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Centralized configuration for HawaSaathi backend."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_ENV_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "HawaSaathi API"
    app_version: str = "1.0.0"
    app_env: str = Field(default="development", alias="APP_ENV")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    cors_origins_raw: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="CORS_ORIGINS",
    )

    # AI Configuration (server-side only)
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")
    gemini_timeout_seconds: float = Field(default=15.0, alias="GEMINI_TIMEOUT_SECONDS")

    # External Environmental Data APIs
    open_meteo_aqi_url: str = "https://air-quality-api.open-meteo.com/v1/air-quality"
    open_meteo_weather_url: str = "https://api.open-meteo.com/v1/forecast"
    open_meteo_geocoding_url: str = "https://geocoding-api.open-meteo.com/v1/search"
    data_gov_in_cpcb_url: str = (
        "https://api.data.gov.in/resource/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69"
    )
    data_gov_in_api_key: str = Field(default="", alias="DATA_GOV_IN_API_KEY")
    http_timeout_seconds: float = 10.0

    # Caching and Rate Limiting
    air_quality_cache_ttl_seconds: int = Field(
        default=600, alias="AIR_QUALITY_CACHE_TTL_SECONDS"
    )
    geocoding_cache_ttl_seconds: int = Field(
        default=86400, alias="GEOCODING_CACHE_TTL_SECONDS"
    )
    ai_rate_limit_per_minute: int = Field(
        default=20, alias="AI_RATE_LIMIT_PER_MINUTE"
    )

    @property
    def cors_origins(self) -> List[str]:
        """Return parsed list of allowed CORS origins."""
        return [o.strip() for o in self.cors_origins_raw.split(",") if o.strip()]

    @property
    def gemini_configured(self) -> bool:
        """Whether a non-empty Gemini API key is configured."""
        return bool(self.gemini_api_key and self.gemini_api_key.strip())

    @property
    def cpcb_configured(self) -> bool:
        """Whether a data.gov.in CPCB API key is configured."""
        return bool(self.data_gov_in_api_key and self.data_gov_in_api_key.strip())


# Configurable Emission Factors (Transparent & Auditable)
# Sources: India GHG Platform / IPCC / DEFRA / CEA India Grid Baseline (CO2e)
EMISSION_FACTORS = {
    "commute_kg_co2e_per_km": {
        "petrol_car_solo": 0.192,      # Average mid-size petrol car in urban traffic
        "diesel_car_solo": 0.171,      # Average diesel passenger car
        "two_wheeler_petrol": 0.058,   # Indian 110-150cc petrol two-wheeler
        "auto_rickshaw_cng": 0.072,    # Shared/individual CNG 3-wheeler per passenger-km
        "carpool_2_person": 0.096,     # Petrol car shared by 2 commuters
        "carpool_3_person": 0.064,     # Petrol car shared by 3 commuters
        "city_bus": 0.045,             # Urban diesel/CNG bus per passenger-km
        "metro_rail": 0.028,           # Urban electric metro per passenger-km (India grid)
        "ev_two_wheeler": 0.018,       # Electric scooter charged on India grid
        "bicycle_or_walk": 0.0,        # Zero tailpipe/operational emissions
    },
    "electricity_kg_co2e_per_kwh": 0.716,  # CEA India weighted average grid emission factor
    "waste_burning_kg_co2e_per_kg": 1.45,  # Open burning of mixed municipal/leaf waste (CO2e + black carbon proxy note)
    "waste_compost_kg_co2e_per_kg": 0.08,  # Aerobic composting / segregated municipal processing
    "lpg_kg_co2e_per_kg": 2.98,            # Domestic LPG combustion
}


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings singleton."""
    return Settings()

