import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.services import simulator_runner


@pytest.fixture
def match_id():
    return uuid4()


@pytest.fixture(autouse=True)
def clear_active_simulators():
    simulator_runner.active_simulators.clear()
    yield
    simulator_runner.active_simulators.clear()


def make_session(simulator_state=None):
    session = MagicMock()
    session.execute = AsyncMock()

    result = MagicMock()
    result.scalar_one_or_none.return_value = simulator_state

    session.execute.return_value = result
    session.commit = AsyncMock()

    context = MagicMock()
    context.__aenter__ = AsyncMock(return_value=session)
    context.__aexit__ = AsyncMock(return_value=False)

    return session, context


@pytest.mark.asyncio
async def test_mark_simulator_stopped_successfully(match_id):
    simulator_state = SimpleNamespace(is_running=True)
    session, context = make_session(simulator_state)

    with patch(
        "app.services.simulator_runner.AsyncSessionLocal",
        return_value=context
    ):
        await simulator_runner.mark_simulator_stopped(match_id)

    assert simulator_state.is_running is False
    session.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_mark_simulator_stopped_when_state_not_found(match_id):
    session, context = make_session(None)

    with patch(
        "app.services.simulator_runner.AsyncSessionLocal",
        return_value=context
    ):
        await simulator_runner.mark_simulator_stopped(match_id)

    session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_run_simulator_successfully_then_stops(match_id):
    session, context = make_session()

    delivery = SimpleNamespace(delivery_number=1)

    simulate_mock = AsyncMock(
        side_effect=[
            delivery,
            HTTPException(
                status_code=400,
                detail="Simulator is not running"
            )
        ]
    )

    with (
        patch(
            "app.services.simulator_runner.AsyncSessionLocal",
            return_value=context
        ),
        patch(
            "app.services.simulator_runner.simulate_one_delivery",
            simulate_mock
        ),
        patch(
            "app.services.simulator_runner.asyncio.sleep",
            new_callable=AsyncMock
        ) as sleep_mock
    ):
        await simulator_runner.run_simulator(match_id)

    assert simulate_mock.await_count == 2
    sleep_mock.assert_awaited_once_with(
        simulator_runner.SIMULATION_INTERVAL
    )
    assert str(match_id) not in simulator_runner.active_simulators


@pytest.mark.asyncio
async def test_run_simulator_first_innings_completed_then_match_completed(match_id):
    session, context = make_session()

    simulate_mock = AsyncMock(
        side_effect=[
            HTTPException(
                status_code=400,
                detail="First innings completed. Second innings started."
            ),
            HTTPException(
                status_code=400,
                detail="Match completed"
            )
        ]
    )

    with (
        patch(
            "app.services.simulator_runner.AsyncSessionLocal",
            return_value=context
        ),
        patch(
            "app.services.simulator_runner.simulate_one_delivery",
            simulate_mock
        ),
        patch(
            "app.services.simulator_runner.asyncio.sleep",
            new_callable=AsyncMock
        ) as sleep_mock
    ):
        await simulator_runner.run_simulator(match_id)

    assert simulate_mock.await_count == 2
    sleep_mock.assert_awaited_once_with(
        simulator_runner.SIMULATION_INTERVAL
    )


@pytest.mark.asyncio
async def test_run_simulator_match_completed(match_id):
    session, context = make_session()

    simulate_mock = AsyncMock(
        side_effect=HTTPException(
            status_code=400,
            detail="Match completed"
        )
    )

    with (
        patch(
            "app.services.simulator_runner.AsyncSessionLocal",
            return_value=context
        ),
        patch(
            "app.services.simulator_runner.simulate_one_delivery",
            simulate_mock
        ),
        patch(
            "app.services.simulator_runner.asyncio.sleep",
            new_callable=AsyncMock
        ) as sleep_mock
    ):
        await simulator_runner.run_simulator(match_id)

    simulate_mock.assert_awaited_once()
    sleep_mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_run_simulator_stops_on_unexpected_http_exception(match_id):
    session, context = make_session()

    simulate_mock = AsyncMock(
        side_effect=HTTPException(
            status_code=400,
            detail="Unexpected simulator error"
        )
    )

    with (
        patch(
            "app.services.simulator_runner.AsyncSessionLocal",
            return_value=context
        ),
        patch(
            "app.services.simulator_runner.simulate_one_delivery",
            simulate_mock
        ),
        patch(
            "app.services.simulator_runner.mark_simulator_stopped",
            new_callable=AsyncMock
        ) as stop_mock,
        patch(
            "app.services.simulator_runner.asyncio.sleep",
            new_callable=AsyncMock
        ) as sleep_mock
    ):
        await simulator_runner.run_simulator(match_id)

    simulate_mock.assert_awaited_once()
    stop_mock.assert_awaited_once_with(match_id)
    sleep_mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_run_simulator_handles_unexpected_exception(match_id):
    session, context = make_session()

    simulate_mock = AsyncMock(
        side_effect=RuntimeError("Database connection failed")
    )

    with (
        patch(
            "app.services.simulator_runner.AsyncSessionLocal",
            return_value=context
        ),
        patch(
            "app.services.simulator_runner.simulate_one_delivery",
            simulate_mock
        ),
        patch(
            "app.services.simulator_runner.mark_simulator_stopped",
            new_callable=AsyncMock
        ) as stop_mock,
        patch(
            "app.services.simulator_runner.logger.exception"
        ) as logger_mock,
        patch(
            "app.services.simulator_runner.asyncio.sleep",
            new_callable=AsyncMock
        ) as sleep_mock
    ):
        await simulator_runner.run_simulator(match_id)

    simulate_mock.assert_awaited_once()
    stop_mock.assert_awaited_once_with(match_id)
    logger_mock.assert_called_once()
    sleep_mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_run_simulator_removes_its_own_task_from_registry(match_id):
    session, context = make_session()

    simulate_mock = AsyncMock(
        side_effect=HTTPException(
            status_code=400,
            detail="Simulator is not running"
        )
    )

    current_task = asyncio.current_task()
    match_key = str(match_id)

    simulator_runner.active_simulators[match_key] = current_task

    with (
        patch(
            "app.services.simulator_runner.AsyncSessionLocal",
            return_value=context
        ),
        patch(
            "app.services.simulator_runner.simulate_one_delivery",
            simulate_mock
        )
    ):
        await simulator_runner.run_simulator(match_id)

    assert match_key not in simulator_runner.active_simulators


@pytest.mark.asyncio
async def test_run_simulator_does_not_remove_another_task_from_registry(match_id):
    session, context = make_session()

    simulate_mock = AsyncMock(
        side_effect=HTTPException(
            status_code=400,
            detail="Simulator is not running"
        )
    )

    async def wait_forever():
        await asyncio.Event().wait()

    other_task = asyncio.create_task(wait_forever())
    match_key = str(match_id)

    simulator_runner.active_simulators[match_key] = other_task

    try:
        with (
            patch(
                "app.services.simulator_runner.AsyncSessionLocal",
                return_value=context
            ),
            patch(
                "app.services.simulator_runner.simulate_one_delivery",
                simulate_mock
            )
        ):
            await simulator_runner.run_simulator(match_id)

        assert simulator_runner.active_simulators[match_key] is other_task

    finally:
        other_task.cancel()

        try:
            await other_task
        except asyncio.CancelledError:
            pass


@pytest.mark.asyncio
async def test_run_simulator_cleans_up_after_cancellation(match_id):
    session, context = make_session()

    started = asyncio.Event()

    async def wait_for_delivery(db, match_id):
        started.set()
        await asyncio.Event().wait()

    task = asyncio.create_task(
        simulator_runner.run_simulator(match_id)
    )

    simulator_runner.active_simulators[str(match_id)] = task

    with patch(
        "app.services.simulator_runner.AsyncSessionLocal",
        return_value=context
    ), patch(
        "app.services.simulator_runner.simulate_one_delivery",
        side_effect=wait_for_delivery
    ):
        await asyncio.wait_for(started.wait(), timeout=1)

        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task

    assert str(match_id) not in simulator_runner.active_simulators


@pytest.mark.asyncio
async def test_start_simulator_task_successfully(match_id):
    started = asyncio.Event()
    release = asyncio.Event()

    async def fake_run(match_id):
        started.set()
        await release.wait()

    with patch(
        "app.services.simulator_runner.run_simulator",
        side_effect=fake_run
    ):
        result = simulator_runner.start_simulator_task(match_id)

        assert result is True

        task = simulator_runner.active_simulators[str(match_id)]

        try:
            await asyncio.wait_for(started.wait(), timeout=1)
            assert not task.done()
        finally:
            release.set()
            await task


@pytest.mark.asyncio
async def test_start_simulator_task_rejects_duplicate_active_task(match_id):
    started = asyncio.Event()
    release = asyncio.Event()

    async def fake_run(match_id):
        started.set()
        await release.wait()

    with patch(
        "app.services.simulator_runner.run_simulator",
        side_effect=fake_run
    ):
        first_result = simulator_runner.start_simulator_task(match_id)

        task = simulator_runner.active_simulators[str(match_id)]

        try:
            await asyncio.wait_for(started.wait(), timeout=1)

            second_result = simulator_runner.start_simulator_task(
                match_id
            )

            assert first_result is True
            assert second_result is False
            assert simulator_runner.active_simulators[str(match_id)] is task

        finally:
            release.set()
            await task


@pytest.mark.asyncio
async def test_start_simulator_task_restarts_completed_task(match_id):
    old_task = asyncio.create_task(asyncio.sleep(0))
    await old_task

    simulator_runner.active_simulators[str(match_id)] = old_task

    started = asyncio.Event()
    release = asyncio.Event()

    async def fake_run(match_id):
        started.set()
        await release.wait()

    with patch(
        "app.services.simulator_runner.run_simulator",
        side_effect=fake_run
    ):
        result = simulator_runner.start_simulator_task(match_id)

        new_task = simulator_runner.active_simulators[str(match_id)]

        try:
            await asyncio.wait_for(started.wait(), timeout=1)

            assert result is True
            assert new_task is not old_task
            assert not new_task.done()

        finally:
            release.set()
            await new_task


@pytest.mark.asyncio
async def test_is_simulator_task_active_when_missing(match_id):
    assert simulator_runner.is_simulator_task_active(match_id) is False


@pytest.mark.asyncio
async def test_is_simulator_task_active_when_running(match_id):
    started = asyncio.Event()
    release = asyncio.Event()

    async def wait_forever():
        started.set()
        await release.wait()

    task = asyncio.create_task(wait_forever())
    simulator_runner.active_simulators[str(match_id)] = task

    try:
        await asyncio.wait_for(started.wait(), timeout=1)

        assert simulator_runner.is_simulator_task_active(match_id) is True

    finally:
        release.set()
        await task


@pytest.mark.asyncio
async def test_is_simulator_task_active_when_completed(match_id):
    task = asyncio.create_task(asyncio.sleep(0))
    await task

    simulator_runner.active_simulators[str(match_id)] = task

    assert simulator_runner.is_simulator_task_active(match_id) is False
