from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from app.services.leaderboard_service import get_match_leaderboard


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.execute = AsyncMock()
    return db


@pytest.mark.asyncio
async def test_get_match_leaderboard_match_not_found(mock_db):
    match_id = uuid4()

    match_result = MagicMock()
    match_result.scalar_one_or_none.return_value = None

    mock_db.execute.return_value = match_result

    with pytest.raises(HTTPException) as exc_info:
        await get_match_leaderboard(mock_db, match_id)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Match not found"
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_match_leaderboard_successfully(mock_db):
    match_id = uuid4()
    user_id = uuid4()
    submitted_at = datetime.now(timezone.utc)
    updated_at = datetime.now(timezone.utc)

    match_result = MagicMock()
    match_result.scalar_one_or_none.return_value = match_id

    rows_result = MagicMock()
    rows_result.all.return_value = [
        SimpleNamespace(
            user_id=user_id,
            full_name="Virat Kohli",
            total_points=120,
            correct_predictions=8,
            total_predictions=10,
            updated_at=updated_at
        ),
        SimpleNamespace(
            user_id=uuid4(),
            full_name="Rohit Sharma",
            total_points=80,
            correct_predictions=5,
            total_predictions=7,
            updated_at=submitted_at
        )
    ]

    mock_db.execute.side_effect = [
        match_result,
        rows_result
    ]

    result = await get_match_leaderboard(mock_db, match_id)

    assert len(result) == 2

    assert result[0] == {
        "user_id": user_id,
        "full_name": "Virat Kohli",
        "total_points": 120,
        "correct_predictions": 8,
        "total_predictions": 10,
        "updated_at": updated_at
    }

    assert result[1]["full_name"] == "Rohit Sharma"
    assert result[1]["total_points"] == 80
    assert result[1]["correct_predictions"] == 5
    assert result[1]["total_predictions"] == 7

    assert mock_db.execute.await_count == 2


@pytest.mark.asyncio
async def test_get_match_leaderboard_empty(mock_db):
    match_id = uuid4()

    match_result = MagicMock()
    match_result.scalar_one_or_none.return_value = match_id

    rows_result = MagicMock()
    rows_result.all.return_value = []

    mock_db.execute.side_effect = [
        match_result,
        rows_result
    ]

    result = await get_match_leaderboard(mock_db, match_id)

    assert result == []
    assert mock_db.execute.await_count == 2
