from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.services.prediction_submission_service import (
    submit_prediction,
    get_match_predictions,
    get_my_match_predictions
)


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    db.rollback = AsyncMock()
    return db


def create_result(value=None, rows=None, scalars_all=None):
    result = MagicMock()
    result.scalar_one_or_none.return_value = value
    result.all.return_value = rows if rows is not None else []
    result.scalars.return_value.all.return_value = (
        scalars_all if scalars_all is not None else []
    )
    return result


def create_innings(match_id, legal_balls=6, wickets=0):
    return SimpleNamespace(
        id=uuid4(),
        match_id=match_id,
        legal_balls=legal_balls,
        wickets=wickets
    )


def create_match():
    return SimpleNamespace(id=uuid4())


def create_prediction(
    user_id,
    match_id,
    innings_id,
    over_number=1,
    predicted_runs=15,
    predicted_wickets=1
):
    return SimpleNamespace(
        id=uuid4(),
        user_id=user_id,
        match_id=match_id,
        innings_id=innings_id,
        over_number=over_number,
        predicted_runs=predicted_runs,
        predicted_wickets=predicted_wickets,
        actual_runs=None,
        actual_wickets=None,
        points=0,
        submitted_at=datetime.now(timezone.utc)
    )


@pytest.mark.asyncio
async def test_submit_prediction_successfully(mock_db):
    match = create_match()
    innings = create_innings(match.id, legal_balls=7)

    mock_db.execute.side_effect = [
        create_result(innings),
        create_result(match),
        create_result(None)
    ]

    user_id = uuid4()

    prediction = await submit_prediction(
        db=mock_db,
        user_id=user_id,
        innings_id=innings.id,
        predicted_runs=15,
        predicted_wickets=1
    )

    assert prediction.user_id == user_id
    assert prediction.match_id == match.id
    assert prediction.innings_id == innings.id
    assert prediction.over_number == 2
    assert prediction.predicted_runs == 15
    assert prediction.predicted_wickets == 1

    mock_db.add.assert_called_once_with(prediction)
    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once_with(prediction)


@pytest.mark.asyncio
async def test_submit_prediction_innings_not_found(mock_db):
    mock_db.execute.return_value = create_result(None)

    with pytest.raises(HTTPException) as exc_info:
        await submit_prediction(
            db=mock_db,
            user_id=uuid4(),
            innings_id=uuid4(),
            predicted_runs=15,
            predicted_wickets=1
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Innings not found"

    mock_db.rollback.assert_awaited_once()
    mock_db.add.assert_not_called()


@pytest.mark.asyncio
async def test_submit_prediction_match_not_found(mock_db):
    innings = create_innings(uuid4())

    mock_db.execute.side_effect = [
        create_result(innings),
        create_result(None)
    ]

    with pytest.raises(HTTPException) as exc_info:
        await submit_prediction(
            db=mock_db,
            user_id=uuid4(),
            innings_id=innings.id,
            predicted_runs=15,
            predicted_wickets=1
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Match not found"

    mock_db.rollback.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "legal_balls, wickets",
    [
        (120, 0),
        (60, 10)
    ]
)
async def test_submit_prediction_innings_already_ended(
    mock_db,
    legal_balls,
    wickets
):
    match = create_match()

    innings = create_innings(
        match.id,
        legal_balls=legal_balls,
        wickets=wickets
    )

    mock_db.execute.side_effect = [
        create_result(innings),
        create_result(match)
    ]

    with pytest.raises(HTTPException) as exc_info:
        await submit_prediction(
            db=mock_db,
            user_id=uuid4(),
            innings_id=innings.id,
            predicted_runs=15,
            predicted_wickets=1
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "This innings has already ended"

    mock_db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_submit_duplicate_prediction(mock_db):
    match = create_match()
    innings = create_innings(match.id, legal_balls=6)

    existing_prediction = SimpleNamespace(
        id=uuid4(),
        over_number=1
    )

    mock_db.execute.side_effect = [
        create_result(innings),
        create_result(match),
        create_result(existing_prediction)
    ]

    with pytest.raises(HTTPException) as exc_info:
        await submit_prediction(
            db=mock_db,
            user_id=uuid4(),
            innings_id=innings.id,
            predicted_runs=15,
            predicted_wickets=1
        )

    assert exc_info.value.status_code == 409
    assert "already submitted" in exc_info.value.detail

    mock_db.rollback.assert_awaited_once()
    mock_db.add.assert_not_called()


@pytest.mark.asyncio
async def test_submit_prediction_integrity_error(mock_db):
    match = create_match()
    innings = create_innings(match.id, legal_balls=6)

    mock_db.execute.side_effect = [
        create_result(innings),
        create_result(match),
        create_result(None)
    ]

    mock_db.commit.side_effect = IntegrityError(
        "INSERT INTO predictions",
        {},
        Exception("Duplicate constraint")
    )

    with pytest.raises(HTTPException) as exc_info:
        await submit_prediction(
            db=mock_db,
            user_id=uuid4(),
            innings_id=innings.id,
            predicted_runs=15,
            predicted_wickets=1
        )

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == (
        "A prediction for this over already exists"
    )

    mock_db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_match_predictions_successfully(mock_db):
    match_id = uuid4()
    user_id = uuid4()
    innings_id = uuid4()

    prediction = create_prediction(
        user_id=user_id,
        match_id=match_id,
        innings_id=innings_id,
        over_number=2,
        predicted_runs=18,
        predicted_wickets=1
    )

    full_name = "Test User"

    mock_db.execute.side_effect = [
        create_result(match_id),
        create_result(rows=[(prediction, full_name)])
    ]

    result = await get_match_predictions(
        db=mock_db,
        match_id=match_id
    )

    assert len(result) == 1
    assert result[0].id == prediction.id
    assert result[0].user_id == user_id
    assert result[0].full_name == full_name
    assert result[0].match_id == match_id
    assert result[0].innings_id == innings_id
    assert result[0].over_number == 2
    assert result[0].predicted_runs == 18
    assert result[0].predicted_wickets == 1


@pytest.mark.asyncio
async def test_get_match_predictions_match_not_found(mock_db):
    mock_db.execute.return_value = create_result(None)

    with pytest.raises(HTTPException) as exc_info:
        await get_match_predictions(
            db=mock_db,
            match_id=uuid4()
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Match not found"


@pytest.mark.asyncio
async def test_get_match_predictions_empty_result(mock_db):
    match_id = uuid4()

    mock_db.execute.side_effect = [
        create_result(match_id),
        create_result(rows=[])
    ]

    result = await get_match_predictions(
        db=mock_db,
        match_id=match_id
    )

    assert result == []


@pytest.mark.asyncio
async def test_get_my_match_predictions_successfully(mock_db):
    match_id = uuid4()
    user_id = uuid4()
    innings_id = uuid4()

    prediction_one = create_prediction(
        user_id=user_id,
        match_id=match_id,
        innings_id=innings_id,
        over_number=1,
        predicted_runs=12,
        predicted_wickets=1
    )

    prediction_two = create_prediction(
        user_id=user_id,
        match_id=match_id,
        innings_id=innings_id,
        over_number=2,
        predicted_runs=20,
        predicted_wickets=0
    )

    mock_db.execute.return_value = create_result(
        scalars_all=[prediction_one, prediction_two]
    )

    result = await get_my_match_predictions(
        db=mock_db,
        match_id=match_id,
        user_id=user_id
    )

    assert len(result) == 2
    assert result[0].id == prediction_one.id
    assert result[1].id == prediction_two.id
    assert result[0].user_id == user_id
    assert result[1].user_id == user_id
    assert result[0].predicted_runs == 12
    assert result[1].predicted_runs == 20


@pytest.mark.asyncio
async def test_get_my_match_predictions_empty_result(mock_db):
    mock_db.execute.return_value = create_result(
        scalars_all=[]
    )

    result = await get_my_match_predictions(
        db=mock_db,
        match_id=uuid4(),
        user_id=uuid4()
    )

    assert result == []
