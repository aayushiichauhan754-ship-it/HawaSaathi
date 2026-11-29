"""Tests for Module B: AI Routine Planner and deterministic fallback."""

from typing import List, Optional, Type, TypeVar

from pydantic import BaseModel
import pytest

from app.core.config import Settings
from app.models.air_quality import LocationResult
from app.models.routine import (
    RoutinePreferences,
    RoutineRecommendationItem,
    StructuredRoutineAIOutput,
)
from app.services.air_quality_service import AirQualityService
from app.services.gemini_service import GeminiService
from app.services.routine_service import RoutinePlannerService

SchemaT = TypeVar("SchemaT", bound=BaseModel)

DELHI_LATITUDE = 28.61
DELHI_LONGITUDE = 77.21
EXPECTED_RECOMMENDATION_COUNT = 3
COMMUTE_DURATION_MINUTES = 60


def _make_stub_item(
    time_block: str,
    recommended_window: str,
    what_to_do: str,
    why_it_matters: str,
    expected_benefit: str,
    impact: str,
    confidence: str,
) -> RoutineRecommendationItem:
    """Construct a stubbed ``RoutineRecommendationItem`` for unit tests.

    Args:
        time_block: Routine block label.
        recommended_window: Recommended time interval.
        what_to_do: Action guidance text.
        why_it_matters: Rationale text.
        expected_benefit: Expected exposure benefit text.
        impact: Environmental impact note.
        confidence: Confidence and limitation disclaimer.

    Returns:
        Populated ``RoutineRecommendationItem`` instance.
    """
    return RoutineRecommendationItem(
        time_block=time_block,  # type: ignore[arg-type]
        recommended_window=recommended_window,
        what_to_do=what_to_do,
        why_it_matters=why_it_matters,
        expected_benefit=expected_benefit,
        estimated_environmental_impact=impact,
        confidence_and_limitations=confidence,
    )


def _build_stub_routine_recommendations() -> List[RoutineRecommendationItem]:
    """Create three sample routine blocks for stubbed Gemini responses.

    Returns:
        List of Morning, Afternoon, and Evening ``RoutineRecommendationItem`` models.
    """
    return [
        _make_stub_item("Morning", "7:00 AM - 9:00 AM", "Do indoor stretching.", "Morning smog traps PM2.5.", "Lower peak exposure.", "Zero extra cold-start car travel.", "Moderate confidence."),
        _make_stub_item("Afternoon", "1:00 PM - 3:00 PM", "Use metro rail and brief cross-ventilation.", "Afternoon mixing improves dispersion.", "Fresher indoor air.", "~2.5 kg CO2e saved vs car.", "High confidence on transit savings."),
        _make_stub_item("Evening", "7:00 PM - 9:00 PM", "Keep windows shut and damp-mop.", "Evening cooling traps street exhaust.", "Cleaner sleeping space.", "Saves standby electricity.", "Does not measure indoor AQI."),
    ]


class _StubGeminiSuccess(GeminiService):
    """Stub Gemini client returning a valid three-block routine plan."""

    @property
    def is_available(self) -> bool:
        """Report stub Gemini availability as enabled.

        Returns:
            Always ``True`` for this test stub.
        """
        return True

    async def generate_structured(
        self,
        system_instruction: str,
        prompt: str,
        response_schema: Type[SchemaT],
    ) -> Optional[SchemaT]:
        """Return a deterministic ``StructuredRoutineAIOutput`` instance.

        Args:
            system_instruction: System prompt (unused in stub).
            prompt: User prompt (unused in stub).
            response_schema: Expected Pydantic schema type.

        Returns:
            Valid ``StructuredRoutineAIOutput`` instance.
        """
        del system_instruction, prompt, response_schema
        output = StructuredRoutineAIOutput(
            summary="AI tailored summary for Delhi.",
            aqi_context_note="Grounded in live estimate.",
            recommendations=_build_stub_routine_recommendations(),
        )
        return output  # type: ignore[return-value]


class _StubGeminiFailure(GeminiService):
    """Stub Gemini client simulating a failed or timed-out AI generation."""

    @property
    def is_available(self) -> bool:
        """Report stub Gemini availability as enabled.

        Returns:
            Always ``True`` for this test stub.
        """
        return True

    async def generate_structured(
        self,
        system_instruction: str,
        prompt: str,
        response_schema: Type[SchemaT],
    ) -> Optional[SchemaT]:
        """Simulate Gemini failure by returning ``None``.

        Args:
            system_instruction: System prompt (unused in stub).
            prompt: User prompt (unused in stub).
            response_schema: Expected Pydantic schema type (unused in stub).

        Returns:
            Always ``None``.
        """
        del system_instruction, prompt, response_schema
        return None


@pytest.mark.anyio
async def test_routine_uses_gemini_when_available() -> None:
    """Verify routine planner uses Gemini structured output when available."""
    aq = AirQualityService(Settings(GEMINI_API_KEY=""))
    loc = LocationResult(name="Delhi", latitude=DELHI_LATITUDE, longitude=DELHI_LONGITUDE)
    snapshot = aq.build_demo_snapshot(loc)

    planner = RoutinePlannerService(
        gemini_service=_StubGeminiSuccess(Settings(GEMINI_API_KEY="fake")),
        settings=Settings(GEMINI_API_KEY="fake"),
    )
    plan = await planner.build_routine(snapshot, RoutinePreferences())
    assert plan.generation_mode == "gemini_ai"
    assert len(plan.recommendations) == EXPECTED_RECOMMENDATION_COUNT
    assert plan.summary == "AI tailored summary for Delhi."


@pytest.mark.anyio
async def test_routine_falls_back_gracefully_when_gemini_fails() -> None:
    """Verify routine planner falls back cleanly when Gemini returns None."""
    aq = AirQualityService(Settings(GEMINI_API_KEY=""))
    loc = LocationResult(name="Delhi", latitude=DELHI_LATITUDE, longitude=DELHI_LONGITUDE)
    snapshot = aq.build_demo_snapshot(loc)

    planner = RoutinePlannerService(
        gemini_service=_StubGeminiFailure(Settings(GEMINI_API_KEY="")),
        settings=Settings(GEMINI_API_KEY=""),
    )
    plan = await planner.build_routine(
        snapshot,
        RoutinePreferences(
            role="outdoor_worker",
            commute_mode="private_car",
            commute_duration_minutes=COMMUTE_DURATION_MINUTES,
        ),
    )
    assert plan.generation_mode == "rule_based_fallback"
    blocks = {rec.time_block for rec in plan.recommendations}
    assert blocks == {"Morning", "Afternoon", "Evening"}
    assert "indoors" in plan.recommendations[0].what_to_do.lower()
