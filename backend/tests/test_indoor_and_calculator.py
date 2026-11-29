"""Tests for Module C & D: Indoor Air Quality Intelligence and Impact Calculator."""

from app.models.calculator import ImpactCalculatorRequest
from app.models.indoor import IndoorAssessmentRequest
from app.services.calculator_service import calculate_emission_impact
from app.services.indoor_service import evaluate_indoor_air

HIGH_OUTDOOR_AQI = 340
MIN_CHECKLIST_ITEMS = 4
MIN_EXPECTED_DAILY_SAVED_KG = 5.9
MAX_EXPECTED_DAILY_SAVED_KG = 6.2
MIN_EXPECTED_PERCENT_REDUCTION = 70.0


def test_indoor_assessment_flags_biomass_and_coils_without_claiming_sensor() -> None:
    """Verify indoor assessment elevates risk appropriately and avoids sensor claims."""
    res = evaluate_indoor_air(
        IndoorAssessmentRequest(
            room_type="bedroom",
            cooking_practice="lpg_without_exhaust",
            ventilation="poor_or_blocked",
            indoor_smoke_source="mosquito_coils",
            filtration="none",
            outdoor_indian_aqi=HIGH_OUTDOOR_AQI,
        )
    )
    assert res.risk_tier in ("Elevated Indoor Burden", "High Indoor Burden")
    assert len(res.checklist) >= MIN_CHECKLIST_ITEMS
    assert "cannot measure actual indoor aqi" in res.measurement_disclaimer.lower()
    assert str(HIGH_OUTDOOR_AQI) in res.ventilation_timing_advice


def test_emission_calculator_math_and_transparency() -> None:
    """Verify CO2e impact calculations and city-wide AQI disclaimers."""
    res = calculate_emission_impact(
        ImpactCalculatorRequest(
            round_trip_commute_km=20.0,
            current_commute="petrol_car_solo",
            alternative_commute="metro_rail",
            daily_electricity_kwh_saved=2.0,
            weekly_organic_waste_kg_diverted_from_burning=7.0,
            active_days_per_week=5,
        )
    )
    assert MIN_EXPECTED_DAILY_SAVED_KG <= res.daily.saved_kg_co2e <= MAX_EXPECTED_DAILY_SAVED_KG
    assert res.weekly.saved_kg_co2e > res.daily.saved_kg_co2e
    assert res.monthly.saved_kg_co2e > res.weekly.saved_kg_co2e
    assert res.percent_reduction > MIN_EXPECTED_PERCENT_REDUCTION
    assert "does not measurably alter city-wide aqi" in res.city_aqi_disclaimer.lower()
