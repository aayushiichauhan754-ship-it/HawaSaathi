"""Integration tests for FastAPI REST endpoints, validation, and user journey."""

from fastapi.testclient import TestClient
from app.api import routes
from app.main import create_app
from app.models.air_quality import LocationResult


def test_health_and_popular_cities():
    client = TestClient(create_app())
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert "gemini_api_key" not in body  # Never leak secrets

    cities = client.get("/api/v1/locations/popular")
    assert cities.status_code == 200
    assert any(c["name"] == "Delhi" for c in cities.json())


def test_input_validation_rejects_invalid_coordinates_and_inputs():
    client = TestClient(create_app())
    bad_geo = client.get("/api/v1/air-quality?latitude=999&longitude=77")
    assert bad_geo.status_code == 422

    bad_calc = client.post(
        "/api/v1/impact/calculate",
        json={"round_trip_commute_km": -10, "current_commute": "petrol_car_solo"},
    )
    assert bad_calc.status_code == 422


def test_end_to_end_user_journey_with_mocked_upstream(monkeypatch):
    client = TestClient(create_app())

    async def fake_aq(
        latitude: float,
        longitude: float,
        city_name=None,
        state=None,
        force_refresh: bool = False,
        use_demo_if_unavailable: bool = False,
    ):
        return routes._aq_service.build_demo_snapshot(
            LocationResult(name=city_name or "Delhi", latitude=latitude, longitude=longitude)
        )

    monkeypatch.setattr(routes._aq_service, "get_air_quality", fake_aq)

    # 1. Fetch city air quality
    aq_resp = client.get("/api/v1/air-quality?latitude=28.6139&longitude=77.2090&city_name=Delhi")
    assert aq_resp.status_code == 200
    assert aq_resp.json()["indian_aqi"] is not None

    # 2. Generate personalized routine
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
    assert routine_resp.status_code == 200
    assert len(routine_resp.json()["recommendations"]) >= 3

    # 3. Evaluate indoor air
    indoor_resp = client.post(
        "/api/v1/indoor/assess",
        json={"room_type": "living_room", "outdoor_indian_aqi": 320},
    )
    assert indoor_resp.status_code == 200
    assert len(indoor_resp.json()["checklist"]) >= 2

    # 4. Calculate sustainable impact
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
    assert calc_resp.status_code == 200
    assert calc_resp.json()["weekly"]["saved_kg_co2e"] > 0

    # 5. Ask AI assistant
    chat_resp = client.post(
        "/api/v1/assistant/chat",
        json={
            "message": "Is it a good time to go outside in my city?",
            "latitude": 28.6139,
            "longitude": 77.209,
            "city_name": "Delhi",
        },
    )
    assert chat_resp.status_code == 200
    assert len(chat_resp.json()["reply"]) > 20

    # 6. Community overview & log
    comm_resp = client.get("/api/v1/community/overview")
    assert comm_resp.status_code == 200
    assert comm_resp.json()["real_aggregate_participants"] == 0
    log_resp = client.post(
        "/api/v1/community/log",
        json={"challenge_id": "carpool-2-days", "completed": True, "city_name": "Delhi"},
    )
    assert log_resp.status_code == 200
    assert log_resp.json()["acknowledged"] is True

