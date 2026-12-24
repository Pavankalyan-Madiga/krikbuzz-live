from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.services.prediction_service import settle_over_predictions
from app.services.websocket_manager import manager


def create_result(
    scalar_one_or_none=None,
    scalar_one=None,
    one=None,
    scalars_all=None
):
    result = MagicMock()

    result.scalar_one_or_none.return_value = scalar_one_or_none
    result.scalar_one.return_value = scalar_one
    result.one.return_value = one
    result.scalars.return_value.all.return_value = scalars_all

    return result


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    db.rollback = AsyncMock()
    return db


@pytest.mark.asyncio
async def test_settlement_match_not_found(mock_db):
    mock_db.execute.side_effect = [
        create_result(scalar_one_or_none=None)
    ]

    with pytest.raises(ValueError, match="Match not found"):
        await settle_over_predictions(
            mock_db,
            innings_id=uuid4(),
            over_number=1
        )

    mock_db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_settlement_innings_not_found(mock_db):
    match = SimpleNamespace(id=uuid4())

    mock_db.execute.side_effect = [
        create_result(scalar_one_or_none=match),
        create_result(scalar_one_or_none=None)
    ]

    with pytest.raises(ValueError, match="Innings not found"):
        await settle_over_predictions(
            mock_db,
            innings_id=uuid4(),
            over_number=1
        )

    mock_db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_settlement_no_predictions(mock_db):
    match = SimpleNamespace(id=uuid4())
    innings = SimpleNamespace(id=uuid4())

    mock_db.execute.side_effect = [
        create_result(scalar_one_or_none=match),
        create_result(scalar_one_or_none=innings),
        create_result(one=(12, 1)),
        create_result(scalars_all=[])
    ]

    await settle_over_predictions(
        mock_db,
        innings_id=innings.id,
        over_number=1
    )

    mock_db.commit.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "predicted_runs, predicted_wickets, expected_points, expected_correct",
    [
        (12, 1, 20, 1),
        (12, 0, 10, 0),
        (10, 1, 10, 0),
        (10, 0, 0, 0)
    ]
)
async def test_settlement_scores_predictions_and_updates_leaderboard(
    mock_db,
    monkeypatch,
    predicted_runs,
    predicted_wickets,
    expected_points,
    expected_correct
):
    match = SimpleNamespace(id=uuid4())
    innings = SimpleNamespace(id=uuid4())

    prediction = SimpleNamespace(
        id=uuid4(),
        user_id=uuid4(),
        predicted_runs=predicted_runs,
        predicted_wickets=predicted_wickets,
        actual_runs=None,
        actual_wickets=None,
        points=0
    )

    leaderboard = SimpleNamespace(
        user_id=prediction.user_id,
        match_id=match.id,
        total_points=0,
        correct_predictions=0,
        total_predictions=0
    )

    # Simulate the database-generated timestamp after refresh.
    event_time = datetime.now(timezone.utc)

    def set_event_created_at(event):
        event.created_at = event_time

    mock_db.refresh.side_effect = set_event_created_at

    mock_db.execute.side_effect = [
        create_result(scalar_one_or_none=match),
        create_result(scalar_one_or_none=innings),
        create_result(one=(12, 1)),
        create_result(scalars_all=[prediction]),
        create_result(scalar_one_or_none=leaderboard),
        create_result(scalar_one=5)
    ]

    broadcast_mock = AsyncMock()
    monkeypatch.setattr(manager, "broadcast", broadcast_mock)

    await settle_over_predictions(
        mock_db,
        innings_id=innings.id,
        over_number=1
    )

    # Verify prediction settlement.
    assert prediction.actual_runs == 12
    assert prediction.actual_wickets == 1
    assert prediction.points == expected_points

    # Verify leaderboard updates.
    assert leaderboard.total_points == expected_points
    assert leaderboard.total_predictions == 1
    assert leaderboard.correct_predictions == expected_correct

    # Verify database operations.
    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once()

    # Verify WebSocket broadcast.
    broadcast_mock.assert_awaited_once()

    # One MatchEvent should be added.
    assert mock_db.add.call_count == 1

    # Verify the generated timestamp was used.
    broadcast_message = broadcast_mock.await_args.args[1]
    assert broadcast_message["created_at"] == event_time.isoformat()
    assert broadcast_message["event_type"] == "over_predictions_settled"
