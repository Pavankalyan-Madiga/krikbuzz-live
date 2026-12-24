import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import WebSocket

from app.services.websocket_manager import ConnectionManager


@pytest.fixture
def manager():
    return ConnectionManager()


def make_websocket():
    websocket = MagicMock(spec=WebSocket)
    websocket.send_json = AsyncMock()
    return websocket


async def register(manager, websocket, match_id, last_sequence=0):
    lock = manager.get_match_lock(match_id)

    async with lock:
        await manager.register_locked(
            websocket,
            match_id,
            last_sequence
        )


@pytest.mark.asyncio
async def test_get_match_lock_returns_same_lock(manager):
    first_lock = manager.get_match_lock("match-1")
    second_lock = manager.get_match_lock("match-1")

    assert first_lock is second_lock


@pytest.mark.asyncio
async def test_get_broadcast_lock_returns_same_lock(manager):
    first_lock = manager.get_broadcast_lock("match-1")
    second_lock = manager.get_broadcast_lock("match-1")

    assert first_lock is second_lock


@pytest.mark.asyncio
async def test_register_websocket_connection(manager):
    websocket = make_websocket()

    await register(manager, websocket, "match-1", 5)

    assert websocket in manager.active_connections["match-1"]
    assert manager.active_connections["match-1"][websocket] == 5


@pytest.mark.asyncio
async def test_register_multiple_websocket_connections(manager):
    websocket_one = make_websocket()
    websocket_two = make_websocket()

    await register(manager, websocket_one, "match-1", 0)
    await register(manager, websocket_two, "match-1", 3)

    assert await manager.get_connection_count("match-1") == 2


@pytest.mark.asyncio
async def test_disconnect_websocket(manager):
    websocket = make_websocket()

    await register(manager, websocket, "match-1", 0)
    await manager.disconnect(websocket, "match-1")

    assert await manager.get_connection_count("match-1") == 0
    assert "match-1" not in manager.active_connections


@pytest.mark.asyncio
async def test_disconnect_unknown_match(manager):
    websocket = make_websocket()

    await manager.disconnect(websocket, "unknown-match")

    assert "unknown-match" not in manager.active_connections


@pytest.mark.asyncio
async def test_disconnect_one_of_multiple_connections(manager):
    websocket_one = make_websocket()
    websocket_two = make_websocket()

    await register(manager, websocket_one, "match-1")
    await register(manager, websocket_two, "match-1")

    await manager.disconnect(websocket_one, "match-1")

    assert await manager.get_connection_count("match-1") == 1
    assert websocket_two in manager.active_connections["match-1"]


@pytest.mark.asyncio
async def test_send_to_connection_successfully(manager):
    websocket = make_websocket()
    message = {"event_type": "delivery_recorded"}

    result = await manager._send_to_connection(
        websocket,
        message
    )

    assert result is True
    websocket.send_json.assert_awaited_once_with(message)


@pytest.mark.asyncio
async def test_send_to_connection_failure(manager):
    websocket = make_websocket()
    websocket.send_json.side_effect = RuntimeError("Connection failed")

    with patch(
        "app.services.websocket_manager.logger.warning"
    ) as warning_mock:

        result = await manager._send_to_connection(
            websocket,
            {"event_type": "delivery_recorded"}
        )

    assert result is False
    warning_mock.assert_called_once()


@pytest.mark.asyncio
async def test_broadcast_with_no_connections(manager):
    await manager.broadcast(
        "match-1",
        {
            "sequence_number": 1,
            "event_type": "delivery_recorded"
        }
    )

    assert await manager.get_connection_count("match-1") == 0


@pytest.mark.asyncio
async def test_broadcast_successfully(manager):
    websocket_one = make_websocket()
    websocket_two = make_websocket()

    await register(manager, websocket_one, "match-1", 0)
    await register(manager, websocket_two, "match-1", 0)

    message = {
        "sequence_number": 1,
        "event_type": "delivery_recorded"
    }

    await manager.broadcast("match-1", message)

    websocket_one.send_json.assert_awaited_once_with(message)
    websocket_two.send_json.assert_awaited_once_with(message)

    assert manager.active_connections["match-1"][websocket_one] == 1
    assert manager.active_connections["match-1"][websocket_two] == 1


@pytest.mark.asyncio
async def test_broadcast_skips_old_sequence(manager):
    websocket = make_websocket()

    await register(manager, websocket, "match-1", 5)

    await manager.broadcast(
        "match-1",
        {
            "sequence_number": 4,
            "event_type": "delivery_recorded"
        }
    )

    websocket.send_json.assert_not_awaited()
    assert manager.active_connections["match-1"][websocket] == 5


@pytest.mark.asyncio
async def test_broadcast_skips_equal_sequence(manager):
    websocket = make_websocket()

    await register(manager, websocket, "match-1", 5)

    await manager.broadcast(
        "match-1",
        {
            "sequence_number": 5,
            "event_type": "delivery_recorded"
        }
    )

    websocket.send_json.assert_not_awaited()


@pytest.mark.asyncio
async def test_broadcast_message_without_sequence_number(manager):
    websocket = make_websocket()

    await register(manager, websocket, "match-1", 5)

    message = {
        "event_type": "chat_message",
        "payload": {"message": "Great match!"}
    }

    await manager.broadcast("match-1", message)

    websocket.send_json.assert_awaited_once_with(message)
    assert manager.active_connections["match-1"][websocket] == 5


@pytest.mark.asyncio
async def test_broadcast_removes_failed_connection(manager):
    websocket_one = make_websocket()
    websocket_two = make_websocket()

    websocket_two.send_json.side_effect = RuntimeError(
        "Connection failed"
    )

    await register(manager, websocket_one, "match-1", 0)
    await register(manager, websocket_two, "match-1", 0)

    await manager.broadcast(
        "match-1",
        {
            "sequence_number": 1,
            "event_type": "delivery_recorded"
        }
    )

    assert websocket_one in manager.active_connections["match-1"]
    assert websocket_two not in manager.active_connections["match-1"]


@pytest.mark.asyncio
async def test_broadcast_removes_all_failed_connections(manager):
    websocket_one = make_websocket()
    websocket_two = make_websocket()

    websocket_one.send_json.side_effect = RuntimeError("Failed")
    websocket_two.send_json.side_effect = RuntimeError("Failed")

    await register(manager, websocket_one, "match-1", 0)
    await register(manager, websocket_two, "match-1", 0)

    await manager.broadcast(
        "match-1",
        {
            "sequence_number": 1,
            "event_type": "delivery_recorded"
        }
    )

    assert "match-1" not in manager.active_connections


@pytest.mark.asyncio
async def test_broadcast_handles_unexpected_send_exception(manager):
    websocket = make_websocket()

    await register(manager, websocket, "match-1", 0)

    async def raise_error(websocket, message):
        raise RuntimeError("Unexpected send error")

    with patch.object(
        manager,
        "_send_to_connection",
        side_effect=raise_error
    ):
        await manager.broadcast(
            "match-1",
            {
                "sequence_number": 1,
                "event_type": "delivery_recorded"
            }
        )

    assert "match-1" not in manager.active_connections


@pytest.mark.asyncio
async def test_broadcast_does_not_update_disconnected_connection(manager):
    websocket = make_websocket()

    await register(manager, websocket, "match-1", 0)

    send_started = asyncio.Event()
    allow_send_to_finish = asyncio.Event()

    async def delayed_send(message):
        send_started.set()
        await allow_send_to_finish.wait()

    websocket.send_json.side_effect = delayed_send

    broadcast_task = asyncio.create_task(
        manager.broadcast(
            "match-1",
            {
                "sequence_number": 1,
                "event_type": "delivery_recorded"
            }
        )
    )

    await asyncio.wait_for(send_started.wait(), timeout=1)

    await manager.disconnect(websocket, "match-1")

    allow_send_to_finish.set()
    await broadcast_task

    assert "match-1" not in manager.active_connections


@pytest.mark.asyncio
async def test_get_connection_count(manager):
    websocket_one = make_websocket()
    websocket_two = make_websocket()

    await register(manager, websocket_one, "match-1")
    await register(manager, websocket_two, "match-1")

    count = await manager.get_connection_count("match-1")

    assert count == 2


@pytest.mark.asyncio
async def test_get_connection_count_for_empty_match(manager):
    count = await manager.get_connection_count("match-1")

    assert count == 0


@pytest.mark.asyncio
async def test_broadcast_skips_connection_disconnected_during_send(manager):
    websocket_one = make_websocket()
    websocket_two = make_websocket()

    await register(manager, websocket_one, "match-1", 0)
    await register(manager, websocket_two, "match-1", 0)

    send_started = asyncio.Event()
    allow_send_to_finish = asyncio.Event()

    async def delayed_send(message):
        send_started.set()
        await allow_send_to_finish.wait()

    websocket_one.send_json.side_effect = delayed_send

    broadcast_task = asyncio.create_task(
        manager.broadcast(
            "match-1",
            {
                "sequence_number": 1,
                "event_type": "delivery_recorded"
            }
        )
    )

    await asyncio.wait_for(send_started.wait(), timeout=1)

    await manager.disconnect(websocket_one, "match-1")

    allow_send_to_finish.set()

    await broadcast_task

    assert websocket_one not in manager.active_connections["match-1"]
    assert websocket_two in manager.active_connections["match-1"]
    assert manager.active_connections["match-1"][websocket_two] == 1
