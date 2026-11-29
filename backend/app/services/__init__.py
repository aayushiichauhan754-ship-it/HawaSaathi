"""Domain and integration services for HawaSaathi."""

from app.services.air_quality_service import CURATED_INDIAN_CITIES, AirQualityService
from app.services.alert_service import generate_smart_alerts
from app.services.aqi_classifier import (
    classify_indian_aqi,
    compute_indian_aqi,
    compute_sub_index,
)
from app.services.calculator_service import calculate_emission_impact
from app.services.chat_service import ChatAssistantService
from app.services.community_service import (
    COMMUNITY_CHALLENGES,
    SAMPLE_BENCHMARKS,
    get_community_overview,
)
from app.services.gemini_service import GeminiService
from app.services.indoor_service import evaluate_indoor_air
from app.services.routine_service import RoutinePlannerService

__all__ = [
    "AirQualityService",
    "COMMUNITY_CHALLENGES",
    "CURATED_INDIAN_CITIES",
    "ChatAssistantService",
    "GeminiService",
    "RoutinePlannerService",
    "SAMPLE_BENCHMARKS",
    "calculate_emission_impact",
    "classify_indian_aqi",
    "compute_indian_aqi",
    "compute_sub_index",
    "evaluate_indoor_air",
    "generate_smart_alerts",
    "get_community_overview",
]
