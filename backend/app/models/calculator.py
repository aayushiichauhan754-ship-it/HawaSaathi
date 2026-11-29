"""Models for Module D: Sustainable Lifestyle and Emission Impact Calculator."""

from typing import Dict, List, Literal

from pydantic import BaseModel, Field

DEFAULT_COMMUTE_KM = 18.0
MIN_COMMUTE_KM = 0.0
MAX_COMMUTE_KM = 200.0
DEFAULT_ELECTRICITY_KWH_SAVED = 2.0
MIN_ELECTRICITY_KWH_SAVED = 0.0
MAX_ELECTRICITY_KWH_SAVED = 50.0
DEFAULT_WASTE_KG_DIVERTED = 4.0
MIN_WASTE_KG_DIVERTED = 0.0
MAX_WASTE_KG_DIVERTED = 100.0
DEFAULT_ACTIVE_DAYS_PER_WEEK = 5
MIN_ACTIVE_DAYS_PER_WEEK = 1
MAX_ACTIVE_DAYS_PER_WEEK = 7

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
    """Daily activity inputs comparing baseline versus sustainable alternatives.

    Attributes:
        round_trip_commute_km: Total daily round-trip commute distance in km.
        current_commute: Baseline commute mode identifier.
        alternative_commute: Target lower-emission commute mode identifier.
        daily_electricity_kwh_saved: Daily household electricity savings in kWh.
        weekly_organic_waste_kg_diverted_from_burning: Weekly organic waste diverted (kg).
        active_days_per_week: Number of active commute days per week.
    """

    round_trip_commute_km: float = Field(
        default=DEFAULT_COMMUTE_KM,
        ge=MIN_COMMUTE_KM,
        le=MAX_COMMUTE_KM,
        allow_inf_nan=False,
    )
    current_commute: CommuteChoice = "petrol_car_solo"
    alternative_commute: CommuteChoice = "metro_rail"
    daily_electricity_kwh_saved: float = Field(
        default=DEFAULT_ELECTRICITY_KWH_SAVED,
        ge=MIN_ELECTRICITY_KWH_SAVED,
        le=MAX_ELECTRICITY_KWH_SAVED,
        allow_inf_nan=False,
        description="e.g., setting AC to 25C, LED/BLDC fan usage, unplugging standby loads",
    )
    weekly_organic_waste_kg_diverted_from_burning: float = Field(
        default=DEFAULT_WASTE_KG_DIVERTED,
        ge=MIN_WASTE_KG_DIVERTED,
        le=MAX_WASTE_KG_DIVERTED,
        allow_inf_nan=False,
        description="Kg/week of dry leaves or household waste composted/segregated instead of burned",
    )
    active_days_per_week: int = Field(
        default=DEFAULT_ACTIVE_DAYS_PER_WEEK,
        ge=MIN_ACTIVE_DAYS_PER_WEEK,
        le=MAX_ACTIVE_DAYS_PER_WEEK,
    )


class PeriodImpact(BaseModel):
    """Emission metrics aggregated over a specific time horizon.

    Attributes:
        baseline_kg_co2e: Baseline emissions in kg CO2e.
        alternative_kg_co2e: Alternative scenario emissions in kg CO2e.
        saved_kg_co2e: Net emissions avoided in kg CO2e.
    """

    baseline_kg_co2e: float
    alternative_kg_co2e: float
    saved_kg_co2e: float


class BreakdownRow(BaseModel):
    """Per-category daily emission comparison row.

    Attributes:
        category: Human-readable activity category label.
        daily_baseline_kg: Daily baseline emissions in kg CO2e.
        daily_alternative_kg: Daily alternative emissions in kg CO2e.
        daily_saved_kg: Daily emissions saved in kg CO2e.
        notes: Transparent calculation notes for this category.
    """

    category: str
    daily_baseline_kg: float
    daily_alternative_kg: float
    daily_saved_kg: float
    notes: str


class ImpactCalculatorResponse(BaseModel):
    """Transparent emission comparison output with assumptions and limitations.

    Attributes:
        daily: Active-day emission impact summary.
        weekly: Weekly emission impact summary.
        monthly: Monthly emission impact summary.
        annual_projected_saved_kg_co2e: Projected annual savings in kg CO2e.
        percent_reduction: Overall percentage reduction across modeled activities.
        breakdown: Per-category daily emission breakdown.
        assumptions: Explicit modeling assumptions.
        emission_factors_used: Dictionary of emission factors applied.
        environmental_explanation: Narrative summary of environmental co-benefits.
        city_aqi_disclaimer: Disclaimer on individual vs collective city AQI impact.
    """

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
