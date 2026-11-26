"""Module D: Sustainable Lifestyle and Emission Impact Calculator."""

from app.core.config import EMISSION_FACTORS
from app.models.calculator import (
    BreakdownRow,
    ImpactCalculatorRequest,
    ImpactCalculatorResponse,
    PeriodImpact,
)


def calculate_emission_impact(req: ImpactCalculatorRequest) -> ImpactCalculatorResponse:
    """Calculate transparent daily, weekly, monthly, and annual CO2e emission comparisons."""
    commute_factors = EMISSION_FACTORS["commute_kg_co2e_per_km"]
    elec_factor = float(EMISSION_FACTORS["electricity_kg_co2e_per_kwh"])
    burn_factor = float(EMISSION_FACTORS["waste_burning_kg_co2e_per_kg"])
    compost_factor = float(EMISSION_FACTORS["waste_compost_kg_co2e_per_kg"])

    base_commute_factor = float(commute_factors[req.current_commute])
    alt_commute_factor = float(commute_factors[req.alternative_commute])

    # Commute averaged over active days vs 7-day calendar week
    active_daily_base_commute = req.round_trip_commute_km * base_commute_factor
    active_daily_alt_commute = req.round_trip_commute_km * alt_commute_factor
    weekly_base_commute = active_daily_base_commute * req.active_days_per_week
    weekly_alt_commute = active_daily_alt_commute * req.active_days_per_week

    # Electricity saving comparison (baseline includes extra wasted kWh vs avoided kWh)
    daily_elec_baseline = req.daily_electricity_kwh_saved * elec_factor
    daily_elec_alt = 0.0
    weekly_elec_baseline = daily_elec_baseline * 7.0
    weekly_elec_alt = 0.0

    # Waste burning vs composting/segregation
    weekly_waste_baseline = req.weekly_organic_waste_kg_diverted_from_burning * burn_factor
    weekly_waste_alt = req.weekly_organic_waste_kg_diverted_from_burning * compost_factor
    daily_waste_baseline = weekly_waste_baseline / 7.0
    daily_waste_alt = weekly_waste_alt / 7.0

    # Daily figures reflect an active day for commute + average daily household impact
    daily_base_total = round(active_daily_base_commute + daily_elec_baseline + daily_waste_baseline, 2)
    daily_alt_total = round(active_daily_alt_commute + daily_elec_alt + daily_waste_alt, 2)
    daily_saved = round(daily_base_total - daily_alt_total, 2)

    weekly_base_total = round(weekly_base_commute + weekly_elec_baseline + weekly_waste_baseline, 2)
    weekly_alt_total = round(weekly_alt_commute + weekly_elec_alt + weekly_waste_alt, 2)
    weekly_saved = round(weekly_base_total - weekly_alt_total, 2)

    # Monthly = 4.33 weeks (30.4 days average)
    month_multiplier = 30.0 / 7.0
    monthly_base_total = round(weekly_base_total * month_multiplier, 2)
    monthly_alt_total = round(weekly_alt_total * month_multiplier, 2)
    monthly_saved = round(monthly_base_total - monthly_alt_total, 2)

    annual_saved = round(weekly_saved * 52.0, 1)
    pct_reduction = (
        round((weekly_saved / weekly_base_total) * 100.0, 1)
        if weekly_base_total > 0
        else 0.0
    )

    breakdown = [
        BreakdownRow(
            category=f"Daily Commute ({req.round_trip_commute_km:.0f} km round trip, {req.active_days_per_week}d/wk)",
            daily_baseline_kg=round(active_daily_base_commute, 2),
            daily_alternative_kg=round(active_daily_alt_commute, 2),
            daily_saved_kg=round(active_daily_base_commute - active_daily_alt_commute, 2),
            notes=(
                f"{req.current_commute.replace('_', ' ')} ({base_commute_factor:.3f} kg/km) -> "
                f"{req.alternative_commute.replace('_', ' ')} ({alt_commute_factor:.3f} kg/km)"
            ),
        ),
        BreakdownRow(
            category="Household Electricity Conservation",
            daily_baseline_kg=round(daily_elec_baseline, 2),
            daily_alternative_kg=0.0,
            daily_saved_kg=round(daily_elec_baseline, 2),
            notes=f"{req.daily_electricity_kwh_saved:.1f} kWh/day saved x {elec_factor} kg CO2e/kWh (India grid average)",
        ),
        BreakdownRow(
            category="Waste Composting vs Open Burning",
            daily_baseline_kg=round(daily_waste_baseline, 2),
            daily_alternative_kg=round(daily_waste_alt, 2),
            daily_saved_kg=round(daily_waste_baseline - daily_waste_alt, 2),
            notes=(
                f"{req.weekly_organic_waste_kg_diverted_from_burning:.1f} kg/week diverted from open burning; "
                "also prevents local toxic PM2.5 smoke"
            ),
        ),
    ]

    assumptions = [
        f"Commute factors represent per-passenger-km tailpipe/grid averages (e.g., solo petrol car = {commute_factors['petrol_car_solo']} kg CO2e/km; metro = {commute_factors['metro_rail']} kg CO2e/km).",
        f"Electricity savings use India's weighted average grid factor of {elec_factor} kg CO2e/kWh (CEA baseline).",
        f"Open waste burning assumes {burn_factor} kg CO2e/kg vs {compost_factor} kg CO2e/kg for aerobic composting.",
        "Weekly totals multiply commute by your selected active commute days/week and household habits by 7 days; monthly totals use 30/7 weeks (~4.29 weeks).",
    ]

    factors_used = {
        f"commute_{req.current_commute}_kg_per_km": base_commute_factor,
        f"commute_{req.alternative_commute}_kg_per_km": alt_commute_factor,
        "india_grid_kg_per_kwh": elec_factor,
        "waste_burning_kg_per_kg": burn_factor,
        "waste_compost_kg_per_kg": compost_factor,
    }

    explanation = (
        f"Shifting your daily choices reduces estimated emissions by {weekly_saved:.1f} kg CO2e/week "
        f"({pct_reduction:.1f}% reduction across these activities), or ~{annual_saved:.0f} kg CO2e per year. "
        "Beyond carbon savings, choosing transit/carpool and stopping open leaf/waste burning directly cuts local "
        "particulate (PM2.5) and NO2 emissions along neighborhood roads."
    )

    return ImpactCalculatorResponse(
        daily=PeriodImpact(
            baseline_kg_co2e=daily_base_total,
            alternative_kg_co2e=daily_alt_total,
            saved_kg_co2e=daily_saved,
        ),
        weekly=PeriodImpact(
            baseline_kg_co2e=weekly_base_total,
            alternative_kg_co2e=weekly_alt_total,
            saved_kg_co2e=weekly_saved,
        ),
        monthly=PeriodImpact(
            baseline_kg_co2e=monthly_base_total,
            alternative_kg_co2e=monthly_alt_total,
            saved_kg_co2e=monthly_saved,
        ),
        annual_projected_saved_kg_co2e=annual_saved,
        percent_reduction=pct_reduction,
        breakdown=breakdown,
        assumptions=assumptions,
        emission_factors_used=factors_used,
        environmental_explanation=explanation,
        city_aqi_disclaimer=(
            "Individual lifestyle shifts lower your personal emissions footprint and reduce local exposure, "
            "but an individual household's action alone does not measurably alter city-wide AQI readings—collective community adoption drives regional air improvements."
        ),
    )

