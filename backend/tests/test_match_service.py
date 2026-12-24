from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from app.services.match_service import (
    create_match,
    get_all_matches,
    get_match_by_id,
    update_match_status
)


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    db.rollback = AsyncMock()
    return db


def create_result(value=None, teams=None):
    result = MagicMock()
    result.scalar_one_or_none.return_value = value
    result.scalars.return_value.all.return_value = (
        teams if teams is not None else []
    )
    return result


def create_match_data():
    return SimpleNamespace(
        home_team_id=uuid4(),
        away_team_id=uuid4(),
        match_type="T20",
        venue="Hyderabad",
        start_time=None
    )


def create_match_record():
    return SimpleNamespace(
        id=uuid4(),
        home_team_id=uuid4(),
        away_team_id=uuid4(),
        match_type="T20",
        venue="Hyderabad",
        status="scheduled",
        start_time=None
    )


@pytest.mark.asyncio
async def test_create_match_successfully(mock_db):
    match_data = create_match_data()

    teams = [
        SimpleNamespace(id=match_data.home_team_id),
        SimpleNamespace(id=match_data.away_team_id)
    ]

    mock_db.execute.return_value = create_result(teams=teams)

    result = await create_match(mock_db, match_data)

    assert result.home_team_id == match_data.home_team_id
    assert result.away_team_id == match_data.away_team_id
    assert result.match_type == "T20"
    assert result.venue == "Hyderabad"
    assert result.status == "scheduled"

    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once()
    mock_db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_match_same_teams(mock_db):
    team_id = uuid4()

    match_data = SimpleNamespace(
        home_team_id=team_id,
        away_team_id=team_id,
        match_type="T20",
        venue="Hyderabad",
        start_time=None
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_match(mock_db, match_data)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Home and away teams cannot be the same"
    )

    mock_db.execute.assert_not_awaited()
    mock_db.add.assert_not_called()


@pytest.mark.asyncio
async def test_create_match_teams_not_found(mock_db):
    match_data = create_match_data()

    teams = [
        SimpleNamespace(id=match_data.home_team_id)
    ]

    mock_db.execute.return_value = create_result(teams=teams)

    with pytest.raises(HTTPException) as exc_info:
        await create_match(mock_db, match_data)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == (
        "One or both teams were not found"
    )

    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_match_database_error(mock_db):
    match_data = create_match_data()

    teams = [
        SimpleNamespace(id=match_data.home_team_id),
        SimpleNamespace(id=match_data.away_team_id)
    ]

    mock_db.execute.return_value = create_result(teams=teams)
    mock_db.commit.side_effect = Exception("Database unavailable")

    with pytest.raises(Exception) as exc_info:
        await create_match(mock_db, match_data)

    assert str(exc_info.value) == "Database unavailable"
    mock_db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_all_matches(mock_db):
    match_rows = [
        {
            "id": uuid4(),
            "home_team_name": "India",
            "away_team_name": "Australia",
            "match_type": "T20",
            "venue": "Hyderabad",
            "status": "scheduled"
        },
        {
            "id": uuid4(),
            "home_team_name": "England",
            "away_team_name": "Pakistan",
            "match_type": "ODI",
            "venue": "Mumbai",
            "status": "live"
        }
    ]

    result_mock = MagicMock()
    result_mock.mappings.return_value.all.return_value = match_rows
    mock_db.execute.return_value = result_mock

    result = await get_all_matches(mock_db)

    assert result == match_rows
    assert len(result) == 2
    assert result[0]["home_team_name"] == "India"
    assert result[1]["away_team_name"] == "Pakistan"

    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_all_matches_empty(mock_db):
    result_mock = MagicMock()
    result_mock.mappings.return_value.all.return_value = []
    mock_db.execute.return_value = result_mock

    result = await get_all_matches(mock_db)

    assert result == []
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_match_by_id_successfully(mock_db):
    match = create_match_record()

    mock_db.execute.return_value = create_result(value=match)

    result = await get_match_by_id(mock_db, match.id)

    assert result == match
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_match_by_id_not_found(mock_db):
    match_id = uuid4()

    mock_db.execute.return_value = create_result(value=None)

    with pytest.raises(HTTPException) as exc_info:
        await get_match_by_id(mock_db, match_id)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Match not found"


@pytest.mark.asyncio
async def test_update_match_status_successfully(mock_db):
    match = create_match_record()

    mock_db.execute.return_value = create_result(value=match)

    result = await update_match_status(
        mock_db,
        match.id,
        "live"
    )

    assert result == match
    assert result.status == "live"

    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once_with(match)
    mock_db.rollback.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "new_status",
    ["invalid", "pending", "finished", ""]
)
async def test_update_match_status_invalid(mock_db, new_status):
    match = create_match_record()

    mock_db.execute.return_value = create_result(value=match)

    with pytest.raises(HTTPException) as exc_info:
        await update_match_status(
            mock_db,
            match.id,
            new_status
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "Invalid match status"

    assert match.status == "scheduled"
    mock_db.commit.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "new_status",
    ["scheduled", "live", "completed", "abandoned"]
)
async def test_update_match_status_all_allowed_values(mock_db, new_status):
    match = create_match_record()

    mock_db.execute.return_value = create_result(value=match)

    result = await update_match_status(
        mock_db,
        match.id,
        new_status
    )

    assert result.status == new_status
    mock_db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_update_match_status_not_found(mock_db):
    match_id = uuid4()

    mock_db.execute.return_value = create_result(value=None)

    with pytest.raises(HTTPException) as exc_info:
        await update_match_status(
            mock_db,
            match_id,
            "live"
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Match not found"

    mock_db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_update_match_status_database_error(mock_db):
    match = create_match_record()

    mock_db.execute.return_value = create_result(value=match)
    mock_db.commit.side_effect = Exception("Database update failed")

    with pytest.raises(Exception) as exc_info:
        await update_match_status(
            mock_db,
            match.id,
            "live"
        )

    assert str(exc_info.value) == "Database update failed"
    assert match.status == "live"
    mock_db.rollback.assert_awaited_once()
