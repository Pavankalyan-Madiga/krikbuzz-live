from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from app.services.team_service import (
    create_team,
    get_all_teams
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


def create_team_data():
    return SimpleNamespace(
        name="  India  ",
        short_name=" ind ",
        country="  India  ",
        logo_url="https://example.com/india.png"
    )


@pytest.mark.asyncio
async def test_create_team_successfully(mock_db):
    team_data = create_team_data()

    mock_db.execute.return_value = create_result(value=None)

    result = await create_team(mock_db, team_data)

    assert result.name == "India"
    assert result.short_name == "IND"
    assert result.country == "India"
    assert result.logo_url == "https://example.com/india.png"

    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_team_duplicate_name(mock_db):
    team_data = create_team_data()
    existing_team = SimpleNamespace(
        id=uuid4(),
        name="India",
        short_name="IND"
    )

    mock_db.execute.return_value = create_result(
        value=existing_team
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_team(mock_db, team_data)

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == (
        "Team name or short name already exists"
    )

    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_team_duplicate_short_name(mock_db):
    team_data = SimpleNamespace(
        name="Bharat",
        short_name=" ind ",
        country="India",
        logo_url=None
    )

    existing_team = SimpleNamespace(
        id=uuid4(),
        name="India",
        short_name="IND"
    )

    mock_db.execute.return_value = create_result(
        value=existing_team
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_team(mock_db, team_data)

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == (
        "Team name or short name already exists"
    )

    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_team_without_logo(mock_db):
    team_data = SimpleNamespace(
        name="Australia",
        short_name="aus",
        country="Australia",
        logo_url=None
    )

    mock_db.execute.return_value = create_result(value=None)

    result = await create_team(mock_db, team_data)

    assert result.name == "Australia"
    assert result.short_name == "AUS"
    assert result.country == "Australia"
    assert result.logo_url is None

    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_all_teams(mock_db):
    teams = [
        SimpleNamespace(
            id=uuid4(),
            name="Australia",
            short_name="AUS"
        ),
        SimpleNamespace(
            id=uuid4(),
            name="India",
            short_name="IND"
        ),
        SimpleNamespace(
            id=uuid4(),
            name="England",
            short_name="ENG"
        )
    ]

    mock_db.execute.return_value = create_result(
        items=teams
    )

    result = await get_all_teams(mock_db)

    assert result == teams
    assert len(result) == 3
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_all_teams_empty(mock_db):
    mock_db.execute.return_value = create_result(items=[])

    result = await get_all_teams(mock_db)

    assert result == []
    mock_db.execute.assert_awaited_once()
