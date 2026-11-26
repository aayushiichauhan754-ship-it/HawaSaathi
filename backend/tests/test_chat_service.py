"""Tests for Module E: HawaSaathi Chat Assistant & Gemini structured parsing."""

import pytest

from app.core.config import Settings
from app.models.air_quality import LocationResult
from app.models.chat import ChatRequest, RecommendationCard, StructuredChatAIOutput
from app.services.air_quality_service import AirQualityService
from app.services.chat_service import ChatAssistantService


class _StubChatGemini:
    is_available = True

    async def generate_structured(self, system_instruction, prompt, response_schema):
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


@pytest.mark.anyio
async def test_chat_assistant_uses_gemini_structured_output():
    aq = AirQualityService(Settings(GEMINI_API_KEY=""))
    snap = aq.build_demo_snapshot(LocationResult(name="Delhi", latitude=28.61, longitude=77.21))
    service = ChatAssistantService(gemini_service=_StubChatGemini(), settings=Settings(GEMINI_API_KEY="fake"))

    res = await service.reply(
        ChatRequest(
            message="Is it a good time to go outside in my city?",
            latitude=28.61,
            longitude=77.21,
            city_name="Delhi",
        ),
        snapshot=snap,
    )
    assert res.generation_mode == "gemini_ai"
    assert len(res.cards) == 1
    assert "Delhi" in res.reply


@pytest.mark.anyio
async def test_chat_assistant_fallback_handles_key_topics():
    aq = AirQualityService(Settings(GEMINI_API_KEY=""))
    snap = aq.build_demo_snapshot(LocationResult(name="Delhi", latitude=28.61, longitude=77.21))
    service = ChatAssistantService(settings=Settings(GEMINI_API_KEY=""))

    for question in [
        "What does PM2.5 mean?",
        "Why is winter pollution worse?",
        "How can I improve my indoor air quality?",
        "How can I reduce pollution from my daily commute?",
    ]:
        res = await service.reply(
            ChatRequest(message=question, latitude=28.61, longitude=77.21, city_name="Delhi"),
            snapshot=snap,
        )
        assert res.generation_mode == "rule_based_fallback"
        assert len(res.reply) > 30
        assert len(res.cards) >= 1
