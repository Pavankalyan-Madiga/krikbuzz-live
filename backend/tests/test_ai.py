from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock

import pytest

from app.main import app
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.api.v1.endpoints import ai_chat, ai_commentary


def create_test_user():
    return SimpleNamespace(
        id=uuid4(),
        full_name="Test User",
        email="test@example.com",
        role="fan",
        is_active=True
    )


def create_test_conversation(user_id, match_id=None):
    now = datetime.now(timezone.utc)

    return SimpleNamespace(
        id=uuid4(),
        user_id=user_id,
        match_id=match_id,
        title="India vs Australia Discussion",
        created_at=now,
        updated_at=now
    )


def create_test_ai_message(conversation_id):
    return SimpleNamespace(
        id=uuid4(),
        conversation_id=conversation_id,
        role="assistant",
        content="India needs 45 runs from 30 balls.",
        provider="groq",
        model_name="openai/gpt-oss-120b",
        created_at=datetime.now(timezone.utc)
    )


@pytest.fixture
def authenticated_ai_client(client):
    user = create_test_user()
    db = AsyncMock()

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: db

    yield client, user, db

    app.dependency_overrides.clear()


# AI COMMENTARY TESTS

def test_get_match_commentary(authenticated_ai_client):
    test_client, user, db = authenticated_ai_client

    match_id = uuid4()

    older_commentary = SimpleNamespace(
        id=uuid4(),
        match_id=match_id,
        delivery_id=uuid4(),
        commentary_text="The bowler starts the over.",
        provider="groq",
        model_name="openai/gpt-oss-120b",
        created_at=datetime(2026, 12, 24, 10, 0, tzinfo=timezone.utc)
    )

    newer_commentary = SimpleNamespace(
        id=uuid4(),
        match_id=match_id,
        delivery_id=uuid4(),
        commentary_text="A beautiful boundary!",
        provider="groq",
        model_name="openai/gpt-oss-120b",
        created_at=datetime(2026, 12, 24, 10, 1, tzinfo=timezone.utc)
    )

    # Database query returns newest first.
    query_result = SimpleNamespace(
        scalars=lambda: SimpleNamespace(
            all=lambda: [newer_commentary, older_commentary]
        )
    )

    db.execute.return_value = query_result

    response = test_client.get(
        f"/api/v1/ai-commentary/matches/{match_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2

    # Endpoint should return oldest to newest.
    assert data[0]["commentary_text"] == "The bowler starts the over."
    assert data[1]["commentary_text"] == "A beautiful boundary!"

    db.execute.assert_awaited_once()


def test_commentary_rejects_invalid_limit(authenticated_ai_client):
    test_client, user, db = authenticated_ai_client

    response = test_client.get(
        f"/api/v1/ai-commentary/matches/{uuid4()}?limit=250"
    )

    assert response.status_code == 422


# AI CONVERSATION TESTS

def test_create_ai_conversation(authenticated_ai_client, monkeypatch):
    test_client, user, db = authenticated_ai_client

    match_id = uuid4()

    conversation = create_test_conversation(
        user.id,
        match_id
    )

    mock_create = AsyncMock(return_value=conversation)

    monkeypatch.setattr(
        ai_chat,
        "create_conversation",
        mock_create
    )

    response = test_client.post(
        "/api/v1/ai-chat/conversations",
        json={
            "match_id": str(match_id),
            "title": "India vs Australia Discussion"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["user_id"] == str(user.id)
    assert data["match_id"] == str(match_id)
    assert data["title"] == "India vs Australia Discussion"

    mock_create.assert_awaited_once()


def test_list_ai_conversations(authenticated_ai_client, monkeypatch):
    test_client, user, db = authenticated_ai_client

    conversation = create_test_conversation(user.id)

    mock_list = AsyncMock(
        return_value=[conversation]
    )

    monkeypatch.setattr(
        ai_chat,
        "get_user_conversations",
        mock_list
    )

    response = test_client.get(
        "/api/v1/ai-chat/conversations"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["user_id"] == str(user.id)
    assert data[0]["title"] == "India vs Australia Discussion"

    mock_list.assert_awaited_once()


def test_get_ai_conversation_details(
    authenticated_ai_client,
    monkeypatch
):
    test_client, user, db = authenticated_ai_client

    conversation = create_test_conversation(user.id)

    ai_message = create_test_ai_message(conversation.id)

    conversation.messages = [ai_message]

    mock_details = AsyncMock(
        return_value=conversation
    )

    monkeypatch.setattr(
        ai_chat,
        "get_conversation_details",
        mock_details
    )

    response = test_client.get(
        f"/api/v1/ai-chat/conversations/{conversation.id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == str(conversation.id)
    assert len(data["messages"]) == 1
    assert data["messages"][0]["role"] == "assistant"
    assert data["messages"][0]["provider"] == "groq"

    mock_details.assert_awaited_once()


def test_send_ai_message(authenticated_ai_client, monkeypatch):
    test_client, user, db = authenticated_ai_client

    conversation_id = uuid4()

    ai_message = create_test_ai_message(conversation_id)

    mock_send = AsyncMock(
        return_value=ai_message
    )

    monkeypatch.setattr(
        ai_chat,
        "send_message",
        mock_send
    )

    response = test_client.post(
        f"/api/v1/ai-chat/conversations/{conversation_id}/messages",
        json={
            "content": "What is India's current required run rate?"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["conversation_id"] == str(conversation_id)
    assert data["role"] == "assistant"
    assert data["provider"] == "groq"
    assert data["content"] == "India needs 45 runs from 30 balls."

    mock_send.assert_awaited_once()


def test_ai_message_rejects_empty_content(authenticated_ai_client):
    test_client, user, db = authenticated_ai_client

    response = test_client.post(
        f"/api/v1/ai-chat/conversations/{uuid4()}/messages",
        json={"content": ""}
    )

    assert response.status_code == 422


def test_ai_message_rejects_excessive_content(authenticated_ai_client):
    test_client, user, db = authenticated_ai_client

    response = test_client.post(
        f"/api/v1/ai-chat/conversations/{uuid4()}/messages",
        json={"content": "A" * 2001}
    )

    assert response.status_code == 422
