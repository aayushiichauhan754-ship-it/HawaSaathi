"""REST API endpoints for all HawaSaathi modules."""

import logging
from typing import Annotated, Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import AfterValidator, BeforeValidator

from app.core.config import get_settings
from app.core.rate_limit import rate_limit_ai, rate_limit_data, rate_limit_health
from app.core.security import (
    sanitize_text,
    strip_control_characters,
    validate_city_name,
    validate_latitude,
    validate_longitude,
)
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

logger = logging.getLogger(__name__)

API_PREFIX = "/api/v1"
CITY_NAME_MAX_LENGTH = 100
SEARCH_QUERY_MIN_LENGTH = 1
SEARCH_QUERY_MAX_LENGTH = 100
STATE_NAME_MAX_LENGTH = 100
SEARCH_LIMIT_DEFAULT = 8
SEARCH_LIMIT_MIN = 1
SEARCH_LIMIT_MAX = 20
LATITUDE_MIN = -90.0
LATITUDE_MAX = 90.0
LONGITUDE_MIN = -180.0
LONGITUDE_MAX = 180.0

router = APIRouter(prefix=API_PREFIX, tags=["hawasaathi"])

_aq_service = AirQualityService()
_routine_service = RoutinePlannerService()
_chat_service = ChatAssistantService()


def _clean_required_city(value: str) -> str:
    """Validate and normalize a required city name query parameter.

    Args:
        value: Raw query string provided for city name or search text.

    Returns:
        Sanitized city name string.

    Raises:
        ValueError: If the city query contains invalid characters or fails bounds checks.
    """
    return validate_city_name(strip_control_characters(value), max_length=CITY_NAME_MAX_LENGTH)


def _clean_optional_city(value: Optional[str]) -> Optional[str]:
    """Validate and normalize an optional city name query parameter.

    Args:
        value: Optional raw city name query string.

    Returns:
        Sanitized city name string or ``None`` when omitted.

    Raises:
        ValueError: If a provided city name fails validation rules.
    """
    if value is None:
        return None
    return validate_city_name(strip_control_characters(value), max_length=CITY_NAME_MAX_LENGTH)


def _clean_optional_state(value: Optional[str]) -> Optional[str]:
    """Sanitize an optional state or region query parameter.

    Args:
        value: Optional raw state query string.

    Returns:
        Sanitized state string or ``None`` if omitted or empty after cleanup.
    """
    if value is None:
        return None
    cleaned = sanitize_text(value, max_length=STATE_NAME_MAX_LENGTH, strip_html_tags=True)
    return cleaned or None


ValidatedCityQuery = Annotated[str, AfterValidator(_clean_required_city)]
OptionalCityQuery = Annotated[Optional[str], AfterValidator(_clean_optional_city)]
OptionalStateQuery = Annotated[Optional[str], BeforeValidator(_clean_optional_state)]
ValidatedLatitudeQuery = Annotated[float, AfterValidator(validate_latitude)]
ValidatedLongitudeQuery = Annotated[float, AfterValidator(validate_longitude)]


@router.get("/health", dependencies=[Depends(rate_limit_health)])
async def health_check() -> Dict[str, Any]:
    """Operational readiness probe without exposing sensitive secrets.

    Returns:
        Service status dictionary with configuration readiness flags.
    """
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "gemini_configured": settings.gemini_configured,
        "cpcb_configured": settings.cpcb_configured,
    }


@router.get(
    "/locations/popular",
    response_model=List[LocationResult],
    dependencies=[Depends(rate_limit_data)],
)
async def get_popular_indian_cities() -> List[LocationResult]:
    """Return curated major Indian cities for quick selection.

    Returns:
        List of preconfigured Indian city :class:`LocationResult` objects.
    """
    return CURATED_INDIAN_CITIES


@router.get(
    "/locations/search",
    response_model=List[LocationResult],
    dependencies=[Depends(rate_limit_data)],
)
async def search_locations(
    q: ValidatedCityQuery = Query(
        ...,
        min_length=SEARCH_QUERY_MIN_LENGTH,
        max_length=SEARCH_QUERY_MAX_LENGTH,
        description="City name to search",
    ),
    limit: int = Query(
        default=SEARCH_LIMIT_DEFAULT,
        ge=SEARCH_LIMIT_MIN,
        le=SEARCH_LIMIT_MAX,
    ),
) -> List[LocationResult]:
    """Search locations via Open-Meteo Geocoding API (prioritizing India).

    Args:
        q: Validated city name query string.
        limit: Maximum number of matching locations to return.

    Returns:
        List of matching :class:`LocationResult` objects.
    """
    return await _aq_service.search_locations(query=q, limit=limit)


@router.get(
    "/air-quality",
    response_model=AirQualitySnapshot,
    dependencies=[Depends(rate_limit_data)],
)
async def get_air_quality(
    latitude: ValidatedLatitudeQuery = Query(..., ge=LATITUDE_MIN, le=LATITUDE_MAX),
    longitude: ValidatedLongitudeQuery = Query(..., ge=LONGITUDE_MIN, le=LONGITUDE_MAX),
    city_name: OptionalCityQuery = Query(default=None, max_length=CITY_NAME_MAX_LENGTH),
    state: OptionalStateQuery = Query(default=None, max_length=STATE_NAME_MAX_LENGTH),
    refresh: bool = Query(default=False),
    use_demo_if_unavailable: bool = Query(default=False),
) -> AirQualitySnapshot:
    """Retrieve live air quality, weather, 24h forecast, provenance, and smart alerts.

    Args:
        latitude: Geographic latitude in decimal degrees.
        longitude: Geographic longitude in decimal degrees.
        city_name: Optional city label override.
        state: Optional state/region label override.
        refresh: When ``True``, bypass cached observations.
        use_demo_if_unavailable: Whether to fall back to a labeled demo snapshot on outage.

    Returns:
        Populated :class:`AirQualitySnapshot` for the requested coordinates.
    """
    return await _aq_service.get_air_quality(
        latitude=latitude,
        longitude=longitude,
        city_name=city_name,
        state=state,
        force_refresh=refresh,
        use_demo_if_unavailable=use_demo_if_unavailable,
    )


@router.post(
    "/routine/plan",
    response_model=RoutinePlanResponse,
    dependencies=[Depends(rate_limit_ai)],
)
async def plan_daily_routine(payload: RoutinePlanRequest) -> RoutinePlanResponse:
    """Generate personalized Morning/Afternoon/Evening routine adapted to city AQI.

    Args:
        payload: User coordinates, city name, and lifestyle preferences.

    Returns:
        Structured :class:`RoutinePlanResponse` tailored to air quality conditions.
    """
    snapshot = await _aq_service.get_air_quality(
        latitude=payload.latitude,
        longitude=payload.longitude,
        city_name=payload.city_name,
        use_demo_if_unavailable=payload.use_demo_if_unavailable,
    )
    return await _routine_service.build_routine(snapshot=snapshot, preferences=payload.preferences)


@router.post(
    "/indoor/assess",
    response_model=IndoorAssessmentResponse,
    dependencies=[Depends(rate_limit_data)],
)
async def assess_indoor_air(payload: IndoorAssessmentRequest) -> IndoorAssessmentResponse:
    """Evaluate indoor pollution drivers and generate room-specific mitigation checklist.

    Args:
        payload: Questionnaire inputs describing household indoor air factors.

    Returns:
        Deterministic :class:`IndoorAssessmentResponse` risk assessment and checklist.
    """
    return evaluate_indoor_air(payload)


@router.post(
    "/impact/calculate",
    response_model=ImpactCalculatorResponse,
    dependencies=[Depends(rate_limit_data)],
)
async def calculate_impact(payload: ImpactCalculatorRequest) -> ImpactCalculatorResponse:
    """Compute transparent daily/weekly/monthly CO2e impact comparisons.

    Args:
        payload: Commute, electricity, and waste diversion inputs.

    Returns:
        Auditable :class:`ImpactCalculatorResponse` emissions comparison.
    """
    return calculate_emission_impact(payload)


@router.post(
    "/assistant/chat",
    response_model=ChatResponse,
    dependencies=[Depends(rate_limit_ai)],
)
async def chat_with_assistant(payload: ChatRequest) -> ChatResponse:
    """Conversational AI assistant grounded in current city air quality and preferences.

    Args:
        payload: User message, location context, and optional conversation history.

    Returns:
        Structured :class:`ChatResponse` with recommendation cards and disclaimers.
    """
    snapshot = await _aq_service.get_air_quality(
        latitude=payload.latitude,
        longitude=payload.longitude,
        city_name=payload.city_name,
        use_demo_if_unavailable=payload.use_demo_if_unavailable,
    )
    return await _chat_service.reply(req=payload, snapshot=snapshot)


@router.get(
    "/community/overview",
    response_model=CommunityOverviewResponse,
    dependencies=[Depends(rate_limit_data)],
)
async def community_overview() -> CommunityOverviewResponse:
    """Retrieve community sustainability challenges and transparent sample benchmarks.

    Returns:
        :class:`CommunityOverviewResponse` containing challenges and sample benchmarks.
    """
    return get_community_overview()


@router.post(
    "/community/log",
    dependencies=[Depends(rate_limit_data)],
)
async def log_community_action(payload: CommunityLogRequest) -> Dict[str, Any]:
    """Validate and acknowledge a personal community sustainability check-in.

    Args:
        payload: Validated community challenge check-in payload.

    Returns:
        Acknowledgement dictionary confirming local-only persistence notice.
    """
    logger.info("Acknowledged community log for challenge %s", payload.challenge_id)
    return {
        "acknowledged": True,
        "challenge_id": payload.challenge_id,
        "completed": payload.completed,
        "city_name": payload.city_name,
        "storage_note": "Saved locally in your browser; no central user tracking database is active.",
    }
