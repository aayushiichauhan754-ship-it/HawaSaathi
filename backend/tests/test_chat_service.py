"""Tests for Module E: HawaSaathi Chat Assistant and Gemini structured parsing."""

from typing import Optional, Type, TypeVar

from pydantic import BaseModel
import pytest

from app.core.config import Settings
from app.models.air_quality import LocationResult
from app.models.chat import ChatRequest, RecommendationCard, StructuredChatAIOutput
from app.services.air_quality_service import AirQualityService
from app.services.chat_service import ChatAssistantService
from app.services.gemini_service import GeminiService

SchemaT = TypeVar("SchemaT", bound=BaseModel)

DELHI_LATITUDE = 28.61
DELHI_LONGITUDE = 77.21
MIN_FALLBACK_REPLY_LENGTH = 30
EXPECTED_STUB_CARD_COUNT = 1


def _build_stub_chat_output() -> StructuredChatAIOutput:
    """Create a deterministic structured chat response for Gemini stub tests.

    Returns:
        Populated ``StructuredChatAIOutput`` test fixture.
    """
    return StructuredChatAIOutput(
        reply="Today is hazy in Delhi; wait for the midday window.",
        cards=[
            RecommendationCard(
                title="Outdoor Timing",
                action_steps=["Go out between 1 PM and 3 PM."],
                rationale="Afternoon mixing lowers PM2.5.",
                confidence="Moderate",
            )
        ],
        uncertainty_note="Model estimate only.",
        suggested_follow_ups=["How can I improve my indoor air quality?"],
    )


class _StubChatGemini(GeminiService):
    """Stub Gemini client returning a fixed structured chat output.

    Attributes:
        is_available: Always True to simulate configured Gemini credentials.
    """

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
        """Return a deterministic ``StructuredChatAIOutput`` instance.

        Args:
            system_instruction: System prompt (unused in stub).
            prompt: User prompt (unused in stub).
            response_schema: Expected Pydantic schema type.

        Returns:
            ``StructuredChatAIOutput`` cast to the requested schema type.
        """
        del system_instruction, prompt, response_schema
        return _build_stub_chat_output()  # type: ignore[return-value]


@pytest.mark.anyio
async def test_chat_assistant_uses_gemini_structured_output() -> None:
    """Verify chat assistant uses Gemini structured output when available."""
    aq = AirQualityService(Settings(GEMINI_API_KEY=""))
    snap = aq.build_demo_snapshot(
        LocationResult(name="Delhi", latitude=DELHI_LATITUDE, longitude=DELHI_LONGITUDE)
    )
    service = ChatAssistantService(
        gemini_service=_StubChatGemini(Settings(GEMINI_API_KEY="fake")),
        settings=Settings(GEMINI_API_KEY="fake"),
    )

    res = await service.reply(
        ChatRequest(
            message="Is it a good time to go outside in my city?",
            latitude=DELHI_LATITUDE,
            longitude=DELHI_LONGITUDE,
            city_name="Delhi",
        ),
        snapshot=snap,
    )
    assert res.generation_mode == "gemini_ai"
    assert len(res.cards) == EXPECTED_STUB_CARD_COUNT
    assert "Delhi" in res.reply


@pytest.mark.anyio
async def test_chat_assistant_fallback_handles_key_topics() -> None:
    """Verify rule-based chat fallback produces structured cards across key topics."""
    aq = AirQualityService(Settings(GEMINI_API_KEY=""))
    snap = aq.build_demo_snapshot(
        LocationResult(name="Delhi", latitude=DELHI_LATITUDE, longitude=DELHI_LONGITUDE)
    )
    service = ChatAssistantService(settings=Settings(GEMINI_API_KEY=""))

    for question in [
        "What does PM2.5 mean?",
        "Why is winter pollution worse?",
        "How can I improve my indoor air quality?",
        "How can I reduce pollution from my daily commute?",
    ]:
        res = await service.reply(
            ChatRequest(
                message=question,
                latitude=DELHI_LATITUDE,
                longitude=DELHI_LONGITUDE,
                city_name="Delhi",
            ),
            snapshot=snap,
        )
        assert res.generation_mode == "rule_based_fallback"
        assert len(res.reply) > MIN_FALLBACK_REPLY_LENGTH
        assert len(res.cards) >= EXPECTED_STUB_CARD_COUNT
