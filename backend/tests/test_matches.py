from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.main import app
from app.core.dependencies import get_current_user
from app.api.v1.endpoints import matches as matches_endpoint


def create_test_user():
    return SimpleNamespace(
        id=uuid4(),
        full_name="Test User",
        email="test@example.com",
        role="fan",
        is_active=True
    )


def create_test_match():
    return SimpleNamespace(
        id=uuid4(),
        home_team_id=uuid4(),
        away_team_id=uuid4(),
        home_team_name="India",
        away_team_name="Australia",
        match_type="T20",
        venue="Mumbai Stadium",
        status="scheduled",
        start_time=datetime(
            2026, 12, 25, 14, 30,
            tzinfo=timezone.utc
        ),
        created_at=datetime(
            2026, 12, 20, 10, 0,
            tzinfo=timezone.utc
        )
    )


@pytest.fixture
def authenticated_client(client):

    app.dependency_overrides[get_current_user] = (
        lambda: create_test_user()
    )

    yield client

    app.dependency_overrides.clear()


def test_list_matches(authenticated_client, monkeypatch):

    match = create_test_match()

    mock_get_all = AsyncMock(
        return_value=[
            {
                "id": match.id,
                "home_team_id": match.home_team_id,
                "away_team_id": match.away_team_id,
                "home_team_name": match.home_team_name,
                "away_team_name": match.away_team_name,
                "match_type": match.match_type,
                "venue": match.venue,
                "status": match.status,
                "start_time": match.start_time,
                "created_at": match.created_at
            }
        ]
    )

    monkeypatch.setattr(
        matches_endpoint,
        "get_all_matches",
        mock_get_all
    )

    response = authenticated_client.get(
        "/api/v1/matches/"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["home_team_name"] == "India"
    assert data[0]["away_team_name"] == "Australia"
    assert data[0]["status"] == "scheduled"

    mock_get_all.assert_awaited_once()


def test_get_match_by_id(authenticated_client, monkeypatch):

    match = create_test_match()

    mock_get_match = AsyncMock(
        return_value=match
    )

    monkeypatch.setattr(
        matches_endpoint,
        "get_match_by_id",
        mock_get_match
    )

    response = authenticated_client.get(
        f"/api/v1/matches/{match.id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == str(match.id)
    assert data["match_type"] == "T20"
    assert data["venue"] == "Mumbai Stadium"

    mock_get_match.assert_awaited_once()


def test_match_not_found(authenticated_client, monkeypatch):

    match_id = uuid4()

    mock_get_match = AsyncMock(
        side_effect=HTTPException(
            status_code=404,
            detail="Match not found"
        )
    )

    monkeypatch.setattr(
        matches_endpoint,
        "get_match_by_id",
        mock_get_match
    )

    response = authenticated_client.get(
        f"/api/v1/matches/{match_id}"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Match not found"


def test_invalid_match_uuid(authenticated_client):

    response = authenticated_client.get(
        "/api/v1/matches/invalid-uuid"
    )

    assert response.status_code == 422
