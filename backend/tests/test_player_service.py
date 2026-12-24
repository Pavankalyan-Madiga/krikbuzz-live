from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from app.services.player_service import (
    create_player,
    get_all_players,
    get_players_by_team
)


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    return db


def create_result(value=None, items=None):
    result = MagicMock()
    result.scalar_one_or_none.return_value = value
    result.scalars.return_value.all.return_value = (
        items if items is not None else []
    )
    return result


def create_player_data(team_id=None):
    return SimpleNamespace(
        team_id=team_id or uuid4(),
        full_name="  Virat Kohli  ",
        role="  Batter  ",
        batting_style="Right-hand bat",
        bowling_style="Right-arm medium",
        jersey_number=18
    )


@pytest.mark.asyncio
async def test_create_player_successfully(mock_db):
    player_data = create_player_data()
    team = SimpleNamespace(id=player_data.team_id)

    mock_db.execute.return_value = create_result(value=team)

    result = await create_player(mock_db, player_data)

    assert result.team_id == player_data.team_id
    assert result.full_name == "Virat Kohli"
    assert result.role == "Batter"
    assert result.batting_style == "Right-hand bat"
    assert result.bowling_style == "Right-arm medium"
    assert result.jersey_number == 18

    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_player_team_not_found(mock_db):
    player_data = create_player_data()

    mock_db.execute.return_value = create_result(value=None)

    with pytest.raises(HTTPException) as exc_info:
        await create_player(mock_db, player_data)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Team not found"

    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_player_without_optional_styles(mock_db):
    player_data = SimpleNamespace(
        team_id=uuid4(),
        full_name="  Rohit Sharma  ",
        role="  Batter  ",
        batting_style=None,
        bowling_style=None,
        jersey_number=None
    )

    team = SimpleNamespace(id=player_data.team_id)

    mock_db.execute.return_value = create_result(value=team)

    result = await create_player(mock_db, player_data)

    assert result.full_name == "Rohit Sharma"
    assert result.role == "Batter"
    assert result.batting_style is None
    assert result.bowling_style is None
    assert result.jersey_number is None

    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_all_players(mock_db):
    players = [
        SimpleNamespace(
            id=uuid4(),
            full_name="Virat Kohli"
        ),
        SimpleNamespace(
            id=uuid4(),
            full_name="Rohit Sharma"
        ),
        SimpleNamespace(
            id=uuid4(),
            full_name="Jasprit Bumrah"
        )
    ]

    mock_db.execute.return_value = create_result(items=players)

    result = await get_all_players(mock_db)

    assert result == players
    assert len(result) == 3
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_all_players_empty(mock_db):
    mock_db.execute.return_value = create_result(items=[])

    result = await get_all_players(mock_db)

    assert result == []
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_players_by_team_successfully(mock_db):
    team_id = uuid4()

    team = SimpleNamespace(id=team_id)

    players = [
        SimpleNamespace(
            id=uuid4(),
            team_id=team_id,
            full_name="Virat Kohli"
        ),
        SimpleNamespace(
            id=uuid4(),
            team_id=team_id,
            full_name="Rohit Sharma"
        )
    ]

    mock_db.execute.side_effect = [
        create_result(value=team),
        create_result(items=players)
    ]

    result = await get_players_by_team(mock_db, team_id)

    assert result == players
    assert len(result) == 2
    assert all(player.team_id == team_id for player in result)

    assert mock_db.execute.await_count == 2


@pytest.mark.asyncio
async def test_get_players_by_team_empty(mock_db):
    team_id = uuid4()
    team = SimpleNamespace(id=team_id)

    mock_db.execute.side_effect = [
        create_result(value=team),
        create_result(items=[])
    ]

    result = await get_players_by_team(mock_db, team_id)

    assert result == []
    assert mock_db.execute.await_count == 2


@pytest.mark.asyncio
async def test_get_players_by_team_not_found(mock_db):
    team_id = uuid4()

    mock_db.execute.return_value = create_result(value=None)

    with pytest.raises(HTTPException) as exc_info:
        await get_players_by_team(mock_db, team_id)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Team not found"

    assert mock_db.execute.await_count == 1
