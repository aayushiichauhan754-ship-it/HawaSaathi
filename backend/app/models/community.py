"""Models for Module F: Community Action Center."""

from typing import List, Literal
from pydantic import BaseModel, Field, field_validator

from app.core.security import (
    CITY_NAME_MAX_LENGTH,
    SAFE_IDENTIFIER_MAX_LENGTH,
    validate_city_name,
    validate_safe_identifier,
)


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

    challenge_id: str = Field(..., min_length=1, max_length=SAFE_IDENTIFIER_MAX_LENGTH)
    completed: bool = True
    city_name: str = Field(default="Delhi", min_length=1, max_length=CITY_NAME_MAX_LENGTH)

    @field_validator("challenge_id", mode="before")
    @classmethod
    def _validate_challenge_id(cls, value: str) -> str:
        """Validate community challenge identifier format.

        Args:
            value: Raw challenge identifier from client request.

        Returns:
            Validated challenge slug string.

        Raises:
            ValueError: If ``value`` is not a string or fails safe identifier validation.
        """
        if not isinstance(value, str):
            raise ValueError("Challenge ID must be a string.")
        return validate_safe_identifier(value, max_length=SAFE_IDENTIFIER_MAX_LENGTH)

    @field_validator("city_name", mode="before")
    @classmethod
    def _validate_city(cls, value: str) -> str:
        """Validate community log city name.

        Args:
            value: Raw city name from client request.

        Returns:
            Validated city name string.

        Raises:
            ValueError: If ``value`` is not a string or fails city validation.
        """
        if not isinstance(value, str):
            raise ValueError("City name must be a string.")
        return validate_city_name(value, max_length=CITY_NAME_MAX_LENGTH)


class CommunityOverviewResponse(BaseModel):
    """Payload for Community Action Center."""

    challenges: List[CommunityChallenge]
    sample_benchmarks: List[SampleCommunityMetric]
    data_transparency_note: str
    real_aggregate_participants: int = 0
