"""REST API endpoints for all HawaSaathi modules."""

from typing import List, Optional
from fastapi import APIRouter, Query, Request

from app.core.config import get_settings
from app.core.rate_limit import enforce_ai_rate_limit
from app.models.air_quality import AirQualitySnapshot, LocationResult
from app.models.calculator import ImpactCalculatorRequest, ImpactCalculatorResponse
from app.models.chat import ChatRequest, ChatResponse
from app.models.community import CommunityLogRequest, CommunityOverviewResponse
from app.models.indoor import IndoorAssessmentRequest, IndoorAssessmentResponse
from app.models.routine import RoutinePlanRequest, RoutinePlanResponse
from app.services.air_quality_service import CURATED_INDIAN_CITIES, AirQualityService
from app.services.calculator_service import calculate_emission_impact
from app.services.chat_service import ChatAssistantService
from app.services.community_service import get_community_overview
from app.services.indoor_service import evaluate_indoor_air
from app.services.routine_service import RoutinePlannerService

router = APIRouter(prefix="/api/v1", tags=["hawasaathi"])

_aq_service = AirQualityService()
_routine_service = RoutinePlannerService()
_chat_service = ChatAssistantService()


@router.get("/health")
async def health_check() -> dict:
    """Operational readiness probe without exposing sensitive secrets."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "gemini_configured": settings.gemini_configured,
        "cpcb_configured": settings.cpcb_configured,
    }


@router.get("/locations/popular", response_model=List[LocationResult])
async def get_popular_indian_cities() -> List[LocationResult]:
    """Return curated major Indian cities for quick selection."""
    return CURATED_INDIAN_CITIES


@router.get("/locations/search", response_model=List[LocationResult])
async def search_locations(
    q: str = Query(..., min_length=1, max_length=80, description="City name to search"),
    limit: int = Query(default=8, ge=1, le=20),
) -> List[LocationResult]:
    """Search locations via Open-Meteo Geocoding API (prioritizing India)."""
    return await _aq_service.search_locations(query=q, limit=limit)


@router.get("/air-quality", response_model=AirQualitySnapshot)
async def get_air_quality(
    latitude: float = Query(..., ge=-90.0, le=90.0),
    longitude: float = Query(..., ge=-180.0, le=180.0),
    city_name: Optional[str] = Query(default=None, max_length=100),
    state: Optional[str] = Query(default=None, max_length=100),
    refresh: bool = Query(default=False),
    use_demo_if_unavailable: bool = Query(default=False),
) -> AirQualitySnapshot:
    """Retrieve live air quality, weather, 24h forecast, provenance, and smart alerts."""
    return await _aq_service.get_air_quality(
        latitude=latitude,
        longitude=longitude,
        city_name=city_name,
        state=state,
        force_refresh=refresh,
        use_demo_if_unavailable=use_demo_if_unavailable,
    )


@router.post("/routine/plan", response_model=RoutinePlanResponse)
async def plan_daily_routine(
    payload: RoutinePlanRequest,
    request: Request,
) -> RoutinePlanResponse:
    """Generate personalized Morning/Afternoon/Evening routine adapted to city AQI."""
    settings = get_settings()
    enforce_ai_rate_limit(request, max_per_minute=settings.ai_rate_limit_per_minute)
    snapshot = await _aq_service.get_air_quality(
        latitude=payload.latitude,
        longitude=payload.longitude,
        city_name=payload.city_name,
        use_demo_if_unavailable=payload.use_demo_if_unavailable,
    )
    return await _routine_service.build_routine(snapshot=snapshot, preferences=payload.preferences)


@router.post("/indoor/assess", response_model=IndoorAssessmentResponse)
async def assess_indoor_air(payload: IndoorAssessmentRequest) -> IndoorAssessmentResponse:
    """Evaluate indoor pollution drivers and generate room-specific mitigation checklist."""
    return evaluate_indoor_air(payload)


@router.post("/impact/calculate", response_model=ImpactCalculatorResponse)
async def calculate_impact(payload: ImpactCalculatorRequest) -> ImpactCalculatorResponse:
    """Compute transparent daily/weekly/monthly CO2e impact comparisons."""
    return calculate_emission_impact(payload)


@router.post("/assistant/chat", response_model=ChatResponse)
async def chat_with_assistant(
    payload: ChatRequest,
    request: Request,
) -> ChatResponse:
    """Conversational AI assistant grounded in current city air quality and preferences."""
    settings = get_settings()
    enforce_ai_rate_limit(request, max_per_minute=settings.ai_rate_limit_per_minute)
    snapshot = await _aq_service.get_air_quality(
        latitude=payload.latitude,
        longitude=payload.longitude,
        city_name=payload.city_name,
        use_demo_if_unavailable=payload.use_demo_if_unavailable,
    )
    return await _chat_service.reply(req=payload, snapshot=snapshot)


@router.get("/community/overview", response_model=CommunityOverviewResponse)
async def community_overview() -> CommunityOverviewResponse:
    """Retrieve community sustainability challenges and transparent sample benchmarks."""
    return get_community_overview()


@router.post("/community/log")
async def log_community_action(payload: CommunityLogRequest) -> dict:
    """Validate and acknowledge a personal community sustainability check-in."""
    return {
        "acknowledged": True,
        "challenge_id": payload.challenge_id,
        "completed": payload.completed,
        "city_name": payload.city_name,
        "storage_note": "Saved locally in your browser; no central user tracking database is active.",
    }

