import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.config import settings
from app.services.chat_moderation_service import (
    fallback_moderation,
    moderate_chat_message
)


@pytest.mark.parametrize(
    "message",
    [
        "You should kill yourself",
        "I will kill you",
        "Please send nudes"
    ]
)
def test_fallback_moderation_rejects_blocked_messages(message):
    result = fallback_moderation(message)

    assert result == {
        "moderation_status": "rejected",
        "reason": "Potentially harmful or abusive content.",
        "provider": "fallback"
    }


@pytest.mark.parametrize(
    "message",
    [
        "Great match!",
        "India played very well today.",
        "That was a funny cricket moment."
    ]
)
def test_fallback_moderation_approves_safe_messages(message):
    result = fallback_moderation(message)

    assert result == {
        "moderation_status": "approved",
        "reason": None,
        "provider": "fallback"
    }


def test_fallback_moderation_is_case_insensitive():
    result = fallback_moderation("KILL YOURSELF")

    assert result["moderation_status"] == "rejected"
    assert result["provider"] == "fallback"


@pytest.mark.asyncio
async def test_moderate_chat_message_without_groq_key():
    message = "India played a fantastic match."

    with patch.object(settings, "GROQ_API_KEY", ""):
        result = await moderate_chat_message(message)

    assert result == {
        "moderation_status": "approved",
        "reason": None,
        "provider": "fallback"
    }


@pytest.mark.asyncio
async def test_moderate_chat_message_groq_approves():
    message = "What a fantastic six!"

    response = MagicMock()
    response.choices[0].message.content = json.dumps({
        "moderation_status": "approved",
        "reason": None
    })

    mock_create = AsyncMock(return_value=response)

    with (
        patch.object(settings, "GROQ_API_KEY", "test-api-key"),
        patch.object(settings, "GROQ_MODEL", "test-model"),
        patch(
            "app.services.chat_moderation_service.client.chat.completions.create",
            new=mock_create
        )
    ):
        result = await moderate_chat_message(message)

    assert result == {
        "moderation_status": "approved",
        "reason": None,
        "provider": "groq"
    }

    mock_create.assert_awaited_once()

    call_kwargs = mock_create.await_args.kwargs

    assert call_kwargs["model"] == "test-model"
    assert call_kwargs["temperature"] == 0
    assert call_kwargs["max_completion_tokens"] == 100
    assert call_kwargs["messages"][0]["role"] == "system"
    assert call_kwargs["messages"][1]["role"] == "user"
    assert json.dumps(message) in call_kwargs["messages"][1]["content"]


@pytest.mark.asyncio
async def test_moderate_chat_message_groq_rejects():
    message = "I will hurt you."

    response = MagicMock()
    response.choices[0].message.content = json.dumps({
        "moderation_status": "rejected",
        "reason": "Threatening language"
    })

    mock_create = AsyncMock(return_value=response)

    with (
        patch.object(settings, "GROQ_API_KEY", "test-api-key"),
        patch(
            "app.services.chat_moderation_service.client.chat.completions.create",
            new=mock_create
        )
    ):
        result = await moderate_chat_message(message)

    assert result == {
        "moderation_status": "rejected",
        "reason": "Threatening language",
        "provider": "groq"
    }


@pytest.mark.asyncio
async def test_moderate_chat_message_empty_groq_response():
    response = MagicMock()
    response.choices[0].message.content = None

    mock_create = AsyncMock(return_value=response)

    message = "Hello cricket fans"

    with (
        patch.object(settings, "GROQ_API_KEY", "test-api-key"),
        patch(
            "app.services.chat_moderation_service.client.chat.completions.create",
            new=mock_create
        )
    ):
        result = await moderate_chat_message(message)

    assert result == {
        "moderation_status": "approved",
        "reason": None,
        "provider": "fallback"
    }


@pytest.mark.asyncio
async def test_moderate_chat_message_invalid_json():
    response = MagicMock()
    response.choices[0].message.content = "This is not valid JSON"

    mock_create = AsyncMock(return_value=response)

    message = "India won the match"

    with (
        patch.object(settings, "GROQ_API_KEY", "test-api-key"),
        patch(
            "app.services.chat_moderation_service.client.chat.completions.create",
            new=mock_create
        )
    ):
        result = await moderate_chat_message(message)

    assert result == {
        "moderation_status": "approved",
        "reason": None,
        "provider": "fallback"
    }


@pytest.mark.asyncio
async def test_moderate_chat_message_invalid_status():
    response = MagicMock()
    response.choices[0].message.content = json.dumps({
        "moderation_status": "blocked",
        "reason": "Invalid status"
    })

    mock_create = AsyncMock(return_value=response)

    message = "Good cricket discussion"

    with (
        patch.object(settings, "GROQ_API_KEY", "test-api-key"),
        patch(
            "app.services.chat_moderation_service.client.chat.completions.create",
            new=mock_create
        )
    ):
        result = await moderate_chat_message(message)

    assert result == {
        "moderation_status": "approved",
        "reason": None,
        "provider": "fallback"
    }


@pytest.mark.asyncio
async def test_moderate_chat_message_groq_exception():
    mock_create = AsyncMock(
        side_effect=Exception("Groq API unavailable")
    )

    message = "You should kill yourself"

    with (
        patch.object(settings, "GROQ_API_KEY", "test-api-key"),
        patch(
            "app.services.chat_moderation_service.client.chat.completions.create",
            new=mock_create
        )
    ):
        result = await moderate_chat_message(message)

    assert result == {
        "moderation_status": "rejected",
        "reason": "Potentially harmful or abusive content.",
        "provider": "fallback"
    }

    mock_create.assert_awaited_once()
