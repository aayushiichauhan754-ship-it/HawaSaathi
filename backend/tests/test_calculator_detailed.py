"""Detailed edge-case tests for Module D: Emission Impact Calculator."""

from pydantic import ValidationError
import pytest

from app.core.config import EMISSION_FACTORS
from app.models.calculator import ImpactCalculatorRequest
from app.services.calculator_service import calculate_emission_impact

FIVE_ACTIVE_DAYS = 5
ONE_ACTIVE_DAY = 1
SEVEN_ACTIVE_DAYS = 7
COMMUTE_TEST_KM_10 = 10.0
COMMUTE_TEST_KM_15 = 15.0
COMMUTE_TEST_KM_20 = 20.0
HOUSEHOLD_ELECTRICITY_KWH = 3.0
HOUSEHOLD_WASTE_KG = 7.0
CO2E_ROUND_PRECISION = 2
ANNUAL_PRECISION = 1
WEEKS_PER_YEAR = 52.0
SCALING_TOLERANCE_KG = 0.05
EXPECTED_BREAKDOWN_ROWS = 3
EXPECTED_ASSUMPTIONS_COUNT = 4
INVALID_COMMUTE_LOW_KM = -1.0
INVALID_COMMUTE_HIGH_KM = 201.0
INVALID_ACTIVE_DAYS_HIGH = 8


def test_zero_everything_avoids_division_by_zero() -> None:
    """Verify all-zero calculator inputs produce zero impacts and avoid zero division."""
    res = calculate_emission_impact(
        ImpactCalculatorRequest(
            round_trip_commute_km=0.0,
            current_commute="petrol_car_solo",
            alternative_commute="bicycle_or_walk",
            daily_electricity_kwh_saved=0.0,
            weekly_organic_waste_kg_diverted_from_burning=0.0,
            active_days_per_week=FIVE_ACTIVE_DAYS,
        )
    )
    assert res.daily.baseline_kg_co2e == 0.0
    assert res.daily.alternative_kg_co2e == 0.0
    assert res.daily.saved_kg_co2e == 0.0
    assert res.weekly.saved_kg_co2e == 0.0
    assert res.monthly.saved_kg_co2e == 0.0
    assert res.annual_projected_saved_kg_co2e == 0.0
    assert res.percent_reduction == 0.0


def test_zero_commute_distance_preserves_household_savings() -> None:
    """Verify zero commute distance still counts electricity and waste savings."""
    res = calculate_emission_impact(
        ImpactCalculatorRequest(
            round_trip_commute_km=0.0,
            current_commute="diesel_car_solo",
            alternative_commute="metro_rail",
            daily_electricity_kwh_saved=HOUSEHOLD_ELECTRICITY_KWH,
            weekly_organic_waste_kg_diverted_from_burning=HOUSEHOLD_WASTE_KG,
            active_days_per_week=FIVE_ACTIVE_DAYS,
        )
    )
    commute_row = res.breakdown[0]
    assert commute_row.daily_baseline_kg == 0.0
    assert commute_row.daily_alternative_kg == 0.0
    assert commute_row.daily_saved_kg == 0.0
    assert res.weekly.saved_kg_co2e > 0.0
    assert res.percent_reduction > 0.0


@pytest.mark.parametrize(
    "mode,expected_factor",
    list(EMISSION_FACTORS["commute_kg_co2e_per_km"].items()),
)
def test_all_commute_modes_against_bicycle_or_walk(
    mode: str,
    expected_factor: float,
) -> None:
    """Verify every configured commute mode factor computes expected daily CO2e savings.

    Args:
        mode: Baseline commute mode identifier.
        expected_factor: Configured emission factor in kg CO2e per kilometer.
    """
    res = calculate_emission_impact(
        ImpactCalculatorRequest(
            round_trip_commute_km=COMMUTE_TEST_KM_10,
            current_commute=mode,  # type: ignore[arg-type]
            alternative_commute="bicycle_or_walk",
            daily_electricity_kwh_saved=0.0,
            weekly_organic_waste_kg_diverted_from_burning=0.0,
            active_days_per_week=FIVE_ACTIVE_DAYS,
        )
    )
    expected_daily = round(COMMUTE_TEST_KM_10 * expected_factor, CO2E_ROUND_PRECISION)
    assert res.daily.baseline_kg_co2e == expected_daily
    assert res.daily.alternative_kg_co2e == 0.0
    assert res.daily.saved_kg_co2e == expected_daily
    assert res.emission_factors_used[f"commute_{mode}_kg_per_km"] == expected_factor
    assert res.emission_factors_used["commute_bicycle_or_walk_kg_per_km"] == 0.0


def test_same_commute_mode_and_worse_alternative_mode() -> None:
    """Verify identical commute modes yield zero savings and worse alternatives go negative."""
    same_res = calculate_emission_impact(
        ImpactCalculatorRequest(
            round_trip_commute_km=COMMUTE_TEST_KM_15,
            current_commute="city_bus",
            alternative_commute="city_bus",
            daily_electricity_kwh_saved=0.0,
            weekly_organic_waste_kg_diverted_from_burning=0.0,
            active_days_per_week=FIVE_ACTIVE_DAYS,
        )
    )
    assert same_res.daily.saved_kg_co2e == 0.0
    assert same_res.percent_reduction == 0.0

    worse_res = calculate_emission_impact(
        ImpactCalculatorRequest(
            round_trip_commute_km=COMMUTE_TEST_KM_10,
            current_commute="metro_rail",
            alternative_commute="petrol_car_solo",
            daily_electricity_kwh_saved=0.0,
            weekly_organic_waste_kg_diverted_from_burning=0.0,
            active_days_per_week=FIVE_ACTIVE_DAYS,
        )
    )
    assert worse_res.daily.saved_kg_co2e < 0.0
    assert worse_res.weekly.saved_kg_co2e < 0.0
    assert worse_res.percent_reduction < 0.0


def _compute_commute_only_impact(active_days: int):
    """Run commute-only impact calculation for a specific number of active days.

    Args:
        active_days: Weekly commute days count in ``1..7``.

    Returns:
        Calculated ``ImpactCalculatorResponse``.
    """
    return calculate_emission_impact(
        ImpactCalculatorRequest(
            round_trip_commute_km=COMMUTE_TEST_KM_20,
            current_commute="petrol_car_solo",
            alternative_commute="ev_two_wheeler",
            daily_electricity_kwh_saved=0.0,
            weekly_organic_waste_kg_diverted_from_burning=0.0,
            active_days_per_week=active_days,
        )
    )


def test_active_days_per_week_scaling_and_output_metadata() -> None:
    """Verify active commute day scaling, annual projection, and metadata row counts."""
    one_day = _compute_commute_only_impact(ONE_ACTIVE_DAY)
    seven_days = _compute_commute_only_impact(SEVEN_ACTIVE_DAYS)
    assert seven_days.weekly.saved_kg_co2e == pytest.approx(
        one_day.weekly.saved_kg_co2e * SEVEN_ACTIVE_DAYS,
        abs=SCALING_TOLERANCE_KG,
    )
    assert seven_days.annual_projected_saved_kg_co2e == round(
        seven_days.weekly.saved_kg_co2e * WEEKS_PER_YEAR,
        ANNUAL_PRECISION,
    )
    assert len(seven_days.breakdown) == EXPECTED_BREAKDOWN_ROWS
    assert len(seven_days.assumptions) == EXPECTED_ASSUMPTIONS_COUNT


def test_calculator_request_rejects_out_of_range_inputs() -> None:
    """Verify out-of-range commute distances and active days fail Pydantic validation."""
    with pytest.raises(ValidationError):
        ImpactCalculatorRequest(round_trip_commute_km=INVALID_COMMUTE_LOW_KM)
    with pytest.raises(ValidationError):
        ImpactCalculatorRequest(round_trip_commute_km=INVALID_COMMUTE_HIGH_KM)
    with pytest.raises(ValidationError):
        ImpactCalculatorRequest(active_days_per_week=0)
    with pytest.raises(ValidationError):
        ImpactCalculatorRequest(active_days_per_week=INVALID_ACTIVE_DAYS_HIGH)
