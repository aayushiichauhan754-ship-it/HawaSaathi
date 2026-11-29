"""Module D: Sustainable Lifestyle and Emission Impact Calculator."""

import logging
from typing import Dict, List

from app.core.config import EMISSION_FACTORS
from app.models.calculator import (
    BreakdownRow,
    ImpactCalculatorRequest,
    ImpactCalculatorResponse,
    PeriodImpact,
)

logger = logging.getLogger(__name__)

DAYS_PER_WEEK = 7.0
DAYS_PER_MONTH = 30.0
WEEKS_PER_YEAR = 52.0
PERCENT_MULTIPLIER = 100.0
KG_PRECISION = 2
ANNUAL_KG_PRECISION = 1
PERCENT_PRECISION = 1


def _compute_commute_metrics(req: ImpactCalculatorRequest) -> Dict[str, float]:
    """Compute daily and weekly commute emissions for baseline and alternative modes.

    Args:
        req: Validated impact calculator inputs.

    Returns:
        Dictionary of commute emission factors and daily/weekly CO2e figures.
    """
    commute_factors: Dict[str, float] = EMISSION_FACTORS["commute_kg_co2e_per_km"]
    base_factor = float(commute_factors[req.current_commute])
    alt_factor = float(commute_factors[req.alternative_commute])
    daily_base = req.round_trip_commute_km * base_factor
    daily_alt = req.round_trip_commute_km * alt_factor
    return {
        "base_commute_factor": base_factor,
        "alt_commute_factor": alt_factor,
        "daily_base_commute": daily_base,
        "daily_alt_commute": daily_alt,
        "weekly_base_commute": daily_base * req.active_days_per_week,
        "weekly_alt_commute": daily_alt * req.active_days_per_week,
    }


def _compute_activity_metrics(req: ImpactCalculatorRequest) -> Dict[str, float]:
    """Compute intermediate daily and weekly CO2e figures per activity domain.

    Args:
        req: Validated impact calculator inputs.

    Returns:
        Dictionary containing factor values and daily/weekly CO2e metrics.
    """
    metrics = _compute_commute_metrics(req)
    elec_factor = float(EMISSION_FACTORS["electricity_kg_co2e_per_kwh"])
    burn_factor = float(EMISSION_FACTORS["waste_burning_kg_co2e_per_kg"])
    compost_factor = float(EMISSION_FACTORS["waste_compost_kg_co2e_per_kg"])
    daily_elec = req.daily_electricity_kwh_saved * elec_factor
    weekly_burn = req.weekly_organic_waste_kg_diverted_from_burning * burn_factor
    weekly_compost = req.weekly_organic_waste_kg_diverted_from_burning * compost_factor
    metrics.update(
        {
            "elec_factor": elec_factor,
            "burn_factor": burn_factor,
            "compost_factor": compost_factor,
            "daily_elec_base": daily_elec,
            "weekly_elec_base": daily_elec * DAYS_PER_WEEK,
            "weekly_waste_base": weekly_burn,
            "weekly_waste_alt": weekly_compost,
            "daily_waste_base": weekly_burn / DAYS_PER_WEEK,
            "daily_waste_alt": weekly_compost / DAYS_PER_WEEK,
        }
    )
    return metrics


def _build_commute_row(req: ImpactCalculatorRequest, metrics: Dict[str, float]) -> BreakdownRow:
    """Build the daily commute comparison breakdown row.

    Args:
        req: Validated impact calculator inputs.
        metrics: Precomputed commute metrics.

    Returns:
        ``BreakdownRow`` summarizing baseline and alternative commute CO2e.
    """
    base_label = req.current_commute.replace("_", " ")
    alt_label = req.alternative_commute.replace("_", " ")
    saved = metrics["daily_base_commute"] - metrics["daily_alt_commute"]
    return BreakdownRow(
        category=f"Daily Commute ({req.round_trip_commute_km:.0f} km round trip, {req.active_days_per_week}d/wk)",
        daily_baseline_kg=round(metrics["daily_base_commute"], KG_PRECISION),
        daily_alternative_kg=round(metrics["daily_alt_commute"], KG_PRECISION),
        daily_saved_kg=round(saved, KG_PRECISION),
        notes=f"{base_label} ({metrics['base_commute_factor']:.3f} kg/km) -> {alt_label} ({metrics['alt_commute_factor']:.3f} kg/km)",
    )


def _build_electricity_row(req: ImpactCalculatorRequest, metrics: Dict[str, float]) -> BreakdownRow:
    """Build the household electricity savings breakdown row.

    Args:
        req: Validated impact calculator inputs.
        metrics: Precomputed electricity metrics.

    Returns:
        ``BreakdownRow`` summarizing avoided grid electricity CO2e.
    """
    daily_saved = round(metrics["daily_elec_base"], KG_PRECISION)
    return BreakdownRow(
        category="Household Electricity Conservation",
        daily_baseline_kg=daily_saved,
        daily_alternative_kg=0.0,
        daily_saved_kg=daily_saved,
        notes=f"{req.daily_electricity_kwh_saved:.1f} kWh/day saved x {metrics['elec_factor']} kg CO2e/kWh (India grid)",
    )


def _build_waste_row(req: ImpactCalculatorRequest, metrics: Dict[str, float]) -> BreakdownRow:
    """Build the organic waste diversion breakdown row.

    Args:
        req: Validated impact calculator inputs.
        metrics: Precomputed waste diversion metrics.

    Returns:
        ``BreakdownRow`` comparing aerobic composting against open burning.
    """
    saved = metrics["daily_waste_base"] - metrics["daily_waste_alt"]
    kg_week = req.weekly_organic_waste_kg_diverted_from_burning
    return BreakdownRow(
        category="Waste Composting vs Open Burning",
        daily_baseline_kg=round(metrics["daily_waste_base"], KG_PRECISION),
        daily_alternative_kg=round(metrics["daily_waste_alt"], KG_PRECISION),
        daily_saved_kg=round(saved, KG_PRECISION),
        notes=f"{kg_week:.1f} kg/week diverted from open burning; prevents local toxic PM2.5 smoke",
    )


def _build_breakdown_rows(req: ImpactCalculatorRequest, metrics: Dict[str, float]) -> List[BreakdownRow]:
    """Construct per-category daily emission breakdown rows.

    Args:
        req: Validated impact calculator inputs.
        metrics: Precomputed emission metrics from ``_compute_activity_metrics``.

    Returns:
        List of ``BreakdownRow`` instances covering commute, electricity, and waste.
    """
    return [
        _build_commute_row(req, metrics),
        _build_electricity_row(req, metrics),
        _build_waste_row(req, metrics),
    ]


def _build_assumptions(metrics: Dict[str, float]) -> List[str]:
    """Generate transparent modeling assumptions for the emission calculation.

    Args:
        metrics: Precomputed emission metrics containing active factors.

    Returns:
        List of human-readable assumption statements.
    """
    commute_factors: Dict[str, float] = EMISSION_FACTORS["commute_kg_co2e_per_km"]
    return [
        (
            "Commute factors represent per-passenger-km tailpipe/grid averages "
            f"(solo petrol = {commute_factors['petrol_car_solo']} kg CO2e/km; "
            f"metro = {commute_factors['metro_rail']} kg CO2e/km)."
        ),
        f"Electricity savings use India's weighted average grid factor of {metrics['elec_factor']} kg CO2e/kWh.",
        f"Open burning assumes {metrics['burn_factor']} kg CO2e/kg vs {metrics['compost_factor']} kg CO2e/kg for composting.",
        "Weekly totals scale commute by active days/week and household habits by 7 days; monthly uses 30/7 weeks.",
    ]


def _make_period_impact(baseline_kg: float, alternative_kg: float) -> PeriodImpact:
    """Create a rounded ``PeriodImpact`` record from raw baseline and alternative totals.

    Args:
        baseline_kg: Unrounded baseline period CO2e emissions in kg.
        alternative_kg: Unrounded alternative period CO2e emissions in kg.

    Returns:
        Rounded ``PeriodImpact`` summary model.
    """
    rounded_base = round(baseline_kg, KG_PRECISION)
    rounded_alt = round(alternative_kg, KG_PRECISION)
    return PeriodImpact(
        baseline_kg_co2e=rounded_base,
        alternative_kg_co2e=rounded_alt,
        saved_kg_co2e=round(rounded_base - rounded_alt, KG_PRECISION),
    )


def _build_period_impacts(metrics: Dict[str, float]) -> Dict[str, PeriodImpact]:
    """Aggregate daily, weekly, and monthly ``PeriodImpact`` objects.

    Args:
        metrics: Precomputed daily and weekly component emissions.

    Returns:
        Dictionary keyed by ``daily``, ``weekly``, and ``monthly``.
    """
    daily_base = metrics["daily_base_commute"] + metrics["daily_elec_base"] + metrics["daily_waste_base"]
    daily_alt = metrics["daily_alt_commute"] + metrics["daily_waste_alt"]
    weekly_base = metrics["weekly_base_commute"] + metrics["weekly_elec_base"] + metrics["weekly_waste_base"]
    weekly_alt = metrics["weekly_alt_commute"] + metrics["weekly_waste_alt"]
    month_multiplier = DAYS_PER_MONTH / DAYS_PER_WEEK
    weekly_impact = _make_period_impact(weekly_base, weekly_alt)
    return {
        "daily": _make_period_impact(daily_base, daily_alt),
        "weekly": weekly_impact,
        "monthly": _make_period_impact(
            weekly_impact.baseline_kg_co2e * month_multiplier,
            weekly_impact.alternative_kg_co2e * month_multiplier,
        ),
    }


def _build_factors_used(req: ImpactCalculatorRequest, metrics: Dict[str, float]) -> Dict[str, float]:
    """Assemble the audit dictionary of emission factors applied in calculations.

    Args:
        req: Validated impact calculator inputs.
        metrics: Precomputed emission metrics containing active factors.

    Returns:
        Mapping of descriptive factor names to numeric CO2e multipliers.
    """
    return {
        f"commute_{req.current_commute}_kg_per_km": metrics["base_commute_factor"],
        f"commute_{req.alternative_commute}_kg_per_km": metrics["alt_commute_factor"],
        "india_grid_kg_per_kwh": metrics["elec_factor"],
        "waste_burning_kg_per_kg": metrics["burn_factor"],
        "waste_compost_kg_per_kg": metrics["compost_factor"],
    }


CITY_AQI_DISCLAIMER = (
    "Individual lifestyle shifts lower personal emissions and exposure; a single household shift "
    "does not measurably alter city-wide AQI—collective adoption drives regional improvements."
)


def _format_impact_explanation(weekly_saved: float, pct_reduction: float, annual_saved: float) -> str:
    """Format human-readable explanation summarizing personal emission savings.

    Args:
        weekly_saved: Weekly CO2e saved in kilograms.
        pct_reduction: Percentage emission reduction compared to baseline.
        annual_saved: Projected annual CO2e savings in kilograms.

    Returns:
        Summary narrative string.
    """
    return (
        f"Shifting your daily choices reduces estimated emissions by {weekly_saved:.1f} kg CO2e/week "
        f"({pct_reduction:.1f}% reduction), or ~{annual_saved:.0f} kg CO2e per year, "
        "while cutting local particulate (PM2.5) and NO2 emissions along neighborhood roads."
    )


def calculate_emission_impact(req: ImpactCalculatorRequest) -> ImpactCalculatorResponse:
    """Calculate transparent daily, weekly, monthly, and annual CO2e comparisons.

    Args:
        req: User-configured baseline and alternative lifestyle inputs.

    Returns:
        Structured ``ImpactCalculatorResponse`` with itemized breakdown and disclaimers.
    """
    metrics = _compute_activity_metrics(req)
    periods = _build_period_impacts(metrics)
    weekly = periods["weekly"]
    annual_saved = round(weekly.saved_kg_co2e * WEEKS_PER_YEAR, ANNUAL_KG_PRECISION)
    pct_reduction = (
        round((weekly.saved_kg_co2e / weekly.baseline_kg_co2e) * PERCENT_MULTIPLIER, PERCENT_PRECISION)
        if weekly.baseline_kg_co2e > 0
        else 0.0
    )
    logger.debug("Calculated weekly emission reduction of %.2f kg CO2e", weekly.saved_kg_co2e)
    return ImpactCalculatorResponse(
        daily=periods["daily"],
        weekly=weekly,
        monthly=periods["monthly"],
        annual_projected_saved_kg_co2e=annual_saved,
        percent_reduction=pct_reduction,
        breakdown=_build_breakdown_rows(req, metrics),
        assumptions=_build_assumptions(metrics),
        emission_factors_used=_build_factors_used(req, metrics),
        environmental_explanation=_format_impact_explanation(weekly.saved_kg_co2e, pct_reduction, annual_saved),
        city_aqi_disclaimer=CITY_AQI_DISCLAIMER,
    )
