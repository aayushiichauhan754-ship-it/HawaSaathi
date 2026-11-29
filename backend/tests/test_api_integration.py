"""Integration tests for FastAPI REST endpoints, validation, and user journey."""

from typing import Optional

from fastapi.testclient import TestClient
import pytest

from app.api import routes
from app.main import create_app
from app.models.air_quality import AirQualitySnapshot, LocationResult

HTTP_OK = 200
HTTP_UNPROCESSABLE_ENTITY = 422
MIN_RECOMMENDATIONS_COUNT = 3
MIN_INDOOR_CHECKLIST_COUNT = 2
MIN_CHAT_REPLY_LENGTH = 20


def test_health_and_popular_cities() -> None:
    """Verify health probe hides secrets and popular cities include Delhi."""
    client = TestClient(create_app())
    health = client.get("/api/v1/health")
    assert health.status_code == HTTP_OK
    body = health.json()
    assert body["status"] == "ok"
    assert "gemini_api_key" not in body

    cities = client.get("/api/v1/locations/popular")
    assert cities.status_code == HTTP_OK
    assert any(city["name"] == "Delhi" for city in cities.json())


def test_input_validation_rejects_invalid_coordinates_and_inputs() -> None:
    """Verify FastAPI request validation rejects out-of-range coordinates and commute km."""
    client = TestClient(create_app())
    bad_geo = client.get("/api/v1/air-quality?latitude=999&longitude=77")
    assert bad_geo.status_code == HTTP_UNPROCESSABLE_ENTITY

    bad_calc = client.post(
        "/api/v1/impact/calculate",
        json={"round_trip_commute_km": -10, "current_commute": "petrol_car_solo"},
    )
    assert bad_calc.status_code == HTTP_UNPROCESSABLE_ENTITY


def _assert_air_quality_and_routine(client: TestClient) -> None:
    """Assert air-quality snapshot and routine planner integration responses.

    Args:
        client: Configured FastAPI ``TestClient`` instance.
    """
    aq_resp = client.get("/api/v1/air-quality?latitude=28.6139&longitude=77.2090&city_name=Delhi")
    assert aq_resp.status_code == HTTP_OK
    assert aq_resp.json()["indian_aqi"] is not None

    routine_resp = client.post(
        "/api/v1/routine/plan",
        json={
            "latitude": 28.6139,
            "longitude": 77.209,
            "city_name": "Delhi",
            "preferences": {
                "role": "working_professional",
                "commute_mode": "private_car",
                "commute_duration_minutes": 50,
                "activity_preference": "balanced",
                "household_routine": "Morning tea and evening walk",
                "sensitive_household_members": True,
            },
        },
    )
    assert routine_resp.status_code == HTTP_OK
    assert len(routine_resp.json()["recommendations"]) >= MIN_RECOMMENDATIONS_COUNT


def _assert_indoor_and_calculator(client: TestClient) -> None:
    """Assert indoor assessment and emission calculator integration responses.

    Args:
        client: Configured FastAPI ``TestClient`` instance.
    """
    indoor_resp = client.post(
        "/api/v1/indoor/assess",
        json={"room_type": "living_room", "outdoor_indian_aqi": 320},
    )
    assert indoor_resp.status_code == HTTP_OK
    assert len(indoor_resp.json()["checklist"]) >= MIN_INDOOR_CHECKLIST_COUNT

    calc_resp = client.post(
        "/api/v1/impact/calculate",
        json={
            "round_trip_commute_km": 24,
            "current_commute": "petrol_car_solo",
            "alternative_commute": "metro_rail",
            "daily_electricity_kwh_saved": 2.5,
            "weekly_organic_waste_kg_diverted_from_burning": 5,
            "active_days_per_week": 5,
        },
    )
    assert calc_resp.status_code == HTTP_OK
    assert calc_resp.json()["weekly"]["saved_kg_co2e"] > 0


def _assert_chat_and_community(client: TestClient) -> None:
    """Assert AI assistant chat and community action center integration responses.

    Args:
        client: Configured FastAPI ``TestClient`` instance.
    """
    chat_resp = client.post(
        "/api/v1/assistant/chat",
        json={
            "message": "Is it a good time to go outside in my city?",
            "latitude": 28.6139,
            "longitude": 77.209,
            "city_name": "Delhi",
        },
    )
    assert chat_resp.status_code == HTTP_OK
    assert len(chat_resp.json()["reply"]) > MIN_CHAT_REPLY_LENGTH

    comm_resp = client.get("/api/v1/community/overview")
    assert comm_resp.status_code == HTTP_OK
    assert comm_resp.json()["real_aggregate_participants"] == 0

    log_resp = client.post(
        "/api/v1/community/log",
        json={"challenge_id": "carpool-2-days", "completed": True, "city_name": "Delhi"},
    )
    assert log_resp.status_code == HTTP_OK
    assert log_resp.json()["acknowledged"] is True


def test_end_to_end_user_journey_with_mocked_upstream(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify full API user journey across all modules with mocked upstream data.

    Args:
        monkeypatch: Pytest fixture used to stub upstream air-quality fetches.
    """
    client = TestClient(create_app())

    async def _fake_aq(
        latitude: float,
        longitude: float,
        city_name: Optional[str] = None,
        state: Optional[str] = None,
        force_refresh: bool = False,
        use_demo_if_unavailable: bool = False,
    ) -> AirQualitySnapshot:
        """Return a deterministic demo snapshot for integration tests.

        Args:
            latitude: Requested latitude.
            longitude: Requested longitude.
            city_name: Optional city label.
            state: Optional state label (unused).
            force_refresh: Cache bypass flag (unused).
            use_demo_if_unavailable: Fallback demo flag (unused).

        Returns:
            Sample winter smog ``AirQualitySnapshot``.
        """
        del state, force_refresh, use_demo_if_unavailable
        return routes._aq_service.build_demo_snapshot(
            LocationResult(name=city_name or "Delhi", latitude=latitude, longitude=longitude)
        )

    monkeypatch.setattr(routes._aq_service, "get_air_quality", _fake_aq)

    _assert_air_quality_and_routine(client)
    _assert_indoor_and_calculator(client)
    _assert_chat_and_community(client)
