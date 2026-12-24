from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.v1.endpoints import simulator


def make_result(value=None):
    result = MagicMock()
    result.scalar_one_or_none.return_value = value
    return result


def make_db(results):
    db = MagicMock()
    db.execute = AsyncMock(side_effect=results)
    db.commit = AsyncMock()
    return db


def make_state():
    return SimpleNamespace(
        match_id=uuid4(),
        current_innings_id=uuid4(),
        is_running=False
    )


def make_match():
    return SimpleNamespace(
        id=uuid4(),
        status="scheduled"
    )


@pytest.mark.asyncio
async def test_simulate_delivery_successfully():
    db = make_db([])
    match_id = uuid4()
    delivery = SimpleNamespace(id=uuid4())

    with patch(
        "app.api.v1.endpoints.simulator.simulate_one_delivery",
        new_callable=AsyncMock,
        return_value=delivery
    ) as simulate_mock:
        result = await simulator.simulate_delivery(
            match_id=match_id,
            db=db,
            current_user=MagicMock()
        )

    assert result is delivery
    simulate_mock.assert_awaited_once_with(
        db=db,
        match_id=match_id
    )


@pytest.mark.asyncio
async def test_simulate_delivery_service_error():
    db = make_db([])
    match_id = uuid4()

    with patch(
        "app.api.v1.endpoints.simulator.simulate_one_delivery",
        new_callable=AsyncMock,
        side_effect=HTTPException(
            status_code=400,
            detail="Simulator is not running"
        )
    ):
        with pytest.raises(HTTPException) as exc:
            await simulator.simulate_delivery(
                match_id=match_id,
                db=db,
                current_user=MagicMock()
            )

    assert exc.value.status_code == 400
    assert exc.value.detail == "Simulator is not running"


@pytest.mark.asyncio
async def test_start_simulator_successfully():
    state = make_state()
    match = make_match()
    match_id = state.match_id

    db = make_db([
        make_result(state),
        make_result(match)
    ])

    with patch(
        "app.api.v1.endpoints.simulator.is_simulator_task_active",
        return_value=False
    ), patch(
        "app.api.v1.endpoints.simulator.start_simulator_task",
        return_value=True
    ) as start_mock:

        result = await simulator.start_simulator(
            match_id=match_id,
            db=db,
            current_user=MagicMock()
        )

    assert result["message"] == "Simulator started successfully"
    assert result["match_id"] == str(match_id)
    assert result["status"] == "live"
    assert result["interval_seconds"] == 3

    assert state.is_running is True
    assert match.status == "live"

    db.commit.assert_awaited_once()
    start_mock.assert_called_once_with(match_id)


@pytest.mark.asyncio
async def test_start_simulator_state_not_found():
    match_id = uuid4()
    db = make_db([make_result(None)])

    with pytest.raises(HTTPException) as exc:
        await simulator.start_simulator(
            match_id=match_id,
            db=db,
            current_user=MagicMock()
        )

    assert exc.value.status_code == 404
    assert exc.value.detail == "Simulator state not found"


@pytest.mark.asyncio
async def test_start_simulator_match_not_found():
    state = make_state()
    db = make_db([
        make_result(state),
        make_result(None)
    ])

    with pytest.raises(HTTPException) as exc:
        await simulator.start_simulator(
            match_id=state.match_id,
            db=db,
            current_user=MagicMock()
        )

    assert exc.value.status_code == 404
    assert exc.value.detail == "Match not found"


@pytest.mark.asyncio
async def test_start_simulator_completed_match():
    state = make_state()
    match = make_match()
    match.status = "completed"

    db = make_db([
        make_result(state),
        make_result(match)
    ])

    with pytest.raises(HTTPException) as exc:
        await simulator.start_simulator(
            match_id=state.match_id,
            db=db,
            current_user=MagicMock()
        )

    assert exc.value.status_code == 400
    assert exc.value.detail == (
        "Completed matches cannot be restarted"
    )


@pytest.mark.asyncio
async def test_start_simulator_completed_match_case_insensitive():
    state = make_state()
    match = make_match()
    match.status = "COMPLETED"

    db = make_db([
        make_result(state),
        make_result(match)
    ])

    with pytest.raises(HTTPException) as exc:
        await simulator.start_simulator(
            match_id=state.match_id,
            db=db,
            current_user=MagicMock()
        )

    assert exc.value.status_code == 400
    assert exc.value.detail == (
        "Completed matches cannot be restarted"
    )


@pytest.mark.asyncio
async def test_start_simulator_without_active_innings():
    state = make_state()
    state.current_innings_id = None

    match = make_match()

    db = make_db([
        make_result(state),
        make_result(match)
    ])

    with pytest.raises(HTTPException) as exc:
        await simulator.start_simulator(
            match_id=state.match_id,
            db=db,
            current_user=MagicMock()
        )

    assert exc.value.status_code == 400
    assert exc.value.detail == "No active innings configured"


@pytest.mark.asyncio
async def test_start_simulator_already_running():
    state = make_state()
    state.is_running = True

    match = make_match()

    db = make_db([
        make_result(state),
        make_result(match)
    ])

    with patch(
        "app.api.v1.endpoints.simulator.is_simulator_task_active",
        return_value=True
    ) as active_mock:

        with pytest.raises(HTTPException) as exc:
            await simulator.start_simulator(
                match_id=state.match_id,
                db=db,
                current_user=MagicMock()
            )

    assert exc.value.status_code == 409
    assert exc.value.detail == "Simulator is already running"
    active_mock.assert_called_once_with(state.match_id)
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_start_simulator_task_start_failure():
    state = make_state()
    match = make_match()

    db = make_db([
        make_result(state),
        make_result(match),
        make_result(state)
    ])

    with patch(
        "app.api.v1.endpoints.simulator.is_simulator_task_active",
        return_value=False
    ), patch(
        "app.api.v1.endpoints.simulator.start_simulator_task",
        return_value=False
    ):

        with pytest.raises(HTTPException) as exc:
            await simulator.start_simulator(
                match_id=state.match_id,
                db=db,
                current_user=MagicMock()
            )

    assert exc.value.status_code == 409
    assert exc.value.detail == "Simulator task is already active"
    assert state.is_running is False
    assert db.commit.await_count == 2


@pytest.mark.asyncio
async def test_stop_simulator_successfully():
    state = make_state()
    state.is_running = True

    db = make_db([make_result(state)])

    result = await simulator.stop_simulator(
        match_id=state.match_id,
        db=db,
        current_user=MagicMock()
    )

    assert result["message"] == (
        "Simulator stop requested successfully"
    )
    assert result["match_id"] == str(state.match_id)
    assert state.is_running is False
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_stop_simulator_state_not_found():
    match_id = uuid4()
    db = make_db([make_result(None)])

    with pytest.raises(HTTPException) as exc:
        await simulator.stop_simulator(
            match_id=match_id,
            db=db,
            current_user=MagicMock()
        )

    assert exc.value.status_code == 404
    assert exc.value.detail == "Simulator state not found"


@pytest.mark.asyncio
async def test_stop_simulator_already_stopped():
    state = make_state()
    state.is_running = False

    db = make_db([make_result(state)])

    with pytest.raises(HTTPException) as exc:
        await simulator.stop_simulator(
            match_id=state.match_id,
            db=db,
            current_user=MagicMock()
        )

    assert exc.value.status_code == 400
    assert exc.value.detail == "Simulator is already stopped"
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_mark_start_failure_successfully():
    state = make_state()
    state.is_running = True

    db = make_db([make_result(state)])

    await simulator.mark_start_failure(
        db=db,
        match_id=state.match_id
    )

    assert state.is_running is False
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_mark_start_failure_state_not_found():
    match_id = uuid4()
    db = make_db([make_result(None)])

    await simulator.mark_start_failure(
        db=db,
        match_id=match_id
    )

    db.commit.assert_not_awaited()
