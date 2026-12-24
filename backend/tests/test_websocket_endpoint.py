import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import WebSocketDisconnect
from jose import JWTError

from app.api.v1.endpoints import websocket


class FakeDatabase:
    def __init__(self, results):
        self.results = results
        self.execute = AsyncMock(side_effect=results)

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return False


class FakeWebSocket:
    def __init__(self, receive_error=None):
        self.accept = AsyncMock()
        self.close = AsyncMock()
        self.send_json = AsyncMock()
        self.receive_text = AsyncMock(
            side_effect=receive_error or WebSocketDisconnect()
        )


class FakeManager:
    def __init__(self):
        self.lock = asyncio.Lock()
        self.register_locked = AsyncMock()
        self.disconnect = AsyncMock()

    def get_match_lock(self, match_id):
        return self.lock


def make_result(value=None, items=None):
    result = MagicMock()
    result.scalar_one_or_none.return_value = value
    result.scalars.return_value.all.return_value = items or []
    return result


def make_user(active=True):
    return SimpleNamespace(
        id=uuid4(),
        is_active=active
    )


def make_match():
    return SimpleNamespace(id=uuid4())


def make_event(sequence):
    return SimpleNamespace(
        sequence_number=sequence,
        event_type="delivery_recorded",
        payload={"runs": 4},
        created_at=datetime.now(timezone.utc)
    )


def make_database_context(user=None, match=None):
    return FakeDatabase([
        make_result(user),
        make_result(match)
    ])


@pytest.mark.asyncio
async def test_ws_debug():
    with patch("builtins.print") as print_mock:
        websocket.ws_debug("test message")

    print_mock.assert_called_once_with(
        "[WS DEBUG] test message",
        flush=True
    )


@pytest.mark.asyncio
async def test_fetch_events_successfully():
    match_id = uuid4()
    events = [make_event(1), make_event(2)]

    db = FakeDatabase([
        make_result(items=events)
    ])

    with patch(
        "app.api.v1.endpoints.websocket.AsyncSessionLocal",
        return_value=db
    ):
        result = await websocket.fetch_events(match_id, 0)

    assert result == events
    db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_fetch_events_empty_result():
    db = FakeDatabase([
        make_result(items=[])
    ])

    with patch(
        "app.api.v1.endpoints.websocket.AsyncSessionLocal",
        return_value=db
    ):
        result = await websocket.fetch_events(uuid4(), 10)

    assert result == []


@pytest.mark.asyncio
async def test_send_events_successfully():
    ws = FakeWebSocket()
    events = [make_event(1), make_event(2)]

    result = await websocket.send_events(
        ws,
        events,
        0
    )

    assert result == 2
    assert ws.send_json.await_count == 2

    messages = [
        call.args[0]
        for call in ws.send_json.await_args_list
    ]

    assert messages[0]["sequence_number"] == 1
    assert messages[1]["sequence_number"] == 2
    assert messages[0]["event_type"] == "delivery_recorded"
    assert messages[0]["payload"] == {"runs": 4}
    assert "created_at" in messages[0]


@pytest.mark.asyncio
async def test_send_events_empty_list():
    ws = FakeWebSocket()

    result = await websocket.send_events(
        ws,
        [],
        5
    )

    assert result == 5
    ws.send_json.assert_not_awaited()


@pytest.mark.asyncio
async def test_match_websocket_invalid_jwt():
    ws = FakeWebSocket()

    with patch(
        "app.api.v1.endpoints.websocket.decode_access_token",
        side_effect=JWTError()
    ):
        await websocket.match_websocket(
            ws,
            uuid4(),
            "invalid-token"
        )

    ws.accept.assert_awaited_once()
    ws.close.assert_awaited_once_with(
        code=1008,
        reason="Invalid or expired token"
    )


@pytest.mark.asyncio
async def test_match_websocket_missing_user_id():
    ws = FakeWebSocket()

    with patch(
        "app.api.v1.endpoints.websocket.decode_access_token",
        return_value={}
    ):
        await websocket.match_websocket(
            ws,
            uuid4(),
            "token"
        )

    ws.close.assert_awaited_once_with(
        code=1008,
        reason="Invalid or expired token"
    )


@pytest.mark.asyncio
async def test_match_websocket_invalid_user_uuid():
    ws = FakeWebSocket()

    with patch(
        "app.api.v1.endpoints.websocket.decode_access_token",
        return_value={"sub": "invalid-uuid"}
    ):
        await websocket.match_websocket(
            ws,
            uuid4(),
            "token"
        )

    ws.close.assert_awaited_once_with(
        code=1008,
        reason="Invalid or expired token"
    )


@pytest.mark.asyncio
async def test_match_websocket_user_not_found():
    ws = FakeWebSocket()
    db = make_database_context(user=None)

    with (
        patch(
            "app.api.v1.endpoints.websocket.decode_access_token",
            return_value={"sub": str(uuid4())}
        ),
        patch(
            "app.api.v1.endpoints.websocket.AsyncSessionLocal",
            return_value=db
        )
    ):
        await websocket.match_websocket(
            ws,
            uuid4(),
            "token"
        )

    ws.close.assert_awaited_once_with(
        code=1008,
        reason="User not found or inactive"
    )


@pytest.mark.asyncio
async def test_match_websocket_inactive_user():
    ws = FakeWebSocket()
    user = make_user(active=False)
    db = make_database_context(user=user)

    with (
        patch(
            "app.api.v1.endpoints.websocket.decode_access_token",
            return_value={"sub": str(user.id)}
        ),
        patch(
            "app.api.v1.endpoints.websocket.AsyncSessionLocal",
            return_value=db
        )
    ):
        await websocket.match_websocket(
            ws,
            uuid4(),
            "token"
        )

    ws.close.assert_awaited_once_with(
        code=1008,
        reason="User not found or inactive"
    )


@pytest.mark.asyncio
async def test_match_websocket_match_not_found():
    ws = FakeWebSocket()
    user = make_user()
    db = make_database_context(
        user=user,
        match=None
    )

    with (
        patch(
            "app.api.v1.endpoints.websocket.decode_access_token",
            return_value={"sub": str(user.id)}
        ),
        patch(
            "app.api.v1.endpoints.websocket.AsyncSessionLocal",
            return_value=db
        )
    ):
        await websocket.match_websocket(
            ws,
            uuid4(),
            "token"
        )

    ws.close.assert_awaited_once_with(
        code=1008,
        reason="Match not found"
    )


@pytest.mark.asyncio
async def test_match_websocket_successful_connection():
    ws = FakeWebSocket()
    manager_mock = FakeManager()

    user = make_user()
    match = make_match()

    db = make_database_context(
        user=user,
        match=match
    )

    events = [
        make_event(1),
        make_event(2)
    ]

    with (
        patch(
            "app.api.v1.endpoints.websocket.decode_access_token",
            return_value={"sub": str(user.id)}
        ),
        patch(
            "app.api.v1.endpoints.websocket.AsyncSessionLocal",
            return_value=db
        ),
        patch(
            "app.api.v1.endpoints.websocket.fetch_events",
            new_callable=AsyncMock,
            side_effect=[events, []]
        ),
        patch(
            "app.api.v1.endpoints.websocket.manager",
            manager_mock
        )
    ):
        await websocket.match_websocket(
            ws,
            match.id,
            "token",
            last_event_id=0
        )

    ws.accept.assert_awaited_once()

    manager_mock.register_locked.assert_awaited_once_with(
        ws,
        str(match.id),
        2
    )

    manager_mock.disconnect.assert_awaited_once_with(
        ws,
        str(match.id)
    )

    assert ws.send_json.await_count == 3

    ready_message = ws.send_json.await_args_list[-1].args[0]

    assert ready_message["event_type"] == "connection_ready"
    assert ready_message["match_id"] == str(match.id)
    assert ready_message["last_sequence"] == 2


@pytest.mark.asyncio
async def test_match_websocket_replays_events_after_last_event_id():
    ws = FakeWebSocket()
    manager_mock = FakeManager()

    user = make_user()
    match = make_match()

    events = [
        make_event(6),
        make_event(7)
    ]

    db = make_database_context(
        user=user,
        match=match
    )

    with (
        patch(
            "app.api.v1.endpoints.websocket.decode_access_token",
            return_value={"sub": str(user.id)}
        ),
        patch(
            "app.api.v1.endpoints.websocket.AsyncSessionLocal",
            return_value=db
        ),
        patch(
            "app.api.v1.endpoints.websocket.fetch_events",
            new_callable=AsyncMock,
            side_effect=[events, []]
        ) as fetch_mock,
        patch(
            "app.api.v1.endpoints.websocket.manager",
            manager_mock
        )
    ):
        await websocket.match_websocket(
            ws,
            match.id,
            "token",
            last_event_id=5
        )

    assert fetch_mock.await_args_list[0].args == (match.id, 5)
    assert fetch_mock.await_args_list[1].args == (match.id, 7)

    manager_mock.register_locked.assert_awaited_once_with(
        ws,
        str(match.id),
        7
    )


@pytest.mark.asyncio
async def test_match_websocket_final_catchup_events():
    ws = FakeWebSocket()
    manager_mock = FakeManager()

    user = make_user()
    match = make_match()

    historical_events = [make_event(1)]
    catchup_events = [
        make_event(2),
        make_event(3)
    ]

    db = make_database_context(
        user=user,
        match=match
    )

    with (
        patch(
            "app.api.v1.endpoints.websocket.decode_access_token",
            return_value={"sub": str(user.id)}
        ),
        patch(
            "app.api.v1.endpoints.websocket.AsyncSessionLocal",
            return_value=db
        ),
        patch(
            "app.api.v1.endpoints.websocket.fetch_events",
            new_callable=AsyncMock,
            side_effect=[
                historical_events,
                catchup_events
            ]
        ),
        patch(
            "app.api.v1.endpoints.websocket.manager",
            manager_mock
        )
    ):
        await websocket.match_websocket(
            ws,
            match.id,
            "token"
        )

    assert ws.send_json.await_count == 4

    ready_message = ws.send_json.await_args_list[-1].args[0]

    assert ready_message["last_sequence"] == 3

    manager_mock.register_locked.assert_awaited_once_with(
        ws,
        str(match.id),
        3
    )


@pytest.mark.asyncio
async def test_match_websocket_disconnect_before_registration():
    ws = FakeWebSocket(
        receive_error=WebSocketDisconnect()
    )

    manager_mock = FakeManager()
    user = make_user()
    match = make_match()

    db = make_database_context(
        user=user,
        match=match
    )

    with (
        patch(
            "app.api.v1.endpoints.websocket.decode_access_token",
            return_value={"sub": str(user.id)}
        ),
        patch(
            "app.api.v1.endpoints.websocket.AsyncSessionLocal",
            return_value=db
        ),
        patch(
            "app.api.v1.endpoints.websocket.fetch_events",
            new_callable=AsyncMock,
            side_effect=[[], []]
        ),
        patch(
            "app.api.v1.endpoints.websocket.manager",
            manager_mock
        )
    ):
        await websocket.match_websocket(
            ws,
            match.id,
            "token"
        )

    manager_mock.register_locked.assert_awaited_once()
    manager_mock.disconnect.assert_awaited_once()


@pytest.mark.asyncio
async def test_match_websocket_cancelled():
    ws = FakeWebSocket()
    manager_mock = FakeManager()

    user = make_user()
    match = make_match()

    db = make_database_context(
        user=user,
        match=match
    )

    async def cancelled_receive():
        raise asyncio.CancelledError()

    ws.receive_text.side_effect = cancelled_receive

    with (
        patch(
            "app.api.v1.endpoints.websocket.decode_access_token",
            return_value={"sub": str(user.id)}
        ),
        patch(
            "app.api.v1.endpoints.websocket.AsyncSessionLocal",
            return_value=db
        ),
        patch(
            "app.api.v1.endpoints.websocket.fetch_events",
            new_callable=AsyncMock,
            side_effect=[[], []]
        ),
        patch(
            "app.api.v1.endpoints.websocket.manager",
            manager_mock
        )
    ):
        with pytest.raises(asyncio.CancelledError):
            await websocket.match_websocket(
                ws,
                match.id,
                "token"
            )

    manager_mock.disconnect.assert_awaited_once()


@pytest.mark.asyncio
async def test_match_websocket_unexpected_error_closes_connection():
    ws = FakeWebSocket()
    manager_mock = FakeManager()

    user = make_user()
    match = make_match()

    db = make_database_context(
        user=user,
        match=match
    )

    with (
        patch(
            "app.api.v1.endpoints.websocket.decode_access_token",
            return_value={"sub": str(user.id)}
        ),
        patch(
            "app.api.v1.endpoints.websocket.AsyncSessionLocal",
            return_value=db
        ),
        patch(
            "app.api.v1.endpoints.websocket.fetch_events",
            new_callable=AsyncMock,
            side_effect=RuntimeError("Database error")
        ),
        patch(
            "app.api.v1.endpoints.websocket.manager",
            manager_mock
        )
    ):
        await websocket.match_websocket(
            ws,
            match.id,
            "token"
        )

    ws.close.assert_awaited_once_with(
        code=1011,
        reason="Internal server error"
    )

    manager_mock.disconnect.assert_not_awaited()


@pytest.mark.asyncio
async def test_match_websocket_close_failure_is_ignored():
    ws = FakeWebSocket()
    ws.close.side_effect = RuntimeError("Close failed")

    user = make_user()
    match = make_match()

    db = make_database_context(
        user=user,
        match=match
    )

    with (
        patch(
            "app.api.v1.endpoints.websocket.decode_access_token",
            return_value={"sub": str(user.id)}
        ),
        patch(
            "app.api.v1.endpoints.websocket.AsyncSessionLocal",
            return_value=db
        ),
        patch(
            "app.api.v1.endpoints.websocket.fetch_events",
            new_callable=AsyncMock,
            side_effect=RuntimeError("Replay failed")
        )
    ):
        await websocket.match_websocket(
            ws,
            match.id,
            "token"
        )

    ws.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_match_websocket_disconnect_cleanup_failure():
    ws = FakeWebSocket()
    manager_mock = FakeManager()

    manager_mock.disconnect.side_effect = RuntimeError(
        "Cleanup failed"
    )

    user = make_user()
    match = make_match()

    db = make_database_context(
        user=user,
        match=match
    )

    with (
        patch(
            "app.api.v1.endpoints.websocket.decode_access_token",
            return_value={"sub": str(user.id)}
        ),
        patch(
            "app.api.v1.endpoints.websocket.AsyncSessionLocal",
            return_value=db
        ),
        patch(
            "app.api.v1.endpoints.websocket.fetch_events",
            new_callable=AsyncMock,
            side_effect=[[], []]
        ),
        patch(
            "app.api.v1.endpoints.websocket.manager",
            manager_mock
        )
    ):
        await websocket.match_websocket(
            ws,
            match.id,
            "token"
        )

    manager_mock.disconnect.assert_awaited_once()


@pytest.mark.asyncio
async def test_match_websocket_replay_send_failure():
    ws = FakeWebSocket()
    ws.send_json.side_effect = RuntimeError("Send failed")

    manager_mock = FakeManager()
    user = make_user()
    match = make_match()

    db = make_database_context(
        user=user,
        match=match
    )

    with (
        patch(
            "app.api.v1.endpoints.websocket.decode_access_token",
            return_value={"sub": str(user.id)}
        ),
        patch(
            "app.api.v1.endpoints.websocket.AsyncSessionLocal",
            return_value=db
        ),
        patch(
            "app.api.v1.endpoints.websocket.fetch_events",
            new_callable=AsyncMock,
            return_value=[make_event(1)]
        ),
        patch(
            "app.api.v1.endpoints.websocket.manager",
            manager_mock
        )
    ):
        await websocket.match_websocket(
            ws,
            match.id,
            "token"
        )

    ws.close.assert_awaited_once_with(
        code=1011,
        reason="Internal server error"
    )

    manager_mock.register_locked.assert_not_awaited()
    manager_mock.disconnect.assert_not_awaited()


@pytest.mark.asyncio
async def test_match_websocket_registration_failure():
    ws = FakeWebSocket()
    manager_mock = FakeManager()

    manager_mock.register_locked.side_effect = RuntimeError(
        "Registration failed"
    )

    user = make_user()
    match = make_match()

    db = make_database_context(
        user=user,
        match=match
    )

    with (
        patch(
            "app.api.v1.endpoints.websocket.decode_access_token",
            return_value={"sub": str(user.id)}
        ),
        patch(
            "app.api.v1.endpoints.websocket.AsyncSessionLocal",
            return_value=db
        ),
        patch(
            "app.api.v1.endpoints.websocket.fetch_events",
            new_callable=AsyncMock,
            side_effect=[[], []]
        ),
        patch(
            "app.api.v1.endpoints.websocket.manager",
            manager_mock
        )
    ):
        await websocket.match_websocket(
            ws,
            match.id,
            "token"
        )

    ws.close.assert_awaited_once_with(
        code=1011,
        reason="Internal server error"
    )

    manager_mock.disconnect.assert_not_awaited()


@pytest.mark.asyncio
async def test_match_websocket_connection_ready_send_failure():
    ws = FakeWebSocket()
    manager_mock = FakeManager()

    user = make_user()
    match = make_match()

    db = make_database_context(
        user=user,
        match=match
    )

    ws.send_json.side_effect = [
        None,
        RuntimeError("Ready message failed")
    ]

    with (
        patch(
            "app.api.v1.endpoints.websocket.decode_access_token",
            return_value={"sub": str(user.id)}
        ),
        patch(
            "app.api.v1.endpoints.websocket.AsyncSessionLocal",
            return_value=db
        ),
        patch(
            "app.api.v1.endpoints.websocket.fetch_events",
            new_callable=AsyncMock,
            side_effect=[
                [make_event(1)],
                []
            ]
        ),
        patch(
            "app.api.v1.endpoints.websocket.manager",
            manager_mock
        )
    ):
        await websocket.match_websocket(
            ws,
            match.id,
            "token"
        )

    ws.close.assert_awaited_once_with(
        code=1011,
        reason="Internal server error"
    )

    manager_mock.register_locked.assert_awaited_once()
    manager_mock.disconnect.assert_awaited_once()


@pytest.mark.asyncio
async def test_match_websocket_invalid_token_type():
    ws = FakeWebSocket()

    with patch(
        "app.api.v1.endpoints.websocket.decode_access_token",
        return_value={"sub": None}
    ):
        await websocket.match_websocket(
            ws,
            uuid4(),
            "token"
        )

    ws.close.assert_awaited_once_with(
        code=1008,
        reason="Invalid or expired token"
    )
