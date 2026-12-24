from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.services import delivery_service
from app.services.delivery_service import (
    create_delivery,
    get_all_deliveries,
    get_delivery_by_id,
    get_deliveries_by_innings
)
from app.services.websocket_manager import manager


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.execute = AsyncMock()
    db.flush = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    db.rollback = AsyncMock()
    return db


def create_result(value=None, scalar=None, items=None):
    result = MagicMock()
    result.scalar_one_or_none.return_value = value
    result.scalar_one.return_value = scalar
    result.scalars.return_value.all.return_value = (
        items if items is not None else []
    )
    return result


def create_delivery_data(
    innings_id,
    striker_id,
    non_striker_id,
    bowler_id,
    batter_runs=1,
    extra_runs=0,
    extra_type=None,
    wicket_type=None,
    dismissed_player_id=None
):
    return SimpleNamespace(
        innings_id=innings_id,
        striker_id=striker_id,
        non_striker_id=non_striker_id,
        bowler_id=bowler_id,
        batter_runs=batter_runs,
        extra_runs=extra_runs,
        extra_type=extra_type,
        wicket_type=wicket_type,
        dismissed_player_id=dismissed_player_id
    )


def create_innings(match_id, legal_balls=0, wickets=0):
    return SimpleNamespace(
        id=uuid4(),
        match_id=match_id,
        batting_team_id=uuid4(),
        bowling_team_id=uuid4(),
        total_runs=0,
        wickets=wickets,
        legal_balls=legal_balls
    )


def create_players(innings):
    return [
        SimpleNamespace(
            id=uuid4(),
            team_id=innings.batting_team_id,
            full_name="Striker"
        ),
        SimpleNamespace(
            id=uuid4(),
            team_id=innings.batting_team_id,
            full_name="Non Striker"
        ),
        SimpleNamespace(
            id=uuid4(),
            team_id=innings.bowling_team_id,
            full_name="Bowler"
        )
    ]


def create_teams(innings):
    return [
        SimpleNamespace(
            id=innings.batting_team_id,
            name="India"
        ),
        SimpleNamespace(
            id=innings.bowling_team_id,
            name="Australia"
        )
    ]


def configure_successful_delivery(
    mock_db,
    innings,
    players,
    teams,
    last_delivery_number=None,
    last_event_number=None
):
    match = SimpleNamespace(id=innings.match_id)

    mock_db.execute.side_effect = [
        create_result(value=innings),
        create_result(value=match),
        create_result(value=innings),
        create_result(items=players),
        create_result(items=teams),
        create_result(scalar=last_delivery_number),
        create_result(scalar=last_event_number)
    ]

    def assign_delivery_id():
        delivery = mock_db.add.call_args_list[0].args[0]
        delivery.id = uuid4()

    mock_db.flush.side_effect = assign_delivery_id

    def set_created_at(instance):
        if hasattr(instance, "event_type"):
            instance.created_at = datetime.now(timezone.utc)

    mock_db.refresh.side_effect = set_created_at

    return match


@pytest.mark.asyncio
async def test_create_delivery_successfully(mock_db, monkeypatch):
    match_id = uuid4()
    innings = create_innings(match_id)
    players = create_players(innings)
    teams = create_teams(innings)

    delivery_data = create_delivery_data(
        innings.id,
        players[0].id,
        players[1].id,
        players[2].id,
        batter_runs=4
    )

    configure_successful_delivery(
        mock_db,
        innings,
        players,
        teams
    )

    broadcast_mock = AsyncMock()
    commentary_mock = AsyncMock()

    monkeypatch.setattr(manager, "broadcast", broadcast_mock)
    monkeypatch.setattr(
        delivery_service,
        "save_and_broadcast_commentary",
        commentary_mock
    )

    result = await create_delivery(mock_db, delivery_data)

    assert result.innings_id == innings.id
    assert result.delivery_number == 1
    assert result.over_number == 0
    assert result.ball_in_over == 1
    assert result.batter_runs == 4
    assert result.total_runs == 4
    assert result.is_legal is True

    assert innings.total_runs == 4
    assert innings.legal_balls == 1
    assert innings.wickets == 0

    assert mock_db.commit.await_count == 1
    assert mock_db.refresh.await_count == 2
    broadcast_mock.assert_awaited_once()
    commentary_mock.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_delivery_innings_not_found(mock_db):
    mock_db.execute.return_value = create_result(value=None)

    delivery_data = create_delivery_data(
        uuid4(),
        uuid4(),
        uuid4(),
        uuid4()
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_delivery(mock_db, delivery_data)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Innings not found"
    mock_db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_delivery_match_not_found(mock_db):
    innings = create_innings(uuid4())

    mock_db.execute.side_effect = [
        create_result(value=innings),
        create_result(value=None)
    ]

    delivery_data = create_delivery_data(
        innings.id,
        uuid4(),
        uuid4(),
        uuid4()
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_delivery(mock_db, delivery_data)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Match not found"
    mock_db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_delivery_all_out_innings(mock_db):
    innings = create_innings(uuid4(), wickets=10)
    match = SimpleNamespace(id=innings.match_id)

    mock_db.execute.side_effect = [
        create_result(value=innings),
        create_result(value=match),
        create_result(value=innings)
    ]

    delivery_data = create_delivery_data(
        innings.id,
        uuid4(),
        uuid4(),
        uuid4()
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_delivery(mock_db, delivery_data)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Cannot record delivery because innings is all out"
    )
    mock_db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_delivery_players_not_found(mock_db):
    innings = create_innings(uuid4())
    match = SimpleNamespace(id=innings.match_id)

    mock_db.execute.side_effect = [
        create_result(value=innings),
        create_result(value=match),
        create_result(value=innings),
        create_result(items=[])
    ]

    delivery_data = create_delivery_data(
        innings.id,
        uuid4(),
        uuid4(),
        uuid4()
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_delivery(mock_db, delivery_data)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "One or more players were not found"
    mock_db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_delivery_striker_wrong_team(mock_db):
    innings = create_innings(uuid4())
    match = SimpleNamespace(id=innings.match_id)
    players = create_players(innings)

    players[0].team_id = uuid4()

    mock_db.execute.side_effect = [
        create_result(value=innings),
        create_result(value=match),
        create_result(value=innings),
        create_result(items=players)
    ]

    delivery_data = create_delivery_data(
        innings.id,
        players[0].id,
        players[1].id,
        players[2].id
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_delivery(mock_db, delivery_data)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Striker does not belong to the batting team"
    )
    mock_db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_delivery_non_striker_wrong_team(mock_db):
    innings = create_innings(uuid4())
    match = SimpleNamespace(id=innings.match_id)
    players = create_players(innings)

    players[1].team_id = uuid4()

    mock_db.execute.side_effect = [
        create_result(value=innings),
        create_result(value=match),
        create_result(value=innings),
        create_result(items=players)
    ]

    delivery_data = create_delivery_data(
        innings.id,
        players[0].id,
        players[1].id,
        players[2].id
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_delivery(mock_db, delivery_data)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Non-striker does not belong to the batting team"
    )


@pytest.mark.asyncio
async def test_create_delivery_bowler_wrong_team(mock_db):
    innings = create_innings(uuid4())
    match = SimpleNamespace(id=innings.match_id)
    players = create_players(innings)

    players[2].team_id = uuid4()

    mock_db.execute.side_effect = [
        create_result(value=innings),
        create_result(value=match),
        create_result(value=innings),
        create_result(items=players)
    ]

    delivery_data = create_delivery_data(
        innings.id,
        players[0].id,
        players[1].id,
        players[2].id
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_delivery(mock_db, delivery_data)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Bowler does not belong to the bowling team"
    )


@pytest.mark.asyncio
async def test_create_delivery_invalid_dismissed_player(mock_db):
    innings = create_innings(uuid4())
    match = SimpleNamespace(id=innings.match_id)
    players = create_players(innings)

    dismissed_player_id = uuid4()

    mock_db.execute.side_effect = [
        create_result(value=innings),
        create_result(value=match),
        create_result(value=innings),
        create_result(items=players)
    ]

    delivery_data = create_delivery_data(
        innings.id,
        players[0].id,
        players[1].id,
        players[2].id,
        wicket_type="bowled",
        dismissed_player_id=dismissed_player_id
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_delivery(mock_db, delivery_data)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Dismissed player must be the striker or non-striker"
    )


@pytest.mark.asyncio
async def test_create_delivery_teams_not_found(mock_db):
    innings = create_innings(uuid4())
    match = SimpleNamespace(id=innings.match_id)
    players = create_players(innings)

    mock_db.execute.side_effect = [
        create_result(value=innings),
        create_result(value=match),
        create_result(value=innings),
        create_result(items=players),
        create_result(items=[])
    ]

    delivery_data = create_delivery_data(
        innings.id,
        players[0].id,
        players[1].id,
        players[2].id
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_delivery(mock_db, delivery_data)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == (
        "Batting team or bowling team not found"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "extra_type, expected_legal",
    [
        ("wide", False),
        ("no_ball", False),
        ("bye", True),
        (None, True)
    ]
)
async def test_create_delivery_extra_type_legality(
    mock_db,
    monkeypatch,
    extra_type,
    expected_legal
):
    innings = create_innings(uuid4())
    players = create_players(innings)
    teams = create_teams(innings)

    delivery_data = create_delivery_data(
        innings.id,
        players[0].id,
        players[1].id,
        players[2].id,
        batter_runs=0,
        extra_runs=1,
        extra_type=extra_type
    )

    configure_successful_delivery(
        mock_db,
        innings,
        players,
        teams
    )

    monkeypatch.setattr(manager, "broadcast", AsyncMock())
    monkeypatch.setattr(
        delivery_service,
        "save_and_broadcast_commentary",
        AsyncMock()
    )

    result = await create_delivery(mock_db, delivery_data)

    assert result.is_legal is expected_legal
    assert innings.total_runs == 1

    if expected_legal:
        assert innings.legal_balls == 1
    else:
        assert innings.legal_balls == 0


@pytest.mark.asyncio
async def test_create_delivery_wicket_updates_innings(
    mock_db,
    monkeypatch
):
    innings = create_innings(uuid4())
    players = create_players(innings)
    teams = create_teams(innings)

    delivery_data = create_delivery_data(
        innings.id,
        players[0].id,
        players[1].id,
        players[2].id,
        batter_runs=0,
        wicket_type="bowled",
        dismissed_player_id=players[0].id
    )

    configure_successful_delivery(
        mock_db,
        innings,
        players,
        teams
    )

    monkeypatch.setattr(manager, "broadcast", AsyncMock())
    monkeypatch.setattr(
        delivery_service,
        "save_and_broadcast_commentary",
        AsyncMock()
    )

    result = await create_delivery(mock_db, delivery_data)

    assert result.wicket_type == "bowled"
    assert innings.wickets == 1
    assert innings.legal_balls == 1


@pytest.mark.asyncio
async def test_create_delivery_integrity_error(
    mock_db,
    monkeypatch
):
    innings = create_innings(uuid4())
    players = create_players(innings)
    teams = create_teams(innings)

    delivery_data = create_delivery_data(
        innings.id,
        players[0].id,
        players[1].id,
        players[2].id
    )

    configure_successful_delivery(
        mock_db,
        innings,
        players,
        teams
    )

    mock_db.commit.side_effect = IntegrityError(
        "INSERT INTO deliveries",
        {},
        Exception("Database conflict")
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_delivery(mock_db, delivery_data)

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == (
        "Delivery could not be recorded because of a database conflict"
    )

    mock_db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_delivery_prediction_settlement_failure(
    mock_db,
    monkeypatch
):
    innings = create_innings(uuid4(), legal_balls=5)
    players = create_players(innings)
    teams = create_teams(innings)

    delivery_data = create_delivery_data(
        innings.id,
        players[0].id,
        players[1].id,
        players[2].id
    )

    configure_successful_delivery(
        mock_db,
        innings,
        players,
        teams
    )

    broadcast_mock = AsyncMock()
    settlement_mock = AsyncMock(
        side_effect=Exception("Settlement failed")
    )
    commentary_mock = AsyncMock()

    monkeypatch.setattr(manager, "broadcast", broadcast_mock)
    monkeypatch.setattr(
        delivery_service,
        "settle_over_predictions",
        settlement_mock
    )
    monkeypatch.setattr(
        delivery_service,
        "save_and_broadcast_commentary",
        commentary_mock
    )

    result = await create_delivery(mock_db, delivery_data)

    assert result is not None
    settlement_mock.assert_awaited_once()
    commentary_mock.assert_awaited_once()
    assert mock_db.rollback.await_count == 1


@pytest.mark.asyncio
async def test_create_delivery_commentary_failure(
    mock_db,
    monkeypatch
):
    innings = create_innings(uuid4())
    players = create_players(innings)
    teams = create_teams(innings)

    delivery_data = create_delivery_data(
        innings.id,
        players[0].id,
        players[1].id,
        players[2].id
    )

    configure_successful_delivery(
        mock_db,
        innings,
        players,
        teams
    )

    monkeypatch.setattr(manager, "broadcast", AsyncMock())
    monkeypatch.setattr(
        delivery_service,
        "save_and_broadcast_commentary",
        AsyncMock(side_effect=Exception("Commentary failed"))
    )

    result = await create_delivery(mock_db, delivery_data)

    assert result is not None
    mock_db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_all_deliveries(mock_db):
    deliveries = [
        SimpleNamespace(id=uuid4()),
        SimpleNamespace(id=uuid4())
    ]

    mock_db.execute.return_value = create_result(items=deliveries)

    result = await get_all_deliveries(mock_db)

    assert result == deliveries
    mock_db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_delivery_by_id_successfully(mock_db):
    delivery = SimpleNamespace(id=uuid4())

    mock_db.execute.return_value = create_result(value=delivery)

    result = await get_delivery_by_id(
        mock_db,
        delivery.id
    )

    assert result == delivery


@pytest.mark.asyncio
async def test_get_delivery_by_id_not_found(mock_db):
    mock_db.execute.return_value = create_result(value=None)

    with pytest.raises(HTTPException) as exc_info:
        await get_delivery_by_id(
            mock_db,
            uuid4()
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Delivery not found"


@pytest.mark.asyncio
async def test_get_deliveries_by_innings_successfully(mock_db):
    innings_id = uuid4()
    innings = SimpleNamespace(id=innings_id)

    deliveries = [
        SimpleNamespace(id=uuid4(), innings_id=innings_id),
        SimpleNamespace(id=uuid4(), innings_id=innings_id)
    ]

    mock_db.execute.side_effect = [
        create_result(value=innings),
        create_result(items=deliveries)
    ]

    result = await get_deliveries_by_innings(
        mock_db,
        innings_id
    )

    assert result == deliveries
    assert len(result) == 2


@pytest.mark.asyncio
async def test_get_deliveries_by_innings_not_found(mock_db):
    mock_db.execute.return_value = create_result(value=None)

    with pytest.raises(HTTPException) as exc_info:
        await get_deliveries_by_innings(
            mock_db,
            uuid4()
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Innings not found"
