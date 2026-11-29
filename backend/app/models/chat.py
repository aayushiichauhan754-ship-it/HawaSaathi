"""Models for Module E: HawaSaathi AI Assistant."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator

from app.core.security import (
    CITY_NAME_MAX_LENGTH,
    MAX_LATITUDE,
    MAX_LONGITUDE,
    MIN_LATITUDE,
    MIN_LONGITUDE,
    strip_control_characters,
    strip_html,
    validate_city_name,
    validate_latitude,
    validate_longitude,
)
from app.models.routine import RoutinePreferences

CHAT_MESSAGE_MIN_LENGTH = 2
CHAT_MESSAGE_MAX_LENGTH = 2000
CHAT_HISTORY_CONTENT_MIN_LENGTH = 1
CHAT_HISTORY_MAX_TURNS = 8
MAX_ACTION_STEPS = 4
MIN_ACTION_STEPS = 1
MAX_RECOMMENDATION_CARDS = 3
MAX_FOLLOW_UP_SUGGESTIONS = 3


class ChatMessageInput(BaseModel):
    """Prior conversation turn for contextual continuity."""

    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=CHAT_HISTORY_CONTENT_MIN_LENGTH, max_length=CHAT_MESSAGE_MAX_LENGTH)

    @field_validator("content", mode="before")
    @classmethod
    def _clean_content(cls, value: str) -> str:
        """Strip unsafe markup and control characters from prior chat content.

        Args:
            value: Raw message text from client history.

        Returns:
            Trimmed plain-text message content.
        """
        if not isinstance(value, str):
            return value
        return strip_html(strip_control_characters(value)).strip()


class ChatRequest(BaseModel):
    """Conversational query payload with location and lifestyle context."""

    message: str = Field(..., min_length=CHAT_MESSAGE_MIN_LENGTH, max_length=CHAT_MESSAGE_MAX_LENGTH)
    latitude: float = Field(..., ge=MIN_LATITUDE, le=MAX_LATITUDE, allow_inf_nan=False)
    longitude: float = Field(..., ge=MIN_LONGITUDE, le=MAX_LONGITUDE, allow_inf_nan=False)
    city_name: str = Field(..., min_length=1, max_length=CITY_NAME_MAX_LENGTH)
    preferences: Optional[RoutinePreferences] = None
    history: List[ChatMessageInput] = Field(default_factory=list, max_length=CHAT_HISTORY_MAX_TURNS)
    use_demo_if_unavailable: bool = False

    @field_validator("message", mode="before")
    @classmethod
    def _clean_message(cls, value: str) -> str:
        """Strip unsafe markup and control characters from user message input.

        Args:
            value: Raw user question text.

        Returns:
            Trimmed plain-text user question.
        """
        if not isinstance(value, str):
            return value
        return strip_html(strip_control_characters(value)).strip()

    @field_validator("city_name", mode="before")
    @classmethod
    def _validate_city(cls, value: str) -> str:
        """Validate that ``city_name`` is a clean string matching city naming rules.

        Args:
            value: Raw city name provided in the request.

        Returns:
            Validated city name string.

        Raises:
            ValueError: If ``value`` is not a string or fails city validation.
        """
        if not isinstance(value, str):
            raise ValueError("City name must be a string.")
        return validate_city_name(value, max_length=CITY_NAME_MAX_LENGTH)

    @field_validator("latitude")
    @classmethod
    def _check_lat(cls, value: float) -> float:
        """Validate latitude coordinate bounds and finiteness.

        Args:
            value: Candidate latitude value.

        Returns:
            Validated latitude float.
        """
        return validate_latitude(value)

    @field_validator("longitude")
    @classmethod
    def _check_lon(cls, value: float) -> float:
        """Validate longitude coordinate bounds and finiteness.

        Args:
            value: Candidate longitude value.

        Returns:
            Validated longitude float.
        """
        return validate_longitude(value)


class RecommendationCard(BaseModel):
    """Structured recommendation card embedded in assistant response."""

    title: str
    action_steps: List[str] = Field(min_length=MIN_ACTION_STEPS, max_length=MAX_ACTION_STEPS)
    rationale: str
    confidence: Literal["High", "Moderate", "Limited"]


class StructuredChatAIOutput(BaseModel):
    """Strict schema requested from Gemini for conversational responses."""

    reply: str = Field(
        description="Clear, concise, empathetic conversational answer grounded in provided data",
    )
    cards: List[RecommendationCard] = Field(default_factory=list, max_length=MAX_RECOMMENDATION_CARDS)
    uncertainty_note: str = Field(
        description="Honest note on data limitations, forecast uncertainty, or non-medical scope",
    )
    suggested_follow_ups: List[str] = Field(
        default_factory=list,
        max_length=MAX_FOLLOW_UP_SUGGESTIONS,
    )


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
