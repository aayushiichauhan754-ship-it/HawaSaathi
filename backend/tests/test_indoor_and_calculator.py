"""Tests for Module C & D: Indoor Air Quality Intelligence & Impact Calculator."""

from app.models.calculator import ImpactCalculatorRequest
from app.models.indoor import IndoorAssessmentRequest
from app.services.calculator_service import calculate_emission_impact
from app.services.indoor_service import evaluate_indoor_air


def test_indoor_assessment_flags_biomass_and_coils_without_claiming_sensor():
    res = evaluate_indoor_air(
        IndoorAssessmentRequest(
            room_type="bedroom",
            cooking_practice="lpg_without_exhaust",
            ventilation="poor_or_blocked",
            indoor_smoke_source="mosquito_coils",
            filtration="none",
            outdoor_indian_aqi=340,
        )
    )
    assert res.risk_tier in ("Elevated Indoor Burden", "High Indoor Burden")
    assert len(res.checklist) >= 4
    assert "cannot measure actual indoor aqi" in res.measurement_disclaimer.lower()
    assert "340" in res.ventilation_timing_advice


def test_emission_calculator_math_and_transparency():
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
    # 20 km * (0.192 - 0.028) = 3.28 kg/day commute saved
    # + 2.0 * 0.716 = 1.432 kg/day elec saved
    # + (7/7)*(1.45 - 0.08) = 1.37 kg/day waste saved
    # Total active daily saved ~ 6.08 kg
    assert 5.9 <= res.daily.saved_kg_co2e <= 6.2
    assert res.weekly.saved_kg_co2e > res.daily.saved_kg_co2e
    assert res.monthly.saved_kg_co2e > res.weekly.saved_kg_co2e
    assert res.percent_reduction > 70.0
    assert "does not measurably alter city-wide aqi" in res.city_aqi_disclaimer.lower()

