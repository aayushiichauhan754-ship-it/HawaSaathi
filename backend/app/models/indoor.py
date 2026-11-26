"""Models for Module C: Indoor Air Quality Intelligence."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


RoomType = Literal["living_room", "bedroom", "kitchen", "home_office", "kids_room"]
CookingPractice = Literal[
    "lpg_with_exhaust",
    "lpg_without_exhaust",
    "induction_electric",
    "solid_fuel_or_biomass",
    "minimal_cooking",
]
VentilationType = Literal[
    "cross_ventilation_windows",
    "single_window_only",
    "exhaust_fan_available",
    "sealed_ac_only",
    "poor_or_blocked",
]
IndoorSmokeSource = Literal[
    "none",
    "incense_dhoop_diya",
    "mosquito_coils",
    "tobacco_smoke",
    "multiple_sources",
]
FiltrationType = Literal[
    "none",
    "hepa_air_purifier",
    "ac_basic_filter",
    "diy_box_fan_filter",
]


class IndoorAssessmentRequest(BaseModel):
    """User-selected indoor environment profile."""

    room_type: RoomType = "living_room"
    cooking_practice: CookingPractice = "lpg_with_exhaust"
    ventilation: VentilationType = "cross_ventilation_windows"
    indoor_smoke_source: IndoorSmokeSource = "none"
    filtration: FiltrationType = "none"
    room_size_sqft: Optional[int] = Field(default=180, ge=40, le=3000)
    outdoor_indian_aqi: Optional[int] = Field(default=None, ge=0, le=500)


class IndoorActionItem(BaseModel):
    """Checklist item with practical step and scientific rationale."""

    id: str
    title: str
    priority: Literal["high", "medium", "good_habit"]
    category: Literal["source_control", "ventilation", "filtration", "dust_hygiene"]
    action_step: str
    why_it_matters: str


class IndoorAssessmentResponse(BaseModel):
    """Structured indoor air guidance without fabricating indoor AQI measurements."""

    risk_tier: Literal["Low Concern", "Moderate Indoor Burden", "Elevated Indoor Burden", "High Indoor Burden"]
    summary: str
    ventilation_timing_advice: str
    identified_sources: List[str]
    checklist: List[IndoorActionItem]
    measurement_disclaimer: str

