"""Models for Module C: Indoor Air Quality Intelligence."""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field

DEFAULT_ROOM_SIZE_SQFT = 180
MIN_ROOM_SIZE_SQFT = 40
MAX_ROOM_SIZE_SQFT = 3000
MIN_OUTDOOR_AQI = 0
MAX_OUTDOOR_AQI = 500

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
    """User-selected indoor environment profile for risk assessment.

    Attributes:
        room_type: Target room classification.
        cooking_practice: Primary cooking fuel and exhaust setup.
        ventilation: Available fresh-air exchange configuration.
        indoor_smoke_source: Presence of indoor combustion smoke sources.
        filtration: Available indoor air filtration equipment.
        room_size_sqft: Approximate floor area in square feet.
        outdoor_indian_aqi: Optional current outdoor Indian NAQI for timing advice.
    """

    room_type: RoomType = "living_room"
    cooking_practice: CookingPractice = "lpg_with_exhaust"
    ventilation: VentilationType = "cross_ventilation_windows"
    indoor_smoke_source: IndoorSmokeSource = "none"
    filtration: FiltrationType = "none"
    room_size_sqft: Optional[int] = Field(
        default=DEFAULT_ROOM_SIZE_SQFT,
        ge=MIN_ROOM_SIZE_SQFT,
        le=MAX_ROOM_SIZE_SQFT,
    )
    outdoor_indian_aqi: Optional[int] = Field(
        default=None,
        ge=MIN_OUTDOOR_AQI,
        le=MAX_OUTDOOR_AQI,
    )


class IndoorActionItem(BaseModel):
    """Checklist item with practical mitigation step and scientific rationale.

    Attributes:
        id: Unique checklist item identifier.
        title: Concise action title.
        priority: Action priority tier.
        category: Indoor mitigation domain category.
        action_step: Specific practical instruction.
        why_it_matters: Environmental health rationale.
    """

    id: str
    title: str
    priority: Literal["high", "medium", "good_habit"]
    category: Literal["source_control", "ventilation", "filtration", "dust_hygiene"]
    action_step: str
    why_it_matters: str


class IndoorAssessmentResponse(BaseModel):
    """Structured indoor air guidance without fabricating indoor sensor readings.

    Attributes:
        risk_tier: Qualitative indoor pollution burden classification.
        summary: Overview tailored to the assessed room profile.
        ventilation_timing_advice: Outdoor-aware window ventilation guidance.
        identified_sources: List of probable indoor emission or accumulation drivers.
        checklist: Prioritized indoor air quality mitigation steps.
        measurement_disclaimer: Explicit statement that indoor AQI is not directly measured.
    """

    risk_tier: Literal[
        "Low Concern",
        "Moderate Indoor Burden",
        "Elevated Indoor Burden",
        "High Indoor Burden",
    ]
    summary: str
    ventilation_timing_advice: str
    identified_sources: List[str]
    checklist: List[IndoorActionItem]
    measurement_disclaimer: str
