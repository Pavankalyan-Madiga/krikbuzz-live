from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.main import app
from app.core.dependencies import get_current_user
from app.api.v1.endpoints import predictions as predictions_endpoint


def create_test_user():
    return SimpleNamespace(
        id=uuid4(),
        full_name="Test User",
        email="test@example.com",
        role="fan",
        is_active=True
    )


def create_test_prediction(user_id, match_id, innings_id):
    return SimpleNamespace(
        id=uuid4(),
        user_id=user_id,
        match_id=match_id,
        innings_id=innings_id,
        over_number=5,
        predicted_runs=12,
        predicted_wickets=1,
        actual_runs=None,
        actual_wickets=None,
        points=0,
        submitted_at=datetime.now(timezone.utc)
    )


@pytest.fixture
def authenticated_client(client):
    user = create_test_user()

    app.dependency_overrides[get_current_user] = lambda: user

    yield client, user

    app.dependency_overrides.clear()


def test_create_prediction(authenticated_client, monkeypatch):
    test_client, user = authenticated_client

    match_id = uuid4()
    innings_id = uuid4()

    prediction = create_test_prediction(
        user.id,
        match_id,
        innings_id
    )

    mock_submit = AsyncMock(return_value=prediction)

    monkeypatch.setattr(
        predictions_endpoint,
        "submit_prediction",
        mock_submit
    )

    response = test_client.post(
        "/api/v1/predictions",
        json={
            "innings_id": str(innings_id),
            "predicted_runs": 12,
            "predicted_wickets": 1
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["user_id"] == str(user.id)
    assert data["match_id"] == str(match_id)
    assert data["predicted_runs"] == 12
    assert data["predicted_wickets"] == 1

    mock_submit.assert_awaited_once()


def test_get_match_predictions(authenticated_client, monkeypatch):
    test_client, user = authenticated_client

    match_id = uuid4()
    innings_id = uuid4()

    prediction = create_test_prediction(
        user.id,
        match_id,
        innings_id
    )

    match_prediction = SimpleNamespace(
        **prediction.__dict__,
        full_name="Test User"
    )

    mock_get = AsyncMock(return_value=[match_prediction])

    monkeypatch.setattr(
        predictions_endpoint,
        "get_match_predictions",
        mock_get
    )

    response = test_client.get(
        f"/api/v1/predictions/match/{match_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["full_name"] == "Test User"
    assert data[0]["predicted_runs"] == 12

    mock_get.assert_awaited_once()


def test_get_my_predictions(authenticated_client, monkeypatch):
    test_client, user = authenticated_client

    match_id = uuid4()
    innings_id = uuid4()

    prediction = create_test_prediction(
        user.id,
        match_id,
        innings_id
    )

    mock_get = AsyncMock(return_value=[prediction])

    monkeypatch.setattr(
        predictions_endpoint,
        "get_my_match_predictions",
        mock_get
    )

    response = test_client.get(
        f"/api/v1/predictions/my/{match_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["user_id"] == str(user.id)
    assert data[0]["predicted_runs"] == 12

    mock_get.assert_awaited_once()


def test_get_match_leaderboard(authenticated_client, monkeypatch):
    test_client, user = authenticated_client

    leaderboard_entry = SimpleNamespace(
        user_id=user.id,
        full_name="Test User",
        total_points=100,
        correct_predictions=5,
        total_predictions=8,
        updated_at=datetime.now(timezone.utc)
    )

    mock_get = AsyncMock(return_value=[leaderboard_entry])

    monkeypatch.setattr(
        predictions_endpoint,
        "get_match_leaderboard",
        mock_get
    )

    match_id = uuid4()

    response = test_client.get(
        f"/api/v1/predictions/leaderboard/{match_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["full_name"] == "Test User"
    assert data[0]["total_points"] == 100
    assert data[0]["correct_predictions"] == 5

    mock_get.assert_awaited_once()


def test_prediction_rejects_invalid_runs(authenticated_client):
    test_client, user = authenticated_client

    response = test_client.post(
        "/api/v1/predictions",
        json={
            "innings_id": str(uuid4()),
            "predicted_runs": 101,
            "predicted_wickets": 1
        }
    )

    assert response.status_code == 422


def test_prediction_rejects_invalid_wickets(authenticated_client):
    test_client, user = authenticated_client

    response = test_client.post(
        "/api/v1/predictions",
        json={
            "innings_id": str(uuid4()),
            "predicted_runs": 12,
            "predicted_wickets": 11
        }
    )

    assert response.status_code == 422
