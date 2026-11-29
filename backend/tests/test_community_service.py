"""Tests for Module F: Community Action Center service and endpoints."""

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from app.api.routes import community_overview, log_community_action
from app.main import create_app
from app.models.community import CommunityLogRequest
from app.services.community_service import (
    COMMUNITY_CHALLENGES,
    SAMPLE_BENCHMARKS,
    get_community_overview,
)

EXPECTED_CHALLENGE_COUNT = 5
OVERSIZED_CHALLENGE_ID_LENGTH = 65
HTTP_OK_STATUS = 200


def test_get_community_overview_returns_challenges_and_transparent_benchmarks() -> None:
    """Verify community overview exposes all challenges and labeled sample benchmarks."""
    overview = get_community_overview()

    assert len(overview.challenges) == len(COMMUNITY_CHALLENGES)
    assert len(overview.challenges) >= EXPECTED_CHALLENGE_COUNT
    challenge_ids = {c.id for c in overview.challenges}
    assert {
        "carpool-2-days",
        "no-leaf-burning",
        "geyser-ac-optimization",
        "public-transit-errands",
        "rwa-clean-air-note",
    }.issubset(challenge_ids)

    assert len(overview.sample_benchmarks) == len(SAMPLE_BENCHMARKS)
    assert all(b.is_sample_benchmark for b in overview.sample_benchmarks)
    assert overview.real_aggregate_participants == 0
    assert "locally" in overview.data_transparency_note.lower()


def test_community_log_request_validation() -> None:
    """Verify community check-in payload accepts valid identifiers and rejects bad lengths."""
    req = CommunityLogRequest(challenge_id="carpool-2-days", completed=False, city_name="Pune")
    assert req.challenge_id == "carpool-2-days"
    assert req.completed is False
    assert req.city_name == "Pune"

    with pytest.raises(ValidationError):
        CommunityLogRequest(challenge_id="")

    with pytest.raises(ValidationError):
        CommunityLogRequest(challenge_id="a" * OVERSIZED_CHALLENGE_ID_LENGTH)


@pytest.mark.anyio
async def test_community_route_handlers_async() -> None:
    """Verify community overview and log route handlers work asynchronously."""
    overview = await community_overview()
    assert len(overview.challenges) == EXPECTED_CHALLENGE_COUNT

    ack = await log_community_action(
        CommunityLogRequest(challenge_id="no-leaf-burning", completed=True, city_name="Jaipur")
    )
    assert ack["acknowledged"] is True
    assert ack["challenge_id"] == "no-leaf-burning"
    assert ack["completed"] is True
    assert ack["city_name"] == "Jaipur"
    assert "locally" in ack["storage_note"].lower()


def test_community_endpoints_via_test_client() -> None:
    """Verify community GET overview and POST log endpoints via HTTP test client."""
    client = TestClient(create_app())

    overview_resp = client.get("/api/v1/community/overview")
    assert overview_resp.status_code == HTTP_OK_STATUS
    body = overview_resp.json()
    assert len(body["challenges"]) == EXPECTED_CHALLENGE_COUNT
    assert body["real_aggregate_participants"] == 0

    log_resp = client.post(
        "/api/v1/community/log",
        json={"challenge_id": "geyser-ac-optimization", "completed": True, "city_name": "Bengaluru"},
    )
    assert log_resp.status_code == HTTP_OK_STATUS
    assert log_resp.json()["acknowledged"] is True
