"""Tests for Module B: AI Routine Planner & deterministic fallback."""

import pytest

from app.core.config import Settings
from app.models.air_quality import LocationResult
from app.models.routine import (
    RoutinePreferences,
    RoutineRecommendationItem,
    StructuredRoutineAIOutput,
)
from app.services.air_quality_service import AirQualityService
from app.services.routine_service import RoutinePlannerService


class _StubGeminiSuccess:
    is_available = True

    async def generate_structured(self, system_instruction, prompt, response_schema):
        return StructuredRoutineAIOutput(
            summary="AI tailored summary for Delhi.",
            aqi_context_note="Grounded in live estimate.",
            recommendations=[
                RoutineRecommendationItem(
                    time_block="Morning",
                    recommended_window="7:00 AM - 9:00 AM",
                    what_to_do="Do indoor stretching.",
                    why_it_matters="Morning smog traps PM2.5.",
                    expected_benefit="Lower peak exposure.",
                    estimated_environmental_impact="Zero extra cold-start car travel.",
                    confidence_and_limitations="Moderate confidence.",
                ),
                RoutineRecommendationItem(
                    time_block="Afternoon",
                    recommended_window="1:00 PM - 3:00 PM",
                    what_to_do="Use metro rail and brief cross-ventilation.",
                    why_it_matters="Afternoon mixing improves dispersion.",
                    expected_benefit="Fresher indoor air.",
                    estimated_environmental_impact="~2.5 kg CO2e saved vs car.",
                    confidence_and_limitations="High confidence on transit savings.",
                ),
                RoutineRecommendationItem(
                    time_block="Evening",
                    recommended_window="7:00 PM - 9:00 PM",
                    what_to_do="Keep windows shut and damp-mop.",
                    why_it_matters="Evening cooling traps street exhaust.",
                    expected_benefit="Cleaner sleeping space.",
                    estimated_environmental_impact="Saves standby electricity.",
                    confidence_and_limitations="Does not measure indoor AQI.",
                ),
            ],
        )


class _StubGeminiFailure:
    is_available = True

    async def generate_structured(self, system_instruction, prompt, response_schema):
        return None


@pytest.mark.anyio
async def test_routine_uses_gemini_when_available():
    aq = AirQualityService(Settings(GEMINI_API_KEY=""))
    loc = LocationResult(name="Delhi", latitude=28.61, longitude=77.21)
    snapshot = aq.build_demo_snapshot(loc)

    planner = RoutinePlannerService(gemini_service=_StubGeminiSuccess(), settings=Settings(GEMINI_API_KEY="fake"))
    plan = await planner.build_routine(snapshot, RoutinePreferences())
    assert plan.generation_mode == "gemini_ai"
    assert len(plan.recommendations) == 3
    assert plan.summary == "AI tailored summary for Delhi."


@pytest.mark.anyio
async def test_routine_falls_back_gracefully_when_gemini_fails():
    aq = AirQualityService(Settings(GEMINI_API_KEY=""))
    loc = LocationResult(name="Delhi", latitude=28.61, longitude=77.21)
    snapshot = aq.build_demo_snapshot(loc)

    planner = RoutinePlannerService(gemini_service=_StubGeminiFailure(), settings=Settings(GEMINI_API_KEY=""))
    plan = await planner.build_routine(
        snapshot,
        RoutinePreferences(role="outdoor_worker", commute_mode="private_car", commute_duration_minutes=60),
    )
    assert plan.generation_mode == "rule_based_fallback"
    blocks = {r.time_block for r in plan.recommendations}
    assert blocks == {"Morning", "Afternoon", "Evening"}
    assert "indoors" in plan.recommendations[0].what_to_do.lower()
