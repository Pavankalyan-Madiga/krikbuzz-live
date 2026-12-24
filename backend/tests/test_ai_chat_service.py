from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.services.ai_chat_service import (
    create_conversation,
    get_user_conversations,
    get_conversation_details,
    send_message
)


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    db.rollback = AsyncMock()
    return db


def create_result(single=None, items=None):
    result = MagicMock()
    result.scalar_one_or_none.return_value = single
    result.scalars.return_value.all.return_value = (
        items if items is not None else []
    )
    return result


def make_conversation_object(user_id=None, match_id=None):
    return SimpleNamespace(
        id=uuid4(),
        user_id=user_id or uuid4(),
        match_id=match_id,
        title="Match discussion",
        updated_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc)
    )


@pytest.mark.asyncio
async def test_create_conversation_without_match(mock_db):
    user_id = uuid4()

    result = await create_conversation(
        mock_db,
        user_id,
        None,
        "General cricket discussion"
    )

    assert result.user_id == user_id
    assert result.match_id is None
    assert result.title == "General cricket discussion"
    mock_db.execute.assert_not_awaited()
    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_conversation_with_match(mock_db):
    user_id = uuid4()
    match_id = uuid4()

    match = SimpleNamespace(id=match_id)
    mock_db.execute.return_value = create_result(single=match)

    result = await create_conversation(
        mock_db,
        user_id,
        match_id,
        "India vs Australia"
    )

    assert result.user_id == user_id
    assert result.match_id == match_id
    assert result.title == "India vs Australia"
    mock_db.execute.assert_awaited_once()
    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_conversation_match_not_found(mock_db):
    user_id = uuid4()
    match_id = uuid4()

    mock_db.execute.return_value = create_result(single=None)

    with pytest.raises(HTTPException) as exc_info:
        await create_conversation(
            mock_db,
            user_id,
            match_id,
            "Invalid match"
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Match not found"
    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_get_user_conversations(mock_db):
    user_id = uuid4()

    conversations = [
        make_conversation_object(user_id),
        make_conversation_object(user_id)
    ]

    mock_db.execute.return_value = create_result(items=conversations)

    result = await get_user_conversations(mock_db, user_id)

    assert result == conversations
    assert len(result) == 2
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_user_conversations_empty(mock_db):
    user_id = uuid4()

    mock_db.execute.return_value = create_result(items=[])

    result = await get_user_conversations(mock_db, user_id)

    assert result == []
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_conversation_details_successfully(mock_db):
    user_id = uuid4()
    conversation = make_conversation_object(user_id)

    messages = [
        SimpleNamespace(
            role="user",
            content="Who scored the runs?"
        ),
        SimpleNamespace(
            role="assistant",
            content="Virat Kohli."
        )
    ]

    mock_db.execute.side_effect = [
        create_result(single=conversation),
        create_result(items=messages)
    ]

    result = await get_conversation_details(
        mock_db,
        conversation.id,
        user_id
    )

    assert result["id"] == conversation.id
    assert result["user_id"] == user_id
    assert result["title"] == conversation.title
    assert result["messages"] == messages
    assert mock_db.execute.await_count == 2


@pytest.mark.asyncio
async def test_get_conversation_details_not_found(mock_db):
    conversation_id = uuid4()
    user_id = uuid4()

    mock_db.execute.return_value = create_result(single=None)

    with pytest.raises(HTTPException) as exc_info:
        await get_conversation_details(
            mock_db,
            conversation_id,
            user_id
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Conversation not found"
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_send_message_conversation_not_found(mock_db):
    mock_db.execute.return_value = create_result(single=None)

    with pytest.raises(HTTPException) as exc_info:
        await send_message(
            mock_db,
            uuid4(),
            uuid4(),
            "What is the current score?"
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Conversation not found"
    mock_db.add.assert_not_called()


@pytest.mark.asyncio
async def test_send_message_groq_not_configured(mock_db):
    user_id = uuid4()
    conversation = make_conversation_object(user_id)

    mock_db.execute.return_value = create_result(single=conversation)

    with patch.object(settings, "GROQ_API_KEY", ""):
        with pytest.raises(HTTPException) as exc_info:
            await send_message(
                mock_db,
                conversation.id,
                user_id,
                "What is the score?"
            )

    assert exc_info.value.status_code == 503
    assert exc_info.value.detail == "AI service is not configured"
    mock_db.add.assert_not_called()


@pytest.mark.asyncio
async def test_send_message_successfully(mock_db):
    user_id = uuid4()
    conversation = make_conversation_object(user_id, uuid4())

    history = [
        SimpleNamespace(
            role="user",
            content="Previous question"
        ),
        SimpleNamespace(
            role="assistant",
            content="Previous answer"
        ),
        SimpleNamespace(
            role="user",
            content="What is the score?"
        )
    ]

    mock_db.execute.side_effect = [
        create_result(single=conversation),
        create_result(items=history)
    ]

    response = MagicMock()
    response.choices[0].message.content = "India are 120 for 3."

    mock_create = AsyncMock(return_value=response)

    match_context = {
        "match_type": "T20",
        "home_team": "India",
        "away_team": "Australia"
    }

    with (
        patch.object(settings, "GROQ_API_KEY", "test-api-key"),
        patch.object(settings, "GROQ_MODEL", "test-model"),
        patch(
            "app.services.ai_chat_service.get_match_context",
            new=AsyncMock(return_value=match_context)
        ) as mock_context,
        patch(
            "app.services.ai_chat_service.client.chat.completions.create",
            new=mock_create
        )
    ):
        result = await send_message(
            mock_db,
            conversation.id,
            user_id,
            "What is the score?"
        )

    assert result.content == "India are 120 for 3."
    assert result.role == "assistant"
    assert result.provider == "groq"
    assert result.model_name == "test-model"

    mock_context.assert_awaited_once()
    mock_create.assert_awaited_once()
    assert mock_db.execute.await_count == 2
    assert mock_db.add.call_count == 2
    assert mock_db.commit.await_count == 2
    assert mock_db.refresh.await_count == 2


@pytest.mark.asyncio
async def test_send_message_without_match_context(mock_db):
    user_id = uuid4()
    conversation = make_conversation_object(user_id)

    mock_db.execute.side_effect = [
        create_result(single=conversation),
        create_result(items=[])
    ]

    response = MagicMock()
    response.choices[0].message.content = "I can help with cricket."

    mock_create = AsyncMock(return_value=response)

    with (
        patch.object(settings, "GROQ_API_KEY", "test-api-key"),
        patch.object(settings, "GROQ_MODEL", "test-model"),
        patch(
            "app.services.ai_chat_service.client.chat.completions.create",
            new=mock_create
        ),
        patch(
            "app.services.ai_chat_service.get_match_context",
            new=AsyncMock()
        ) as mock_context
    ):
        result = await send_message(
            mock_db,
            conversation.id,
            user_id,
            "Explain cricket"
        )

    assert result.content == "I can help with cricket."
    mock_context.assert_not_awaited()
    mock_create.assert_awaited_once()


@pytest.mark.asyncio
async def test_send_message_groq_exception(mock_db):
    user_id = uuid4()
    conversation = make_conversation_object(user_id)

    mock_db.execute.side_effect = [
        create_result(single=conversation),
        create_result(items=[])
    ]

    mock_create = AsyncMock(
        side_effect=Exception("Groq API unavailable")
    )

    with (
        patch.object(settings, "GROQ_API_KEY", "test-api-key"),
        patch(
            "app.services.ai_chat_service.client.chat.completions.create",
            new=mock_create
        )
    ):
        with pytest.raises(HTTPException) as exc_info:
            await send_message(
                mock_db,
                conversation.id,
                user_id,
                "Tell me about the match"
            )

    assert exc_info.value.status_code == 502
    assert exc_info.value.detail == (
        "Unable to generate an AI response. Please try again."
    )
    mock_db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_send_message_empty_groq_response(mock_db):
    user_id = uuid4()
    conversation = make_conversation_object(user_id)

    mock_db.execute.side_effect = [
        create_result(single=conversation),
        create_result(items=[])
    ]

    response = MagicMock()
    response.choices[0].message.content = "   "

    mock_create = AsyncMock(return_value=response)

    with (
        patch.object(settings, "GROQ_API_KEY", "test-api-key"),
        patch(
            "app.services.ai_chat_service.client.chat.completions.create",
            new=mock_create
        )
    ):
        with pytest.raises(HTTPException) as exc_info:
            await send_message(
                mock_db,
                conversation.id,
                user_id,
                "Tell me the score"
            )

    assert exc_info.value.status_code == 502
    assert exc_info.value.detail == (
        "Unable to generate an AI response. Please try again."
    )


@pytest.mark.asyncio
async def test_send_message_ai_response_save_failure(mock_db):
    user_id = uuid4()
    conversation = make_conversation_object(user_id)

    mock_db.execute.side_effect = [
        create_result(single=conversation),
        create_result(items=[])
    ]

    response = MagicMock()
    response.choices[0].message.content = "India are 100 for 2."

    mock_create = AsyncMock(return_value=response)

    mock_db.commit.side_effect = [
        None,
        Exception("Database save failed")
    ]

    with (
        patch.object(settings, "GROQ_API_KEY", "test-api-key"),
        patch(
            "app.services.ai_chat_service.client.chat.completions.create",
            new=mock_create
        )
    ):
        with pytest.raises(HTTPException) as exc_info:
            await send_message(
                mock_db,
                conversation.id,
                user_id,
                "What is the score?"
            )

    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == (
        "AI response generated but could not be saved"
    )
    mock_db.rollback.assert_awaited_once()
