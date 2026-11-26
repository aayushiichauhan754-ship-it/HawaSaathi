"""Module C: Indoor Air Quality Intelligence service."""

from typing import List
from app.models.indoor import (
    IndoorActionItem,
    IndoorAssessmentRequest,
    IndoorAssessmentResponse,
)


def evaluate_indoor_air(req: IndoorAssessmentRequest) -> IndoorAssessmentResponse:
    """Generate actionable, non-medical indoor air guidance without claiming indoor sensor readings."""
    identified_sources: List[str] = []
    checklist: List[IndoorActionItem] = []
    risk_score = 0

    # Cooking source analysis
    if req.cooking_practice == "solid_fuel_or_biomass":
        risk_score += 4
        identified_sources.append("Solid-fuel / biomass cooking smoke (high PM2.5 and CO source)")
        checklist.append(
            IndoorActionItem(
                id="cooking-transition",
                title="Minimize biomass smoke exposure while cooking",
                priority="high",
                category="source_control",
                action_step="Cook in a well-vented area, use dry fuel, and transition toward LPG/induction wherever accessible.",
                why_it_matters="Solid-fuel combustion releases dense ultrafine particulates and carbon monoxide directly into living spaces.",
            )
        )
    elif req.cooking_practice == "lpg_without_exhaust":
        risk_score += 2
        identified_sources.append("Unvented gas cooking emissions (NO2, moisture, and frying aerosols)")
        checklist.append(
            IndoorActionItem(
                id="cooking-venting",
                title="Ventilate kitchen actively during and 15 min after cooking",
                priority="high",
                category="ventilation",
                action_step="Open the nearest kitchen window or door during tadka/frying and cover pots with lids when simmering.",
                why_it_matters="Cooking oils and gas burners generate sharp indoor spikes in PM2.5 and nitrogen dioxide.",
            )
        )
    elif req.cooking_practice == "lpg_with_exhaust":
        risk_score += 1
        identified_sources.append("Gas stove & frying aerosols (partially mitigated by exhaust)")
        checklist.append(
            IndoorActionItem(
                id="exhaust-maintenance",
                title="Run chimney/exhaust 5 minutes before and 15 minutes after cooking",
                priority="medium",
                category="ventilation",
                action_step="Clean grease filters on your kitchen chimney or exhaust fan every 2-3 weeks so airflow stays unobstructed.",
                why_it_matters="Clogged mesh filters cut exhaust capture efficiency and allow cooking particulates to drift into bedrooms.",
            )
        )

    # Indoor smoke sources
    if req.indoor_smoke_source in ("tobacco_smoke", "multiple_sources"):
        risk_score += 4
        identified_sources.append("Indoor combustion smoke (tobacco / mixed smoke sources)")
        checklist.append(
            IndoorActionItem(
                id="smoke-free-indoors",
                title="Maintain a strictly smoke-free indoor environment",
                priority="high",
                category="source_control",
                action_step="Eliminate indoor smoking and avoid burning mosquito coils or waste materials inside enclosed rooms.",
                why_it_matters="Indoor combustion particles linger in fabrics and stagnant winter air long after visible smoke clears.",
            )
        )
    elif req.indoor_smoke_source == "incense_dhoop_diya":
        risk_score += 2
        identified_sources.append("Agarbatti, dhoop, or diya smoke accumulation")
        checklist.append(
            IndoorActionItem(
                id="incense-ventilation",
                title="Reduce enclosed agarbatti/dhoop smoke buildup",
                priority="medium",
                category="source_control",
                action_step="Use a single stick near an open window during cleaner afternoon hours, or switch to electric diffusers/flowers during smog days.",
                why_it_matters="Burning incense and dhoop in closed winter rooms adds concentrated fine particulates indoors.",
            )
        )
    elif req.indoor_smoke_source == "mosquito_coils":
        risk_score += 3
        identified_sources.append("Mosquito coil smoldering emissions")
        checklist.append(
            IndoorActionItem(
                id="coil-alternative",
                title="Replace smoldering mosquito coils with physical barriers",
                priority="high",
                category="source_control",
                action_step="Use window mesh screens, bed nets, or low-smoke electric vaporizers in ventilated rooms instead of burning coils overnight.",
                why_it_matters="A single smoldering mosquito coil overnight produces substantial fine particulate matter in a closed bedroom.",
            )
        )

    # Ventilation & outdoor AQI interaction
    outdoor_aqi = req.outdoor_indian_aqi
    if req.ventilation in ("poor_or_blocked", "sealed_ac_only"):
        risk_score += 2
        identified_sources.append("Low fresh-air exchange (risk of CO2 and indoor pollutant buildup)")

    if outdoor_aqi is not None and outdoor_aqi > 250:
        ventilation_advice = (
            f"Outdoor AQI is currently elevated ({outdoor_aqi}). Keep exterior windows largely closed during morning/night smog peaks; "
            "ventilate briefly (10-15 min) only in early afternoon if haze visibly lifts, and rely on source control + filtration."
        )
        checklist.append(
            IndoorActionItem(
                id="draft-sealing",
                title="Seal window gaps during severe outdoor smog",
                priority="high",
                category="ventilation",
                action_step="Use simple door sweeps or damp cloth seals along gaps facing busy roads during evening/morning smog peaks.",
                why_it_matters="Outdoor PM2.5 infiltrates through window gaps when winter inversions trap polluted air at ground level.",
            )
        )
    else:
        ventilation_advice = (
            "When outdoor AQI is Good to Moderately Polluted (especially midday 12 PM - 4 PM), open opposite windows for 15-20 minutes "
            "to flush accumulated indoor cooking fumes, CO2, and dust."
        )
        checklist.append(
            IndoorActionItem(
                id="timed-cross-ventilation",
                title="Practice timed midday cross-ventilation",
                priority="medium",
                category="ventilation",
                action_step="Open two windows on opposite sides for 15-20 minutes during the cleaner midday window rather than peak traffic hours.",
                why_it_matters="Cross-ventilation dilutes indoor pollutants quickly without bringing in heavy rush-hour exhaust.",
            )
        )

    # Filtration guidance
    if req.filtration == "hepa_air_purifier":
        checklist.append(
            IndoorActionItem(
                id="hepa-care",
                title="Keep HEPA purifier appropriately sized and maintained",
                priority="good_habit",
                category="filtration",
                action_step=(
                    f"Close doors in your ~{req.room_size_sqft or 180} sq ft {req.room_type.replace('_', ' ')} while running the purifier, "
                    "vacuum the pre-filter every 2 weeks, and check HEPA replacement indicators."
                ),
                why_it_matters="Air purifiers work effectively only when treated air is not continuously diluted by open exterior drafts or clogged pre-filters.",
            )
        )
    elif req.filtration == "ac_basic_filter":
        risk_score += 1
        checklist.append(
            IndoorActionItem(
                id="ac-filter-note",
                title="Understand AC mesh filter limits and clean regularly",
                priority="medium",
                category="filtration",
                action_step="Wash standard AC dust meshes monthly and switch AC to 'recirculate' mode rather than fresh-air intake during smog episodes.",
                why_it_matters="Standard AC mesh captures coarse lint but cannot filter fine PM2.5 particles without dedicated HEPA filtration.",
            )
        )
    elif req.filtration == "none":
        risk_score += 1 if (outdoor_aqi or 0) <= 200 else 2
        checklist.append(
            IndoorActionItem(
                id="filtration-options",
                title="Consider targeted filtration for sleeping areas",
                priority="medium" if (outdoor_aqi or 0) <= 200 else "high",
                category="filtration",
                action_step="If budget permits, prioritize a true-HEPA purifier sized for your bedroom CADR, or reduce indoor dust/smoke sources first.",
                why_it_matters="Source reduction is always the first line of defense; HEPA filtration helps reduce suspended PM2.5 when outdoor air is smoky.",
            )
        )

    # Universal dust hygiene item
    checklist.append(
        IndoorActionItem(
            id="damp-dusting",
            title="Switch from dry sweeping to damp mopping",
            priority="medium",
            category="dust_hygiene",
            action_step="Wipe shelves and mop floors with a damp microfiber cloth instead of dry brooming or feather dusting.",
            why_it_matters="Dry sweeping resuspends settled road dust and fine particulates back into breathing height.",
        )
    )

    if not identified_sources:
        identified_sources.append("Routine indoor dust and occasional outdoor air infiltration")

    if risk_score >= 6:
        risk_tier = "High Indoor Burden"
    elif risk_score >= 4:
        risk_tier = "Elevated Indoor Burden"
    elif risk_score >= 2:
        risk_tier = "Moderate Indoor Burden"
    else:
        risk_tier = "Low Concern"

    summary = (
        f"Based on your {req.room_type.replace('_', ' ')} profile, indoor air quality depends heavily on "
        f"controlling {len(identified_sources)} identified source(s) and timing ventilation with outdoor conditions."
    )

    return IndoorAssessmentResponse(
        risk_tier=risk_tier,
        summary=summary,
        ventilation_timing_advice=ventilation_advice,
        identified_sources=identified_sources,
        checklist=checklist,
        measurement_disclaimer=(
            "HawaSaathi cannot measure actual indoor AQI without a physical indoor air quality sensor in your home. "
            "This assessment identifies likely indoor pollution drivers and practical mitigation steps based on your selections."
        ),
    )

