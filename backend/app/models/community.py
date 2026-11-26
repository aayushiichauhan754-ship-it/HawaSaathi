"""Models for Module F: Community Action Center."""

from typing import List, Literal
from pydantic import BaseModel, Field


class CommunityChallenge(BaseModel):
    """Actionable community sustainability goal or checklist item."""

    id: str
    title: str
    category: Literal[
        "commute_carpool",
        "public_transport",
        "energy_saving",
        "waste_management",
        "clean_air_awareness",
    ]
    description: str
    weekly_target: str
    estimated_co2e_saving_hint: str
    difficulty: Literal["Easy", "Moderate", "High Impact"]


class SampleCommunityMetric(BaseModel):
    """Clearly labeled illustrative benchmark (not live aggregated user telemetry)."""

    label: str
    value: str
    is_sample_benchmark: bool = True
    note: str


class CommunityLogRequest(BaseModel):
    """User action check-in persisted locally or in session."""

    challenge_id: str = Field(..., min_length=1, max_length=64)
    completed: bool = True
    city_name: str = Field(default="Delhi", max_length=80)


class CommunityOverviewResponse(BaseModel):
    """Payload for Community Action Center."""

    challenges: List[CommunityChallenge]
    sample_benchmarks: List[SampleCommunityMetric]
    data_transparency_note: str
    real_aggregate_participants: int = 0

