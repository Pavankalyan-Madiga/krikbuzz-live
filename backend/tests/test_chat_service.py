import logging
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from app.services.chat_service import (
    send_chat_message,
    process_chat_moderation,
    get_match_chat_history
)


def make_result(single=None, items=None, scalar=None):
    result = MagicMock()
    result.scalar_one_or_none.return_value = single
    result.scalar_one.return_value = scalar
    result.scalars.return_value.all.return_value = (
        items if items is not None else []
    )
    return result


def make_chat_message(
    match_id=None,
    user_id=None,
    status="pending",
    message="Hello cricket fans"
):
    return SimpleNamespace(
        id=uuid4(),
        match_id=match_id or uuid4(),
        user_id=user_id or uuid4(),
        status=status,
        message=message,
        created_at=datetime.now(timezone.utc)
    )


def make_session():
    session = MagicMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.rollback = AsyncMock()
    session.add = MagicMock()

    async def refresh_object(obj):
        if not hasattr(obj, "created_at") or obj.created_at is None:
            obj.created_at = datetime.now(timezone.utc)

    session.refresh.side_effect = refresh_object

    context_manager = MagicMock()
    context_manager.__aenter__ = AsyncMock(return_value=session)
    context_manager.__aexit__ = AsyncMock(return_value=None)

    return session, context_manager


@pytest.mark.asyncio
async def test_send_chat_message_successfully():
    match_id = uuid4()
    user_id = uuid4()

    db = MagicMock()
    db.execute = AsyncMock(
        return_value=make_result(single=match_id)
    )
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    db.rollback = AsyncMock()
    db.add = MagicMock()

    result = await send_chat_message(
        db,
        match_id,
        user_id,
        "  Hello cricket fans  "
    )

    assert result["moderation_status"] == "pending"
    assert result["moderation_reason"] is None
    assert result["provider"] == "pending"

    chat_message = result["chat_message"]

    assert chat_message.match_id == match_id
    assert chat_message.user_id == user_id
    assert chat_message.message == "Hello cricket fans"
    assert chat_message.status == "pending"

    db.add.assert_called_once_with(chat_message)
    db.commit.assert_awaited_once()
    db.refresh.assert_awaited_once_with(chat_message)


@pytest.mark.asyncio
async def test_send_chat_message_match_not_found():
    db = MagicMock()
    db.execute = AsyncMock(
        return_value=make_result(single=None)
    )
    db.add = MagicMock()

    with pytest.raises(HTTPException) as exc_info:
        await send_chat_message(
            db,
            uuid4(),
            uuid4(),
            "Hello"
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Match not found"
    db.add.assert_not_called()


@pytest.mark.asyncio
async def test_send_chat_message_database_failure():
    db = MagicMock()
    db.execute = AsyncMock(
        return_value=make_result(single=uuid4())
    )
    db.commit = AsyncMock(
        side_effect=Exception("Database error")
    )
    db.rollback = AsyncMock()
    db.refresh = AsyncMock()
    db.add = MagicMock()

    with pytest.raises(Exception, match="Database error"):
        await send_chat_message(
            db,
            uuid4(),
            uuid4(),
            "Hello"
        )

    db.rollback.assert_awaited_once()
    db.refresh.assert_not_awaited()


@pytest.mark.asyncio
async def test_process_chat_moderation_approved_message():
    message = make_chat_message()
    user = SimpleNamespace(
        id=message.user_id,
        full_name="Pavan"
    )
    match = SimpleNamespace(id=message.match_id)

    db, context_manager = make_session()

    db.execute.side_effect = [
        make_result(single=message),
        make_result(single=user),
        make_result(single=match),
        make_result(scalar=5)
    ]

    with (
        patch(
            "app.services.chat_service.AsyncSessionLocal",
            return_value=context_manager
        ),
        patch(
            "app.services.chat_service.moderate_chat_message",
            new=AsyncMock(return_value={
                "moderation_status": "approved",
                "reason": None,
                "provider": "groq"
            })
        ) as mock_moderation,
        patch(
            "app.services.chat_service.manager.broadcast",
            new=AsyncMock()
        ) as mock_broadcast
    ):
        await process_chat_moderation(
            str(message.id),
            str(message.match_id)
        )

    assert message.status == "visible"
    assert db.add.call_count == 2
    db.commit.assert_awaited_once()
    db.refresh.assert_awaited_once()

    mock_moderation.assert_awaited_once_with(message.message)
    mock_broadcast.assert_awaited_once()

    broadcast_args = mock_broadcast.await_args.args

    assert broadcast_args[0] == str(message.match_id)
    assert broadcast_args[1]["sequence_number"] == 6
    assert broadcast_args[1]["event_type"] == "chat_message"
    assert broadcast_args[1]["payload"]["username"] == "Pavan"
    assert broadcast_args[1]["payload"]["message"] == message.message


@pytest.mark.asyncio
async def test_process_chat_moderation_rejected_message():
    message = make_chat_message()
    user = SimpleNamespace(
        id=message.user_id,
        full_name="Pavan"
    )
    match = SimpleNamespace(id=message.match_id)

    db, context_manager = make_session()

    db.execute.side_effect = [
        make_result(single=message),
        make_result(single=user),
        make_result(single=match),
        make_result(scalar=None)
    ]

    with (
        patch(
            "app.services.chat_service.AsyncSessionLocal",
            return_value=context_manager
        ),
        patch(
            "app.services.chat_service.moderate_chat_message",
            new=AsyncMock(return_value={
                "moderation_status": "rejected",
                "reason": "Abusive content",
                "provider": "groq"
            })
        ),
        patch(
            "app.services.chat_service.manager.broadcast",
            new=AsyncMock()
        ) as mock_broadcast
    ):
        await process_chat_moderation(
            str(message.id),
            str(message.match_id)
        )

    assert message.status == "hidden"
    assert db.add.call_count == 2
    db.commit.assert_awaited_once()

    mock_broadcast.assert_awaited_once()

    event = db.add.call_args_list[1].args[0]

    assert event.sequence_number == 1
    assert event.event_type == "chat_moderation_result"
    assert event.payload["status"] == "hidden"
    assert event.payload["reason"] == "Abusive content"


@pytest.mark.asyncio
async def test_process_chat_moderation_message_not_found():
    message_id = uuid4()
    match_id = uuid4()

    db, context_manager = make_session()
    db.execute.return_value = make_result(single=None)

    with (
        patch(
            "app.services.chat_service.AsyncSessionLocal",
            return_value=context_manager
        ),
        patch(
            "app.services.chat_service.manager.broadcast",
            new=AsyncMock()
        ) as mock_broadcast
    ):
        await process_chat_moderation(
            str(message_id),
            str(match_id)
        )

    db.commit.assert_not_awaited()
    db.add.assert_not_called()
    mock_broadcast.assert_not_awaited()


@pytest.mark.asyncio
async def test_process_chat_moderation_non_pending_message():
    message = make_chat_message(status="visible")

    db, context_manager = make_session()
    db.execute.return_value = make_result(single=message)

    with (
        patch(
            "app.services.chat_service.AsyncSessionLocal",
            return_value=context_manager
        ),
        patch(
            "app.services.chat_service.moderate_chat_message",
            new=AsyncMock()
        ) as mock_moderation,
        patch(
            "app.services.chat_service.manager.broadcast",
            new=AsyncMock()
        ) as mock_broadcast
    ):
        await process_chat_moderation(
            str(message.id),
            str(message.match_id)
        )

    mock_moderation.assert_not_awaited()
    mock_broadcast.assert_not_awaited()
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_process_chat_moderation_user_not_found():
    message = make_chat_message()

    db, context_manager = make_session()
    db.execute.side_effect = [
        make_result(single=message),
        make_result(single=None)
    ]

    with (
        patch(
            "app.services.chat_service.AsyncSessionLocal",
            return_value=context_manager
        ),
        patch(
            "app.services.chat_service.moderate_chat_message",
            new=AsyncMock()
        ) as mock_moderation,
        patch(
            "app.services.chat_service.manager.broadcast",
            new=AsyncMock()
        ) as mock_broadcast
    ):
        await process_chat_moderation(
            str(message.id),
            str(message.match_id)
        )

    mock_moderation.assert_not_awaited()
    mock_broadcast.assert_not_awaited()
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_process_chat_moderation_match_not_found_hides_message():
    message = make_chat_message()

    retry_message = make_chat_message(
        match_id=message.match_id,
        user_id=message.user_id,
        status="pending",
        message=message.message
    )
    retry_message.id = message.id

    first_db, first_context = make_session()
    second_db, second_context = make_session()

    first_db.execute.side_effect = [
        make_result(single=message),
        make_result(single=SimpleNamespace(
            id=message.user_id,
            full_name="Pavan"
        )),
        make_result(single=None)
    ]

    second_db.execute.return_value = make_result(
        single=retry_message
    )

    with (
        patch(
            "app.services.chat_service.AsyncSessionLocal",
            side_effect=[first_context, second_context]
        ),
        patch(
            "app.services.chat_service.moderate_chat_message",
            new=AsyncMock(return_value={
                "moderation_status": "approved",
                "reason": None,
                "provider": "groq"
            })
        ),
        patch(
            "app.services.chat_service.manager.broadcast",
            new=AsyncMock()
        ) as mock_broadcast
    ):
        await process_chat_moderation(
            str(message.id),
            str(message.match_id)
        )

    assert retry_message.status == "hidden"
    second_db.commit.assert_awaited_once()
    mock_broadcast.assert_not_awaited()


@pytest.mark.asyncio
async def test_process_chat_moderation_failure_hides_pending_message():
    message = make_chat_message()

    first_db, first_context = make_session()
    second_db, second_context = make_session()

    first_db.execute.return_value = make_result(single=message)
    second_db.execute.return_value = make_result(single=message)

    with (
        patch(
            "app.services.chat_service.AsyncSessionLocal",
            side_effect=[first_context, second_context]
        ),
        patch(
            "app.services.chat_service.moderate_chat_message",
            new=AsyncMock(
                side_effect=Exception("Moderation failed")
            )
        ),
        patch(
            "app.services.chat_service.manager.broadcast",
            new=AsyncMock()
        ) as mock_broadcast
    ):
        await process_chat_moderation(
            str(message.id),
            str(message.match_id)
        )

    assert message.status == "hidden"
    second_db.commit.assert_awaited_once()
    mock_broadcast.assert_not_awaited()


@pytest.mark.asyncio
async def test_process_chat_moderation_fallback_does_not_update_non_pending():
    message = make_chat_message(status="visible")

    first_db, first_context = make_session()
    second_db, second_context = make_session()

    first_db.execute.return_value = make_result(single=message)
    second_db.execute.return_value = make_result(single=message)

    with (
        patch(
            "app.services.chat_service.AsyncSessionLocal",
            side_effect=[first_context, second_context]
        ),
        patch(
            "app.services.chat_service.moderate_chat_message",
            new=AsyncMock(
                side_effect=Exception("Moderation failed")
            )
        ),
        patch(
            "app.services.chat_service.manager.broadcast",
            new=AsyncMock()
        )
    ):
        await process_chat_moderation(
            str(message.id),
            str(message.match_id)
        )

    assert message.status == "visible"
    second_db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_process_chat_moderation_invalid_uuid():
    with (
        patch(
            "app.services.chat_service.AsyncSessionLocal"
        ) as mock_session,
        patch(
            "app.services.chat_service.logger.exception"
        ) as mock_logger,
        patch(
            "app.services.chat_service.manager.broadcast",
            new=AsyncMock()
        ) as mock_broadcast
    ):
        await process_chat_moderation(
            "invalid-message-id",
            str(uuid4())
        )

    assert mock_session.call_count == 2
    mock_logger.assert_called()
    mock_broadcast.assert_not_awaited()


@pytest.mark.asyncio
async def test_get_match_chat_history_successfully():
    match_id = uuid4()

    messages = [
        make_chat_message(match_id, status="visible"),
        make_chat_message(match_id, status="visible")
    ]

    db = MagicMock()
    db.execute = AsyncMock(side_effect=[
        make_result(single=match_id),
        make_result(items=list(reversed(messages)))
    ])

    result = await get_match_chat_history(
        db,
        match_id,
        limit=20
    )

    assert result == messages
    assert len(result) == 2
    assert db.execute.await_count == 2


@pytest.mark.asyncio
async def test_get_match_chat_history_empty():
    match_id = uuid4()

    db = MagicMock()
    db.execute = AsyncMock(side_effect=[
        make_result(single=match_id),
        make_result(items=[])
    ])

    result = await get_match_chat_history(db, match_id)

    assert result == []
    assert db.execute.await_count == 2


@pytest.mark.asyncio
async def test_get_match_chat_history_match_not_found():
    db = MagicMock()
    db.execute = AsyncMock(
        return_value=make_result(single=None)
    )

    with pytest.raises(HTTPException) as exc_info:
        await get_match_chat_history(db, uuid4())

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Match not found"
    db.execute.assert_awaited_once()
