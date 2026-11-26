"""Models for Module D: Sustainable Lifestyle & Emission Impact Calculator."""

from typing import Dict, List, Literal
from pydantic import BaseModel, Field


CommuteChoice = Literal[
    "petrol_car_solo",
    "diesel_car_solo",
    "two_wheeler_petrol",
    "auto_rickshaw_cng",
    "carpool_2_person",
    "carpool_3_person",
    "city_bus",
    "metro_rail",
    "ev_two_wheeler",
    "bicycle_or_walk",
]


class ImpactCalculatorRequest(BaseModel):
    """Daily activity inputs comparing baseline vs sustainable alternative."""

    round_trip_commute_km: float = Field(default=18.0, ge=0.0, le=200.0)
    current_commute: CommuteChoice = "petrol_car_solo"
    alternative_commute: CommuteChoice = "metro_rail"
    daily_electricity_kwh_saved: float = Field(
        default=2.0,
        ge=0.0,
        le=50.0,
        description="e.g., setting AC to 25C, LED/BLDC fan usage, unplugging standby loads",
    )
    weekly_organic_waste_kg_diverted_from_burning: float = Field(
        default=4.0,
        ge=0.0,
        le=100.0,
        description="Kg/week of dry leaves or household waste composted/segregated instead of burned",
    )
    active_days_per_week: int = Field(default=5, ge=1, le=7)


class PeriodImpact(BaseModel):
    """Emission metrics over a given horizon."""

    baseline_kg_co2e: float
    alternative_kg_co2e: float
    saved_kg_co2e: float


class BreakdownRow(BaseModel):
    """Per-category comparison row."""

    category: str
    daily_baseline_kg: float
    daily_alternative_kg: float
    daily_saved_kg: float
    notes: str


class ImpactCalculatorResponse(BaseModel):
    """Transparent emission comparison output with assumptions and limitations."""

    daily: PeriodImpact
    weekly: PeriodImpact
    monthly: PeriodImpact
    annual_projected_saved_kg_co2e: float
    percent_reduction: float
    breakdown: List[BreakdownRow]
    assumptions: List[str]
    emission_factors_used: Dict[str, float]
    environmental_explanation: str
    city_aqi_disclaimer: str

