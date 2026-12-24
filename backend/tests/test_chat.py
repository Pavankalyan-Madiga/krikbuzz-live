from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock

import pytest

from app.main import app
from app.core.dependencies import get_current_user
from app.api.v1.endpoints import chat as chat_endpoint


def create_test_user():
    return SimpleNamespace(
        id=uuid4(),
        full_name="Test User",
        email="test@example.com",
        role="fan",
        is_active=True
    )


def create_test_message(user_id, match_id):
    return SimpleNamespace(
        id=uuid4(),
        match_id=match_id,
        user_id=user_id,
        message="Great shot!",
        status="pending",
        created_at=datetime.now(timezone.utc)
    )


@pytest.fixture
def authenticated_client(client):
    user = create_test_user()

    app.dependency_overrides[get_current_user] = lambda: user

    yield client, user

    app.dependency_overrides.clear()


def test_send_chat_message(authenticated_client, monkeypatch):
    test_client, user = authenticated_client

    match_id = uuid4()
    chat_message = create_test_message(user.id, match_id)

    mock_send = AsyncMock(
        return_value={
            "chat_message": chat_message,
            "moderation_status": "pending",
            "moderation_reason": None,
            "provider": "groq"
        }
    )

    mock_moderation = AsyncMock()

    monkeypatch.setattr(
        chat_endpoint,
        "send_chat_message",
        mock_send
    )

    monkeypatch.setattr(
        chat_endpoint,
        "process_chat_moderation",
        mock_moderation
    )

    response = test_client.post(
        f"/api/v1/chat/{match_id}/messages",
        json={"message": "Great shot!"}
    )

    assert response.status_code == 202

    data = response.json()

    assert data["chat_message"]["message"] == "Great shot!"
    assert data["chat_message"]["user_id"] == str(user.id)
    assert data["moderation_status"] == "pending"
    assert data["provider"] == "groq"

    mock_send.assert_awaited_once()
    mock_moderation.assert_awaited_once()


def test_get_chat_history(authenticated_client, monkeypatch):
    test_client, user = authenticated_client

    match_id = uuid4()

    chat_message = create_test_message(
        user.id,
        match_id
    )

    mock_history = AsyncMock(
        return_value=[chat_message]
    )

    monkeypatch.setattr(
        chat_endpoint,
        "get_match_chat_history",
        mock_history
    )

    response = test_client.get(
        f"/api/v1/chat/{match_id}/messages"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["message"] == "Great shot!"
    assert data[0]["match_id"] == str(match_id)

    mock_history.assert_awaited_once()


def test_send_empty_chat_message(authenticated_client):
    test_client, user = authenticated_client

    match_id = uuid4()

    response = test_client.post(
        f"/api/v1/chat/{match_id}/messages",
        json={"message": ""}
    )

    assert response.status_code == 422


def test_send_chat_message_exceeding_limit(authenticated_client):
    test_client, user = authenticated_client

    match_id = uuid4()

    response = test_client.post(
        f"/api/v1/chat/{match_id}/messages",
        json={"message": "A" * 501}
    )

    assert response.status_code == 422


def test_chat_history_custom_limit(authenticated_client, monkeypatch):
    test_client, user = authenticated_client

    match_id = uuid4()

    mock_history = AsyncMock(return_value=[])

    monkeypatch.setattr(
        chat_endpoint,
        "get_match_chat_history",
        mock_history
    )

    response = test_client.get(
        f"/api/v1/chat/{match_id}/messages?limit=20"
    )

    assert response.status_code == 200
    assert response.json() == []

    mock_history.assert_awaited_once()

    call_kwargs = mock_history.await_args.kwargs

    assert call_kwargs["limit"] == 20


def test_chat_history_rejects_invalid_limit(authenticated_client):
    test_client, user = authenticated_client

    match_id = uuid4()

    response = test_client.get(
        f"/api/v1/chat/{match_id}/messages?limit=150"
    )

    assert response.status_code == 422
