"""Models for Module E: HawaSaathi AI Assistant."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field
from app.models.routine import RoutinePreferences


class ChatMessageInput(BaseModel):
    """Prior conversation turn for contextual continuity."""

    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=1500)


class ChatRequest(BaseModel):
    """Conversational query payload with location and lifestyle context."""

    message: str = Field(..., min_length=2, max_length=1200)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    city_name: str = Field(..., min_length=1, max_length=120)
    preferences: Optional[RoutinePreferences] = None
    history: List[ChatMessageInput] = Field(default_factory=list, max_length=8)
    use_demo_if_unavailable: bool = False


class RecommendationCard(BaseModel):
    """Structured recommendation card embedded in assistant response."""

    title: str
    action_steps: List[str] = Field(min_length=1, max_length=4)
    rationale: str
    confidence: Literal["High", "Moderate", "Limited"]


class StructuredChatAIOutput(BaseModel):
    """Strict schema requested from Gemini for conversational responses."""

    reply: str = Field(description="Clear, concise, empathetic conversational answer grounded in provided data")
    cards: List[RecommendationCard] = Field(default_factory=list, max_length=3)
    uncertainty_note: str = Field(description="Honest note on data limitations, forecast uncertainty, or non-medical scope")
    suggested_follow_ups: List[str] = Field(default_factory=list, max_length=3)


class ChatResponse(BaseModel):
    """Assistant response returned to UI."""

    reply: str
    cards: List[RecommendationCard] = Field(default_factory=list)
    uncertainty_note: str
    suggested_follow_ups: List[str] = Field(default_factory=list)
    generation_mode: Literal["gemini_ai", "rule_based_fallback"]
    model_name: Optional[str] = None
    context_city: str
    context_indian_aqi: Optional[int] = None
    context_data_source: str

