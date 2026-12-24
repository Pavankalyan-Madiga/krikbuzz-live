from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from app.services.scoreboard_service import get_match_scoreboard


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.execute = AsyncMock()
    return db


def create_result(first_row=None, rows=None, deliveries=None):
    result = MagicMock()
    result.first.return_value = first_row
    result.all.return_value = rows if rows is not None else []
    result.scalars.return_value.all.return_value = (
        deliveries if deliveries is not None else []
    )
    return result


def create_match_data():
    match = SimpleNamespace(
        id=uuid4(),
        match_type="T20",
        venue="Mumbai",
        status="live",
        start_time=datetime.now(timezone.utc)
    )

    home_team = SimpleNamespace(
        id=uuid4(),
        name="India",
        short_name="IND"
    )

    away_team = SimpleNamespace(
        id=uuid4(),
        name="Australia",
        short_name="AUS"
    )

    return match, home_team, away_team


def create_innings_data(
    innings_number=1,
    total_runs=100,
    wickets=3,
    legal_balls=60,
    total_extras=5
):
    innings = SimpleNamespace(
        id=uuid4(),
        innings_number=innings_number,
        total_runs=total_runs,
        wickets=wickets,
        legal_balls=legal_balls
    )

    batting_team = SimpleNamespace(
        id=uuid4(),
        name="India",
        short_name="IND"
    )

    bowling_team = SimpleNamespace(
        id=uuid4(),
        name="Australia",
        short_name="AUS"
    )

    return innings, batting_team, bowling_team, total_extras


@pytest.mark.asyncio
async def test_get_match_scoreboard_successfully(mock_db):
    match, home_team, away_team = create_match_data()

    innings_row = create_innings_data(
        innings_number=1,
        total_runs=100,
        wickets=3,
        legal_balls=60,
        total_extras=5
    )

    mock_db.execute.side_effect = [
        create_result(
            first_row=(match, home_team, away_team)
        ),
        create_result(
            rows=[innings_row]
        ),
        create_result(
            deliveries=[]
        )
    ]

    result = await get_match_scoreboard(mock_db, match.id)

    assert result.match_id == match.id
    assert result.match_type == match.match_type
    assert result.venue == match.venue
    assert result.status == match.status

    assert result.home_team_id == home_team.id
    assert result.home_team_name == "India"
    assert result.home_team_short_name == "IND"

    assert result.away_team_id == away_team.id
    assert result.away_team_name == "Australia"
    assert result.away_team_short_name == "AUS"

    assert len(result.innings) == 1
    assert result.innings[0].total_runs == 100
    assert result.innings[0].wickets == 3
    assert result.innings[0].overs == "10.0"
    assert result.innings[0].run_rate == 10.0
    assert result.innings[0].total_extras == 5

    assert result.recent_deliveries == []
    assert mock_db.execute.await_count == 3


@pytest.mark.asyncio
async def test_get_match_scoreboard_match_not_found(mock_db):
    match_id = uuid4()

    mock_db.execute.return_value = create_result(
        first_row=None
    )

    with pytest.raises(HTTPException) as exc_info:
        await get_match_scoreboard(mock_db, match_id)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == (
        "Match not found or team information missing"
    )

    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_match_scoreboard_without_innings(mock_db):
    match, home_team, away_team = create_match_data()

    mock_db.execute.side_effect = [
        create_result(
            first_row=(match, home_team, away_team)
        ),
        create_result(rows=[]),
        create_result(deliveries=[])
    ]

    result = await get_match_scoreboard(mock_db, match.id)

    assert result.match_id == match.id
    assert result.innings == []
    assert result.recent_deliveries == []
    assert mock_db.execute.await_count == 3


@pytest.mark.asyncio
async def test_get_match_scoreboard_zero_legal_balls(mock_db):
    match, home_team, away_team = create_match_data()

    innings_row = create_innings_data(
        innings_number=1,
        total_runs=0,
        wickets=0,
        legal_balls=0,
        total_extras=0
    )

    mock_db.execute.side_effect = [
        create_result(
            first_row=(match, home_team, away_team)
        ),
        create_result(rows=[innings_row]),
        create_result(deliveries=[])
    ]

    result = await get_match_scoreboard(mock_db, match.id)

    innings = result.innings[0]

    assert innings.total_runs == 0
    assert innings.wickets == 0
    assert innings.legal_balls == 0
    assert innings.overs == "0.0"
    assert innings.run_rate == 0.0
    assert innings.total_extras == 0


@pytest.mark.asyncio
async def test_get_match_scoreboard_partial_over(mock_db):
    match, home_team, away_team = create_match_data()

    innings_row = create_innings_data(
        innings_number=1,
        total_runs=25,
        wickets=1,
        legal_balls=17,
        total_extras=2
    )

    mock_db.execute.side_effect = [
        create_result(
            first_row=(match, home_team, away_team)
        ),
        create_result(rows=[innings_row]),
        create_result(deliveries=[])
    ]

    result = await get_match_scoreboard(mock_db, match.id)

    innings = result.innings[0]

    assert innings.overs == "2.5"
    assert innings.run_rate == 8.82
    assert innings.total_extras == 2


@pytest.mark.asyncio
async def test_get_match_scoreboard_multiple_innings(mock_db):
    match, home_team, away_team = create_match_data()

    first_innings = create_innings_data(
        innings_number=1,
        total_runs=150,
        wickets=5,
        legal_balls=120,
        total_extras=8
    )

    second_innings = create_innings_data(
        innings_number=2,
        total_runs=75,
        wickets=2,
        legal_balls=60,
        total_extras=3
    )

    mock_db.execute.side_effect = [
        create_result(
            first_row=(match, home_team, away_team)
        ),
        create_result(
            rows=[first_innings, second_innings]
        ),
        create_result(deliveries=[])
    ]

    result = await get_match_scoreboard(mock_db, match.id)

    assert len(result.innings) == 2

    assert result.innings[0].innings_number == 1
    assert result.innings[0].total_runs == 150
    assert result.innings[0].overs == "20.0"

    assert result.innings[1].innings_number == 2
    assert result.innings[1].total_runs == 75
    assert result.innings[1].overs == "10.0"


@pytest.mark.asyncio
async def test_get_match_scoreboard_recent_deliveries_reversed(mock_db):
    match, home_team, away_team = create_match_data()

    delivery_one = SimpleNamespace(
        id=uuid4(),
        innings_id=uuid4(),
        delivery_number=1,
        over_number=0,
        ball_in_over=1,
        striker_id=uuid4(),
        non_striker_id=uuid4(),
        bowler_id=uuid4(),
        batter_runs=1,
        extra_runs=0,
        extra_type=None,
        total_runs=1,
        is_legal=True,
        wicket_type=None,
        dismissed_player_id=None,
        created_at=datetime.now(timezone.utc)
    )

    delivery_two = SimpleNamespace(
        id=uuid4(),
        innings_id=delivery_one.innings_id,
        delivery_number=2,
        over_number=0,
        ball_in_over=2,
        striker_id=delivery_one.striker_id,
        non_striker_id=delivery_one.non_striker_id,
        bowler_id=delivery_one.bowler_id,
        batter_runs=4,
        extra_runs=0,
        extra_type=None,
        total_runs=4,
        is_legal=True,
        wicket_type=None,
        dismissed_player_id=None,
        created_at=datetime.now(timezone.utc)
    )

    mock_db.execute.side_effect = [
        create_result(
            first_row=(match, home_team, away_team)
        ),
        create_result(rows=[]),
        create_result(
            deliveries=[delivery_two, delivery_one]
        )
    ]

    result = await get_match_scoreboard(mock_db, match.id)

    assert len(result.recent_deliveries) == 2
    assert result.recent_deliveries[0].id == delivery_one.id
    assert result.recent_deliveries[1].id == delivery_two.id
