"""Module F: Community Action Center data and transparency service."""

import logging
from typing import List

from app.models.community import (
    CommunityChallenge,
    CommunityOverviewResponse,
    SampleCommunityMetric,
)

logger = logging.getLogger(__name__)

DEFAULT_REAL_AGGREGATE_PARTICIPANTS = 0

COMMUNITY_CHALLENGES: List[CommunityChallenge] = [
    CommunityChallenge(
        id="carpool-2-days",
        title="Carpool or Metro 2+ Days This Week",
        category="commute_carpool",
        description=(
            "Coordinate a shared office/school ride or switch two solo vehicle trips "
            "to metro/bus."
        ),
        weekly_target="2 round trips / week",
        estimated_co2e_saving_hint="~4 to 9 kg CO2e/week (for 20 km round trip)",
        difficulty="Moderate",
    ),
    CommunityChallenge(
        id="no-leaf-burning",
        title="Zero Leaf & Garden Waste Burning Pledge",
        category="waste_management",
        description=(
            "Compost dry winter leaves or hand segregated garden waste to municipal "
            "collectors instead of burning."
        ),
        weekly_target="100% waste diverted",
        estimated_co2e_saving_hint="Prevents dense local PM2.5 smoke + ~5.8 kg CO2e per 4 kg diverted",
        difficulty="Easy",
    ),
    CommunityChallenge(
        id="geyser-ac-optimization",
        title="Household Heating & Appliance Efficiency",
        category="energy_saving",
        description=(
            "Turn off water heaters once heated, unplug standby chargers, and switch "
            "heavy usage off peak hours."
        ),
        weekly_target="Save ~2 kWh/day",
        estimated_co2e_saving_hint="~10 kg CO2e/week on India electricity grid",
        difficulty="Easy",
    ),
    CommunityChallenge(
        id="public-transit-errands",
        title="Walk, Cycle, or E-Rickshaw for Short Errands (<2 km)",
        category="public_transport",
        description=(
            "Replace short cold-start car or scooter trips to local markets during "
            "cleaner midday windows."
        ),
        weekly_target="3 short trips / week",
        estimated_co2e_saving_hint="Cuts high cold-start tailpipe emissions",
        difficulty="Easy",
    ),
    CommunityChallenge(
        id="rwa-clean-air-note",
        title="Share Smog & No-Idling Awareness in Your RWA / School Group",
        category="clean_air_awareness",
        description=(
            "Encourage security guards and drivers not to idle engines or burn "
            "bonfires with plastic/trash."
        ),
        weekly_target="1 community check-in",
        estimated_co2e_saving_hint="Reduces immediate hyper-local smoke & exhaust",
        difficulty="High Impact",
    ),
]

SAMPLE_BENCHMARKS: List[SampleCommunityMetric] = [
    SampleCommunityMetric(
        label="Sample Benchmark: 500 Households Shifting 2 Solo Trips/Wk to Metro",
        value="~2.9 tonnes CO2e/week avoided",
        is_sample_benchmark=True,
        note="Illustrative scenario calculation (not live user telemetry).",
    ),
    SampleCommunityMetric(
        label="Sample Benchmark: 100 RWAs Stopping Winter Leaf Burning",
        value="~400+ kg biomass smoke prevented/week",
        is_sample_benchmark=True,
        note="Illustrative neighborhood impact estimate for demonstration.",
    ),
]


def get_community_overview() -> CommunityOverviewResponse:
    """Return community challenges and clearly labeled sample benchmarks.

    Returns:
        ``CommunityOverviewResponse`` containing static challenges, illustrative
        benchmarks, and explicit disclosure that no central counter is fabricated.
    """
    logger.debug("Serving %d community challenges", len(COMMUNITY_CHALLENGES))
    return CommunityOverviewResponse(
        challenges=COMMUNITY_CHALLENGES,
        sample_benchmarks=SAMPLE_BENCHMARKS,
        data_transparency_note=(
            "Personal goal check-ins are saved locally on your device. Because no central multi-user database is connected "
            "in this standalone deployment, aggregate city-wide participation counters are not fabricated—illustrative "
            "community benchmarks are explicitly labeled as Sample Benchmarks."
        ),
        real_aggregate_participants=DEFAULT_REAL_AGGREGATE_PARTICIPANTS,
    )
