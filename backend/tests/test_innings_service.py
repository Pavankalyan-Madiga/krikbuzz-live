from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.services.innings_service import (
    create_innings,
    get_all_innings,
    get_innings_by_id,
    update_innings_score
)


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    db.rollback = AsyncMock()
    return db


def create_result(value=None, items=None):
    result = MagicMock()
    result.scalar_one_or_none.return_value = value
    result.scalars.return_value.all.return_value = (
        items if items is not None else []
    )
    return result


def create_match():
    home_team_id = uuid4()
    away_team_id = uuid4()

    match = SimpleNamespace(
        id=uuid4(),
        home_team_id=home_team_id,
        away_team_id=away_team_id
    )

    return match


def create_innings_data(match):
    return SimpleNamespace(
        match_id=match.id,
        batting_team_id=match.home_team_id,
        bowling_team_id=match.away_team_id,
        innings_number=1
    )


def create_score_data(
    total_runs=100,
    wickets=3,
    legal_balls=60
):
    return SimpleNamespace(
        total_runs=total_runs,
        wickets=wickets,
        legal_balls=legal_balls
    )


def create_innings_record(
    match_id=None,
    total_runs=100,
    wickets=3,
    legal_balls=60
):
    return SimpleNamespace(
        id=uuid4(),
        match_id=match_id or uuid4(),
        batting_team_id=uuid4(),
        bowling_team_id=uuid4(),
        innings_number=1,
        total_runs=total_runs,
        wickets=wickets,
        legal_balls=legal_balls
    )


@pytest.mark.asyncio
async def test_create_innings_successfully(mock_db):
    match = create_match()
    innings_data = create_innings_data(match)

    mock_db.execute.side_effect = [
        create_result(value=match),
        create_result(value=None)
    ]

    result = await create_innings(mock_db, innings_data)

    assert result.match_id == match.id
    assert result.batting_team_id == match.home_team_id
    assert result.bowling_team_id == match.away_team_id
    assert result.innings_number == 1
    assert result.total_runs == 0
    assert result.wickets == 0
    assert result.legal_balls == 0

    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once()
    mock_db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_innings_match_not_found(mock_db):
    innings_data = SimpleNamespace(
        match_id=uuid4(),
        batting_team_id=uuid4(),
        bowling_team_id=uuid4(),
        innings_number=1
    )

    mock_db.execute.return_value = create_result(value=None)

    with pytest.raises(HTTPException) as exc_info:
        await create_innings(mock_db, innings_data)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Match not found"

    mock_db.add.assert_not_called()
    mock_db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_innings_invalid_teams(mock_db):
    match = create_match()

    innings_data = SimpleNamespace(
        match_id=match.id,
        batting_team_id=uuid4(),
        bowling_team_id=uuid4(),
        innings_number=1
    )

    mock_db.execute.return_value = create_result(value=match)

    with pytest.raises(HTTPException) as exc_info:
        await create_innings(mock_db, innings_data)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Batting and bowling teams must be the two teams registered for this match"
    )

    assert mock_db.execute.await_count == 1
    mock_db.add.assert_not_called()
    mock_db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_innings_duplicate_number(mock_db):
    match = create_match()
    innings_data = create_innings_data(match)
    existing_innings = create_innings_record(match.id)

    mock_db.execute.side_effect = [
        create_result(value=match),
        create_result(value=existing_innings)
    ]

    with pytest.raises(HTTPException) as exc_info:
        await create_innings(mock_db, innings_data)

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == (
        "This innings number already exists for the match"
    )

    mock_db.add.assert_not_called()
    mock_db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_innings_integrity_error(mock_db):
    match = create_match()
    innings_data = create_innings_data(match)

    mock_db.execute.side_effect = [
        create_result(value=match),
        create_result(value=None)
    ]

    mock_db.commit.side_effect = IntegrityError(
        "INSERT INTO innings",
        {},
        Exception("Database conflict")
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_innings(mock_db, innings_data)

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == (
        "This innings already exists for the match"
    )

    mock_db.rollback.assert_awaited_once()
    mock_db.refresh.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_innings_database_error(mock_db):
    match = create_match()
    innings_data = create_innings_data(match)

    mock_db.execute.side_effect = [
        create_result(value=match),
        create_result(value=None)
    ]

    mock_db.commit.side_effect = Exception("Database unavailable")

    with pytest.raises(Exception) as exc_info:
        await create_innings(mock_db, innings_data)

    assert str(exc_info.value) == "Database unavailable"
    mock_db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_all_innings(mock_db):
    innings_list = [
        create_innings_record(),
        create_innings_record(),
        create_innings_record()
    ]

    mock_db.execute.return_value = create_result(
        items=innings_list
    )

    result = await get_all_innings(mock_db)

    assert result == innings_list
    assert len(result) == 3
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_all_innings_empty(mock_db):
    mock_db.execute.return_value = create_result(items=[])

    result = await get_all_innings(mock_db)

    assert result == []
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_innings_by_id_successfully(mock_db):
    innings = create_innings_record()

from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.services.innings_service import (
    create_innings,
    get_all_innings,
    get_innings_by_id,
    update_innings_score
)


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    db.rollback = AsyncMock()
    return db


def create_result(value=None, items=None):
    result = MagicMock()
    result.scalar_one_or_none.return_value = value
    result.scalars.return_value.all.return_value = (
        items if items is not None else []
    )
    return result


def create_match():
    home_team_id = uuid4()
    away_team_id = uuid4()

    match = SimpleNamespace(
        id=uuid4(),
        home_team_id=home_team_id,
        away_team_id=away_team_id
    )

    return match


def create_innings_data(match):
    return SimpleNamespace(
        match_id=match.id,
        batting_team_id=match.home_team_id,
        bowling_team_id=match.away_team_id,
        innings_number=1
    )


def create_score_data(
    total_runs=100,
    wickets=3,
    legal_balls=60
):
    return SimpleNamespace(
        total_runs=total_runs,
        wickets=wickets,
        legal_balls=legal_balls
    )


def create_innings_record(
    match_id=None,
    total_runs=100,
    wickets=3,
    legal_balls=60
):
    return SimpleNamespace(
        id=uuid4(),
        match_id=match_id or uuid4(),
        batting_team_id=uuid4(),
        bowling_team_id=uuid4(),
        innings_number=1,
        total_runs=total_runs,
        wickets=wickets,
        legal_balls=legal_balls
    )


@pytest.mark.asyncio
async def test_create_innings_successfully(mock_db):
    match = create_match()
    innings_data = create_innings_data(match)

    mock_db.execute.side_effect = [
        create_result(value=match),
        create_result(value=None)
    ]

    result = await create_innings(mock_db, innings_data)

    assert result.match_id == match.id
    assert result.batting_team_id == match.home_team_id
    assert result.bowling_team_id == match.away_team_id
    assert result.innings_number == 1
    assert result.total_runs == 0
    assert result.wickets == 0
    assert result.legal_balls == 0

    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once()
    mock_db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_innings_match_not_found(mock_db):
    innings_data = SimpleNamespace(
        match_id=uuid4(),
        batting_team_id=uuid4(),
        bowling_team_id=uuid4(),
        innings_number=1
    )

    mock_db.execute.return_value = create_result(value=None)

    with pytest.raises(HTTPException) as exc_info:
        await create_innings(mock_db, innings_data)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Match not found"

    mock_db.add.assert_not_called()
    mock_db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_innings_invalid_teams(mock_db):
    match = create_match()

    innings_data = SimpleNamespace(
        match_id=match.id,
        batting_team_id=uuid4(),
        bowling_team_id=uuid4(),
        innings_number=1
    )

    mock_db.execute.return_value = create_result(value=match)

    with pytest.raises(HTTPException) as exc_info:
        await create_innings(mock_db, innings_data)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Batting and bowling teams must be the two teams registered for this match"
    )

    assert mock_db.execute.await_count == 1
    mock_db.add.assert_not_called()
    mock_db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_innings_duplicate_number(mock_db):
    match = create_match()
    innings_data = create_innings_data(match)
    existing_innings = create_innings_record(match.id)

    mock_db.execute.side_effect = [
        create_result(value=match),
        create_result(value=existing_innings)
    ]

    with pytest.raises(HTTPException) as exc_info:
        await create_innings(mock_db, innings_data)

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == (
        "This innings number already exists for the match"
    )

    mock_db.add.assert_not_called()
    mock_db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_innings_integrity_error(mock_db):
    match = create_match()
    innings_data = create_innings_data(match)

    mock_db.execute.side_effect = [
        create_result(value=match),
        create_result(value=None)
    ]

    mock_db.commit.side_effect = IntegrityError(
        "INSERT INTO innings",
        {},
        Exception("Database conflict")
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_innings(mock_db, innings_data)

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == (
        "This innings already exists for the match"
    )

    mock_db.rollback.assert_awaited_once()
    mock_db.refresh.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_innings_database_error(mock_db):
    match = create_match()
    innings_data = create_innings_data(match)

    mock_db.execute.side_effect = [
        create_result(value=match),
        create_result(value=None)
    ]

    mock_db.commit.side_effect = Exception("Database unavailable")

    with pytest.raises(Exception) as exc_info:
        await create_innings(mock_db, innings_data)

    assert str(exc_info.value) == "Database unavailable"
    mock_db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_all_innings(mock_db):
    innings_list = [
        create_innings_record(),
        create_innings_record(),
        create_innings_record()
    ]

    mock_db.execute.return_value = create_result(
        items=innings_list
    )

    result = await get_all_innings(mock_db)

    assert result == innings_list
    assert len(result) == 3
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_all_innings_empty(mock_db):
    mock_db.execute.return_value = create_result(items=[])

    result = await get_all_innings(mock_db)

    assert result == []
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_innings_by_id_successfully(mock_db):
    innings = create_innings_record()

    mock_db.execute.return_value = create_result(
        value=innings
    )

    result = await get_innings_by_id(
        mock_db,
        innings.id
    )

    assert result == innings
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_innings_by_id_not_found(mock_db):
    innings_id = uuid4()

    mock_db.execute.return_value = create_result(value=None)

    with pytest.raises(HTTPException) as exc_info:
        await get_innings_by_id(mock_db, innings_id)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Innings not found"


@pytest.mark.asyncio
async def test_update_innings_score_successfully(mock_db):
    innings = create_innings_record(
        total_runs=50,
        wickets=1,
        legal_balls=30
    )

    score_data = create_score_data(
        total_runs=150,
        wickets=4,
        legal_balls=90
    )

    mock_db.execute.return_value = create_result(
        value=innings
    )

    result = await update_innings_score(
        mock_db,
        innings.id,
        score_data
    )

    assert result == innings
    assert result.total_runs == 150
    assert result.wickets == 4
    assert result.legal_balls == 90

    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once_with(innings)
    mock_db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_update_innings_score_not_found(mock_db):
    innings_id = uuid4()
    score_data = create_score_data()

    mock_db.execute.return_value = create_result(value=None)

    with pytest.raises(HTTPException) as exc_info:
        await update_innings_score(
            mock_db,
            innings_id,
            score_data
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Innings not found"

    mock_db.commit.assert_not_awaited()
    mock_db.refresh.assert_not_awaited()


@pytest.mark.asyncio
async def test_update_innings_score_database_error(mock_db):
    innings = create_innings_record()
    score_data = create_score_data()

    mock_db.execute.return_value = create_result(
        value=innings
    )

    mock_db.commit.side_effect = Exception("Database update failed")

    with pytest.raises(Exception) as exc_info:
        await update_innings_score(
            mock_db,
            innings.id,
            score_data
        )

    assert str(exc_info.value) == "Database update failed"
    mock_db.rollback.assert_awaited_once()

    mock_db.execute.return_value = create_result(
        value=innings
    )

    result = await get_innings_by_id(
        mock_db,
        innings.id
    )

    assert result == innings
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_innings_by_id_not_found(mock_db):
    innings_id = uuid4()

    mock_db.execute.return_value = create_result(value=None)

    with pytest.raises(HTTPException) as exc_info:
        await get_innings_by_id(mock_db, innings_id)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Innings not found"


@pytest.mark.asyncio
async def test_update_innings_score_successfully(mock_db):
    innings = create_innings_record(
        total_runs=50,
        wickets=1,
        legal_balls=30
    )

    score_data = create_score_data(
        total_runs=150,
        wickets=4,
        legal_balls=90
    )

    mock_db.execute.return_value = create_result(
        value=innings
    )

    result = await update_innings_score(
        mock_db,
        innings.id,
        score_data
    )

    assert result == innings
    assert result.total_runs == 150
    assert result.wickets == 4
    assert result.legal_balls == 90

    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once_with(innings)
    mock_db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_update_innings_score_not_found(mock_db):
    innings_id = uuid4()
    score_data = create_score_data()

    mock_db.execute.return_value = create_result(value=None)

    with pytest.raises(HTTPException) as exc_info:
        await update_innings_score(
            mock_db,
            innings_id,
            score_data
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Innings not found"

    mock_db.commit.assert_not_awaited()
    mock_db.refresh.assert_not_awaited()


@pytest.mark.asyncio
async def test_update_innings_score_database_error(mock_db):
    innings = create_innings_record()
    score_data = create_score_data()

    mock_db.execute.return_value = create_result(
        value=innings
    )

    mock_db.commit.side_effect = Exception("Database update failed")

    with pytest.raises(Exception) as exc_info:
        await update_innings_score(
            mock_db,
            innings.id,
            score_data
        )

    assert str(exc_info.value) == "Database update failed"
    mock_db.rollback.assert_awaited_once()
