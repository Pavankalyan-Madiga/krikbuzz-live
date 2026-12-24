from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from app.services.match_context_service import get_match_context


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.execute = AsyncMock()
    return db


def create_result(single=None, items=None):
    result = MagicMock()
    result.scalar_one_or_none.return_value = single
    result.scalars.return_value.all.return_value = (
        items if items is not None else []
    )
    return result


def create_match():
    return SimpleNamespace(
        id=uuid4(),
        match_type="T20",
        venue="Mumbai",
        status="live",
        home_team=SimpleNamespace(name="India"),
        away_team=SimpleNamespace(name="Australia")
    )


@pytest.mark.asyncio
async def test_get_match_context_match_not_found(mock_db):
    match_id = uuid4()
    mock_db.execute.return_value = create_result(single=None)

    with pytest.raises(HTTPException) as exc_info:
        await get_match_context(mock_db, match_id)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Match not found"
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_match_context_without_innings(mock_db):
    match = create_match()

    mock_db.execute.side_effect = [
        create_result(single=match),
        create_result(single=None)
    ]

    result = await get_match_context(mock_db, match.id)

    assert result == {
        "match_id": str(match.id),
        "match_type": "T20",
        "venue": "Mumbai",
        "status": "live",
        "home_team": "India",
        "away_team": "Australia",
        "innings": None,
        "message": "No innings have started yet."
    }

    assert mock_db.execute.await_count == 2


@pytest.mark.asyncio
async def test_get_match_context_with_innings_and_deliveries(mock_db):
    match = create_match()

    innings = SimpleNamespace(
        id=uuid4(),
        innings_number=1,
        batting_team=SimpleNamespace(name="India"),
        bowling_team=SimpleNamespace(name="Australia"),
        total_runs=12,
        wickets=1,
        legal_balls=8
    )

    first_delivery = SimpleNamespace(
        over_number=1,
        ball_in_over=1,
        striker=SimpleNamespace(full_name="Virat Kohli"),
        non_striker=SimpleNamespace(full_name="Rohit Sharma"),
        bowler=SimpleNamespace(full_name="Pat Cummins"),
        batter_runs=4,
        extra_runs=0,
        total_runs=4,
        extra_type=None,
        wicket_type=None,
        dismissed_player=None
    )

    second_delivery = SimpleNamespace(
        over_number=1,
        ball_in_over=2,
        striker=SimpleNamespace(full_name="Rohit Sharma"),
        non_striker=SimpleNamespace(full_name="Virat Kohli"),
        bowler=SimpleNamespace(full_name="Pat Cummins"),
        batter_runs=0,
        extra_runs=0,
        total_runs=0,
        extra_type=None,
        wicket_type="bowled",
        dismissed_player=SimpleNamespace(full_name="Rohit Sharma")
    )

    commentary_newest = SimpleNamespace(
        commentary_text="A wicket falls."
    )

    commentary_oldest = SimpleNamespace(
        commentary_text="A boundary from Kohli."
    )

    mock_db.execute.side_effect = [
        create_result(single=match),
        create_result(single=innings),
        create_result(items=[second_delivery, first_delivery]),
        create_result(
            items=[commentary_newest, commentary_oldest]
        )
    ]

    result = await get_match_context(mock_db, match.id)

    assert result["match_id"] == str(match.id)
    assert result["match_type"] == "T20"
    assert result["venue"] == "Mumbai"
    assert result["status"] == "live"
    assert result["home_team"] == "India"
    assert result["away_team"] == "Australia"

    innings_result = result["innings"]

    assert innings_result["innings_number"] == 1
    assert innings_result["batting_team"] == "India"
    assert innings_result["bowling_team"] == "Australia"
    assert innings_result["score"] == 12
    assert innings_result["wickets"] == 1
    assert innings_result["overs"] == "1.2"
    assert innings_result["legal_balls"] == 8
    assert innings_result["run_rate"] == 9.0

    deliveries = innings_result["recent_deliveries"]

    assert len(deliveries) == 2
    assert deliveries[0]["striker"] == "Virat Kohli"
    assert deliveries[0]["dismissed_player"] is None
    assert deliveries[1]["striker"] == "Rohit Sharma"
    assert deliveries[1]["wicket_type"] == "bowled"
    assert deliveries[1]["dismissed_player"] == "Rohit Sharma"

    assert result["recent_ai_commentary"] == [
        "A boundary from Kohli.",
        "A wicket falls."
    ]

    assert mock_db.execute.await_count == 4


@pytest.mark.asyncio
async def test_get_match_context_with_zero_legal_balls_and_no_recent_data(
    mock_db
):
    match = create_match()

    innings = SimpleNamespace(
        id=uuid4(),
        innings_number=1,
        batting_team=SimpleNamespace(name="India"),
        bowling_team=SimpleNamespace(name="Australia"),
        total_runs=0,
        wickets=0,
        legal_balls=0
    )

    mock_db.execute.side_effect = [
        create_result(single=match),
        create_result(single=innings),
        create_result(items=[]),
        create_result(items=[])
    ]

    result = await get_match_context(mock_db, match.id)

    assert result["innings"]["overs"] == "0.0"
    assert result["innings"]["run_rate"] == 0.0
    assert result["innings"]["recent_deliveries"] == []
    assert result["recent_ai_commentary"] == []
    assert mock_db.execute.await_count == 4
