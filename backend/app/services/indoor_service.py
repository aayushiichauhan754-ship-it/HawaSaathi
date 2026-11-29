"""Module C: Indoor Air Quality Intelligence service."""

import logging
from typing import Dict, List, Literal, Tuple

from app.models.indoor import (
    DEFAULT_ROOM_SIZE_SQFT,
    IndoorActionItem,
    IndoorAssessmentRequest,
    IndoorAssessmentResponse,
)

logger = logging.getLogger(__name__)

RISK_SOLID_FUEL = 4
RISK_LPG_NO_EXHAUST = 2
RISK_LPG_WITH_EXHAUST = 1
RISK_HIGH_SMOKE = 4
RISK_INCENSE_SMOKE = 2
RISK_MOSQUITO_COIL = 3
RISK_POOR_VENTILATION = 2
RISK_AC_BASIC_FILTER = 1
RISK_NO_FILTRATION_LOW_OUTDOOR = 1
RISK_NO_FILTRATION_HIGH_OUTDOOR = 2

OUTDOOR_HIGH_SMOG_AQI = 250
OUTDOOR_MODERATE_MAX_AQI = 200
RISK_TIER_HIGH_MIN = 6
RISK_TIER_ELEVATED_MIN = 4
RISK_TIER_MODERATE_MIN = 2

PriorityLevel = Literal["high", "medium", "good_habit"]
ActionCategory = Literal["source_control", "ventilation", "filtration", "dust_hygiene"]
IndoorRiskTier = Literal[
    "Low Concern",
    "Moderate Indoor Burden",
    "Elevated Indoor Burden",
    "High Indoor Burden",
]
DriverSpec = Tuple[int, str, str, str, PriorityLevel, ActionCategory, str, str]

_COOKING_SPECS: Dict[str, DriverSpec] = {
    "solid_fuel_or_biomass": (
        RISK_SOLID_FUEL,
        "Solid-fuel / biomass cooking smoke (high PM2.5 and CO source)",
        "cooking-transition",
        "Minimize biomass smoke exposure while cooking",
        "high",
        "source_control",
        "Cook in a well-vented area, use dry fuel, and transition toward LPG/induction wherever accessible.",
        "Solid-fuel combustion releases dense ultrafine particulates and carbon monoxide directly into living spaces.",
    ),
    "lpg_without_exhaust": (
        RISK_LPG_NO_EXHAUST,
        "Unvented gas cooking emissions (NO2, moisture, and frying aerosols)",
        "cooking-venting",
        "Ventilate kitchen actively during and 15 min after cooking",
        "high",
        "ventilation",
        "Open the nearest kitchen window or door during tadka/frying and cover pots with lids when simmering.",
        "Cooking oils and gas burners generate sharp indoor spikes in PM2.5 and nitrogen dioxide.",
    ),
    "lpg_with_exhaust": (
        RISK_LPG_WITH_EXHAUST,
        "Gas stove & frying aerosols (partially mitigated by exhaust)",
        "exhaust-maintenance",
        "Run chimney/exhaust 5 minutes before and 15 minutes after cooking",
        "medium",
        "ventilation",
        "Clean grease filters on your kitchen chimney or exhaust fan every 2-3 weeks so airflow stays unobstructed.",
        "Clogged mesh filters cut exhaust capture efficiency and allow cooking particulates to drift into bedrooms.",
    ),
}

_SMOKE_SPECS: Dict[str, DriverSpec] = {
    "tobacco_smoke": (
        RISK_HIGH_SMOKE,
        "Indoor combustion smoke (tobacco / mixed smoke sources)",
        "smoke-free-indoors",
        "Maintain a strictly smoke-free indoor environment",
        "high",
        "source_control",
        "Eliminate indoor smoking and avoid burning mosquito coils or waste materials inside enclosed rooms.",
        "Indoor combustion particles linger in fabrics and stagnant winter air long after visible smoke clears.",
    ),
    "multiple_sources": (
        RISK_HIGH_SMOKE,
        "Indoor combustion smoke (tobacco / mixed smoke sources)",
        "smoke-free-indoors",
        "Maintain a strictly smoke-free indoor environment",
        "high",
        "source_control",
        "Eliminate indoor smoking and avoid burning mosquito coils or waste materials inside enclosed rooms.",
        "Indoor combustion particles linger in fabrics and stagnant winter air long after visible smoke clears.",
    ),
    "incense_dhoop_diya": (
        RISK_INCENSE_SMOKE,
        "Agarbatti, dhoop, or diya smoke accumulation",
        "incense-ventilation",
        "Reduce enclosed agarbatti/dhoop smoke buildup",
        "medium",
        "source_control",
        "Use a single stick near an open window during cleaner afternoon hours, or switch to electric diffusers/flowers during smog days.",
        "Burning incense and dhoop in closed winter rooms adds concentrated fine particulates indoors.",
    ),
    "mosquito_coils": (
        RISK_MOSQUITO_COIL,
        "Mosquito coil smoldering emissions",
        "coil-alternative",
        "Replace smoldering mosquito coils with physical barriers",
        "high",
        "source_control",
        "Use window mesh screens, bed nets, or low-smoke electric vaporizers in ventilated rooms instead of burning coils overnight.",
        "A single smoldering mosquito coil overnight produces substantial fine particulate matter in a closed bedroom.",
    ),
}


def _apply_driver_spec(
    spec: DriverSpec,
    identified_sources: List[str],
    checklist: List[IndoorActionItem],
) -> int:
    """Append source description and action item from a driver specification tuple.

    Args:
        spec: Configured ``DriverSpec`` tuple for the active pollution driver.
        identified_sources: Mutable list of detected indoor emission sources.
        checklist: Mutable list of mitigation action items.

    Returns:
        Numeric risk score contribution for the matched driver.
    """
    risk_score, source_desc, item_id, title, priority, category, step, rationale = spec
    identified_sources.append(source_desc)
    checklist.append(
        IndoorActionItem(
            id=item_id,
            title=title,
            priority=priority,
            category=category,
            action_step=step,
            why_it_matters=rationale,
        )
    )
    return risk_score


def _assess_cooking_practice(
    req: IndoorAssessmentRequest,
    identified_sources: List[str],
    checklist: List[IndoorActionItem],
) -> int:
    """Evaluate cooking fuel and exhaust risk contributions.

    Args:
        req: Indoor assessment request profile.
        identified_sources: Mutable list of detected indoor emission sources.
        checklist: Mutable list of mitigation action items.

    Returns:
        Numeric risk score contribution from cooking practices.
    """
    spec = _COOKING_SPECS.get(req.cooking_practice)
    return _apply_driver_spec(spec, identified_sources, checklist) if spec else 0


def _assess_smoke_source(
    req: IndoorAssessmentRequest,
    identified_sources: List[str],
    checklist: List[IndoorActionItem],
) -> int:
    """Evaluate indoor combustion smoke sources such as tobacco, coils, or incense.

    Args:
        req: Indoor assessment request profile.
        identified_sources: Mutable list of detected indoor emission sources.
        checklist: Mutable list of mitigation action items.

    Returns:
        Numeric risk score contribution from indoor smoke sources.
    """
    spec = _SMOKE_SPECS.get(req.indoor_smoke_source)
    return _apply_driver_spec(spec, identified_sources, checklist) if spec else 0


_VENTILATION_HIGH_SMOG_ADVICE = (
    "Outdoor AQI is elevated ({outdoor_aqi}). Keep exterior windows closed during morning/night smog peaks; "
    "ventilate briefly (10-15 min) early afternoon if haze lifts, and rely on source control + filtration."
)
_VENTILATION_MODERATE_ADVICE = (
    "When outdoor AQI is Good to Moderately Polluted (especially midday 12 PM - 4 PM), open opposite windows for 15-20 minutes "
    "to flush accumulated indoor cooking fumes, CO2, and dust."
)


def _assess_ventilation(req: IndoorAssessmentRequest, identified_sources: List[str], checklist: List[IndoorActionItem]) -> Tuple[int, str]:
    """Evaluate ventilation exchange and outdoor AQI interaction.

    Args:
        req: Indoor assessment request profile.
        identified_sources: Mutable list of detected indoor emission sources.
        checklist: Mutable list of mitigation action items.

    Returns:
        Tuple of ``(ventilation_risk_score, ventilation_timing_advice)``.
    """
    score = 0
    if req.ventilation in ("poor_or_blocked", "sealed_ac_only"):
        score += RISK_POOR_VENTILATION
        identified_sources.append("Low fresh-air exchange (risk of CO2 and indoor pollutant buildup)")
    outdoor_aqi = req.outdoor_indian_aqi
    if outdoor_aqi is not None and outdoor_aqi > OUTDOOR_HIGH_SMOG_AQI:
        checklist.append(_build_draft_sealing_item())
        return score, _VENTILATION_HIGH_SMOG_ADVICE.format(outdoor_aqi=outdoor_aqi)
    checklist.append(_build_cross_ventilation_item())
    return score, _VENTILATION_MODERATE_ADVICE


def _build_draft_sealing_item() -> IndoorActionItem:
    """Create the severe-smog window sealing checklist item.

    Returns:
        Configured ``IndoorActionItem`` for gap sealing.
    """
    return IndoorActionItem(
        id="draft-sealing",
        title="Seal window gaps during severe outdoor smog",
        priority="high",
        category="ventilation",
        action_step="Use simple door sweeps or damp cloth seals along gaps facing busy roads during evening/morning smog peaks.",
        why_it_matters="Outdoor PM2.5 infiltrates through window gaps when winter inversions trap polluted air at ground level.",
    )


def _build_cross_ventilation_item() -> IndoorActionItem:
    """Create the timed cross-ventilation checklist item.

    Returns:
        Configured ``IndoorActionItem`` for midday cross-ventilation.
    """
    return IndoorActionItem(
        id="timed-cross-ventilation",
        title="Practice timed midday cross-ventilation",
        priority="medium",
        category="ventilation",
        action_step="Open two windows on opposite sides for 15-20 minutes during the cleaner midday window rather than peak traffic hours.",
        why_it_matters="Cross-ventilation dilutes indoor pollutants quickly without bringing in heavy rush-hour exhaust.",
    )


def _assess_filtration(req: IndoorAssessmentRequest, checklist: List[IndoorActionItem]) -> int:
    """Evaluate indoor air filtration setup and append maintenance guidance.

    Args:
        req: Indoor assessment request profile.
        checklist: Mutable list of mitigation action items.

    Returns:
        Numeric risk score contribution for missing or limited filtration.
    """
    if req.filtration == "hepa_air_purifier":
        checklist.append(_build_hepa_care_item(req))
        return 0
    if req.filtration == "ac_basic_filter":
        checklist.append(_build_ac_filter_item())
        return RISK_AC_BASIC_FILTER
    if req.filtration == "none":
        is_moderate_or_better = (req.outdoor_indian_aqi or 0) <= OUTDOOR_MODERATE_MAX_AQI
        checklist.append(_build_no_filtration_item(is_moderate_or_better))
        return RISK_NO_FILTRATION_LOW_OUTDOOR if is_moderate_or_better else RISK_NO_FILTRATION_HIGH_OUTDOOR
    return 0


def _build_hepa_care_item(req: IndoorAssessmentRequest) -> IndoorActionItem:
    """Build maintenance advice for households with a HEPA purifier.

    Args:
        req: Indoor assessment request containing room dimensions and type.

    Returns:
        Configured ``IndoorActionItem`` for HEPA maintenance.
    """
    room_sqft = req.room_size_sqft or DEFAULT_ROOM_SIZE_SQFT
    room_label = req.room_type.replace("_", " ")
    return IndoorActionItem(
        id="hepa-care",
        title="Keep HEPA purifier appropriately sized and maintained",
        priority="good_habit",
        category="filtration",
        action_step=(
            f"Close doors in your ~{room_sqft} sq ft {room_label} while running the purifier, "
            "vacuum the pre-filter every 2 weeks, and check HEPA replacement indicators."
        ),
        why_it_matters="Purifiers work best when treated air is not diluted by open exterior drafts or clogged pre-filters.",
    )


def _build_ac_filter_item() -> IndoorActionItem:
    """Build filter maintenance advice for basic AC dust-mesh setups.

    Returns:
        Configured ``IndoorActionItem`` explaining AC mesh filter limitations.
    """
    return IndoorActionItem(
        id="ac-filter-note",
        title="Understand AC mesh filter limits and clean regularly",
        priority="medium",
        category="filtration",
        action_step="Wash AC dust meshes monthly and switch AC to 'recirculate' mode rather than fresh-air intake during smog.",
        why_it_matters="Standard AC mesh captures coarse lint but cannot filter fine PM2.5 particles without HEPA filtration.",
    )


def _build_no_filtration_item(is_moderate_or_better: bool) -> IndoorActionItem:
    """Build targeted filtration guidance when no dedicated purifier is active.

    Args:
        is_moderate_or_better: Whether outdoor AQI is within moderate bounds.

    Returns:
        Configured ``IndoorActionItem`` prioritizing bedroom filtration or source control.
    """
    return IndoorActionItem(
        id="filtration-options",
        title="Consider targeted filtration for sleeping areas",
        priority="medium" if is_moderate_or_better else "high",
        category="filtration",
        action_step="If budget permits, prioritize a true-HEPA purifier for bedroom CADR, or reduce indoor dust/smoke sources first.",
        why_it_matters="Source reduction is the first defense; HEPA filtration reduces suspended PM2.5 when outdoor air is smoky.",
    )


def _determine_risk_tier(risk_score: int) -> IndoorRiskTier:
    """Map cumulative indoor risk points to a qualitative risk tier.

    Args:
        risk_score: Sum of risk points across indoor drivers.

    Returns:
        Qualitative ``IndoorRiskTier`` label.
    """
    if risk_score >= RISK_TIER_HIGH_MIN:
        return "High Indoor Burden"
    if risk_score >= RISK_TIER_ELEVATED_MIN:
        return "Elevated Indoor Burden"
    if risk_score >= RISK_TIER_MODERATE_MIN:
        return "Moderate Indoor Burden"
    return "Low Concern"


_INDOOR_MEASUREMENT_DISCLAIMER = (
    "HawaSaathi cannot measure actual indoor AQI without a physical indoor air quality sensor in your home. "
    "This assessment identifies likely indoor pollution drivers and practical mitigation steps based on your selections."
)


def _build_damp_dusting_item() -> IndoorActionItem:
    """Create the dust-hygiene damp-mopping checklist recommendation.

    Returns:
        Configured ``IndoorActionItem`` promoting damp cleaning over dry sweeping.
    """
    return IndoorActionItem(
        id="damp-dusting",
        title="Switch from dry sweeping to damp mopping",
        priority="medium",
        category="dust_hygiene",
        action_step="Wipe shelves and mop floors with a damp microfiber cloth instead of dry brooming or feather dusting.",
        why_it_matters="Dry sweeping resuspends settled road dust and fine particulates back into breathing height.",
    )


def evaluate_indoor_air(req: IndoorAssessmentRequest) -> IndoorAssessmentResponse:
    """Generate actionable, non-medical indoor air guidance without sensor fabrication.

    Args:
        req: User-selected indoor environment profile.

    Returns:
        Structured ``IndoorAssessmentResponse`` with risk tier, sources, and checklist.
    """
    identified_sources: List[str] = []
    checklist: List[IndoorActionItem] = []
    vent_score, ventilation_advice = _assess_ventilation(req, identified_sources, checklist)
    risk_score = _assess_cooking_practice(req, identified_sources, checklist) + _assess_smoke_source(req, identified_sources, checklist) + vent_score + _assess_filtration(req, checklist)
    checklist.append(_build_damp_dusting_item())
    if not identified_sources:
        identified_sources.append("Routine indoor dust and occasional outdoor air infiltration")
    risk_tier = _determine_risk_tier(risk_score)
    logger.debug("Evaluated indoor air profile for %s -> %s", req.room_type, risk_tier)
    summary = f"Based on your {req.room_type.replace('_', ' ')} profile, indoor air quality depends heavily on controlling {len(identified_sources)} identified source(s) and timing ventilation with outdoor conditions."
    return IndoorAssessmentResponse(risk_tier=risk_tier, summary=summary, ventilation_timing_advice=ventilation_advice, identified_sources=identified_sources, checklist=checklist, measurement_disclaimer=_INDOOR_MEASUREMENT_DISCLAIMER)
