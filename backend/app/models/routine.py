"""Models for Module B: AI Personalized Daily Routine Planner."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator

from app.core.security import (
    CITY_NAME_MAX_LENGTH,
    MAX_LATITUDE,
    MAX_LONGITUDE,
    MIN_LATITUDE,
    MIN_LONGITUDE,
    strip_control_characters,
    strip_html,
    validate_city_name,
    validate_latitude,
    validate_longitude,
)

DEFAULT_COMMUTE_DURATION_MINUTES = 45
MAX_COMMUTE_DURATION_MINUTES = 360
HOUSEHOLD_ROUTINE_MAX_LENGTH = 300
MIN_ROUTINE_RECOMMENDATIONS = 3
MAX_ROUTINE_RECOMMENDATIONS = 6

UserRole = Literal["working_professional", "student", "homemaker", "outdoor_worker"]
CommuteMode = Literal[
    "private_car",
    "two_wheeler",
    "public_bus",
    "metro_rail",
    "carpool",
    "walk_or_cycle",
    "work_from_home",
]
ActivityPreference = Literal["outdoor_focused", "balanced", "mostly_indoor"]


class RoutinePreferences(BaseModel):
    """Lightweight user lifestyle inputs for personalized planning."""

    role: UserRole = "working_professional"
    commute_mode: CommuteMode = "metro_rail"
    commute_duration_minutes: int = Field(
        default=DEFAULT_COMMUTE_DURATION_MINUTES,
        ge=0,
        le=MAX_COMMUTE_DURATION_MINUTES,
    )
    activity_preference: ActivityPreference = "balanced"
    household_routine: str = Field(
        default="Morning cooking, daytime work/school, evening family walk",
        max_length=HOUSEHOLD_ROUTINE_MAX_LENGTH,
    )
    sensitive_household_members: bool = Field(
        default=False,
        description="Includes children, elderly, or respiratory-sensitive family members",
    )

    @field_validator("household_routine", mode="before")
    @classmethod
    def _clean_household_routine(cls, value: str) -> str:
        """Sanitize household routine description text.

        Args:
            value: Raw free-text household routine note.

        Returns:
            Sanitized plain text without control chars or HTML markup.
        """
        if not isinstance(value, str):
            return value
        return strip_html(strip_control_characters(value)).strip()


class RoutinePlanRequest(BaseModel):
    """Request payload to generate an adaptive daily routine."""

    latitude: float = Field(..., ge=MIN_LATITUDE, le=MAX_LATITUDE, allow_inf_nan=False)
    longitude: float = Field(..., ge=MIN_LONGITUDE, le=MAX_LONGITUDE, allow_inf_nan=False)
    city_name: str = Field(..., min_length=1, max_length=CITY_NAME_MAX_LENGTH)
    preferences: RoutinePreferences
    use_demo_if_unavailable: bool = False

    @field_validator("city_name", mode="before")
    @classmethod
    def _validate_city(cls, value: str) -> str:
        """Validate target city name against strict naming rules.

        Args:
            value: Raw city name string.

        Returns:
            Validated city name string.

        Raises:
            ValueError: If ``value`` is not a string or fails city validation.
        """
        if not isinstance(value, str):
            raise ValueError("City name must be a string.")
        return validate_city_name(value, max_length=CITY_NAME_MAX_LENGTH)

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


class RoutineRecommendationItem(BaseModel):
    """Single actionable recommendation within a time block."""

    time_block: Literal["Morning", "Afternoon", "Evening"]
    recommended_window: str
    what_to_do: str
    why_it_matters: str
    expected_benefit: str
    estimated_environmental_impact: str
    confidence_and_limitations: str


class StructuredRoutineAIOutput(BaseModel):
    """Strict schema requested from Gemini for routine generation."""

    summary: str = Field(description="2-sentence overview tailored to current AQI and user profile")
    aqi_context_note: str = Field(description="How today's pollutant levels and forecast shape the plan")
    recommendations: List[RoutineRecommendationItem] = Field(
        min_length=MIN_ROUTINE_RECOMMENDATIONS,
        max_length=MAX_ROUTINE_RECOMMENDATIONS,
    )


class RoutinePlanResponse(BaseModel):
    """Full response returned to frontend for the AI Routine Planner."""

    city_name: str
    indian_aqi: Optional[int] = None
    aqi_category: str
    data_source_type: str
    generation_mode: Literal["gemini_ai", "rule_based_fallback"]
    model_name: Optional[str] = None
    summary: str
    aqi_context_note: str
    recommendations: List[RoutineRecommendationItem]
    disclaimer: str
