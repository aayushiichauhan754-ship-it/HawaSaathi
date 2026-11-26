"""Models for Module B: AI Personalized Daily Routine Planner."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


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
    commute_duration_minutes: int = Field(default=45, ge=0, le=360)
    activity_preference: ActivityPreference = "balanced"
    household_routine: str = Field(
        default="Morning cooking, daytime work/school, evening family walk",
        max_length=300,
    )
    sensitive_household_members: bool = Field(
        default=False,
        description="Includes children, elderly, or respiratory-sensitive family members",
    )


class RoutinePlanRequest(BaseModel):
    """Request payload to generate an adaptive daily routine."""

    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    city_name: str = Field(..., min_length=1, max_length=120)
    preferences: RoutinePreferences
    use_demo_if_unavailable: bool = False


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
    recommendations: List[RoutineRecommendationItem] = Field(min_length=3, max_length=6)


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

