import random
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4, UUID

import pytest
from fastapi import HTTPException

from app.services import simulator_service


def make_result(single=None, items=None):
    result = MagicMock()
    result.scalar_one_or_none.return_value = single
    result.scalars.return_value.all.return_value = items or []
    return result


def make_db(results):
    db = MagicMock()
    db.execute = AsyncMock(side_effect=results)
    db.add = MagicMock()
    db.flush = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    return db


def make_player():
    return SimpleNamespace(id=uuid4(), full_name="Player")


def make_match():
    return SimpleNamespace(id=uuid4(), status="live")


def make_innings(number=1):
    return SimpleNamespace(
        id=uuid4(),
        match_id=uuid4(),
        innings_number=number,
        batting_team_id=uuid4(),
        bowling_team_id=uuid4(),
        total_runs=0,
        wickets=0,
        legal_balls=0
    )


def make_state(innings, data=None):
    return SimpleNamespace(
        match_id=innings.match_id,
        current_innings_id=innings.id,
        simulator_data=data or {},
        next_delivery_number=1,
        is_running=True
    )


def valid_simulator_data():
    batting_order = [str(uuid4()) for _ in range(11)]
    bowling_order = [str(uuid4()) for _ in range(11)]

    return {
        "batting_order": batting_order,
        "bowling_order": bowling_order,
        "striker_id": batting_order[0],
        "non_striker_id": batting_order[1],
        "next_batter_index": 2,
        "current_bowler_index": 0,
        "dismissed_player_ids": []
    }


def make_delivery():
    return SimpleNamespace(id=uuid4(), delivery_number=1)


def delivery_results(state, match, innings, previous=None):
    results = [
        make_result(state),
        make_result(match),
        make_result(innings)
    ]

    if innings.innings_number == 2:
        results.append(make_result(previous))

    return results


def test_get_player_id_successfully():
    player_id = uuid4()

    result = simulator_service.get_player_id(
        {"striker_id": str(player_id)},
        "striker_id"
    )

    assert result == player_id


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"striker_id": None},
        {"striker_id": ""}
    ]
)
def test_get_player_id_missing_value(data):
    with pytest.raises(HTTPException) as exc:
        simulator_service.get_player_id(data, "striker_id")

    assert exc.value.status_code == 400
    assert exc.value.detail == (
        "Simulator configuration is missing: striker_id"
    )


@pytest.mark.parametrize(
    "invalid_value",
    ["invalid-uuid", 12345]
)
def test_get_player_id_invalid_value(invalid_value):
    with pytest.raises(HTTPException) as exc:
        simulator_service.get_player_id(
            {"striker_id": invalid_value},
            "striker_id"
        )

    assert exc.value.status_code == 400
    assert exc.value.detail == "Invalid player ID: striker_id"


@pytest.mark.asyncio
async def test_finish_match_second_innings_wins_by_wickets():
    db = make_db([])
    match = make_match()
    first = make_innings(1)
    second = make_innings(2)

    first.total_runs = 150
    second.total_runs = 151
    second.wickets = 4

    state = make_state(first, {"existing": "value"})

    await simulator_service.finish_match(
        db, match, state, first, second
    )

    result = state.simulator_data["match_result"]

    assert result["winner_team_id"] == str(second.batting_team_id)
    assert result["result"] == "won by wickets"
    assert result["margin"] == 6
    assert state.is_running is False
    assert match.status == "completed"
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_finish_match_first_innings_wins_by_runs():
    db = make_db([])
    match = make_match()
    first = make_innings(1)
    second = make_innings(2)

    first.total_runs = 180
    second.total_runs = 150

    state = make_state(first)

    await simulator_service.finish_match(
        db, match, state, first, second
    )

    result = state.simulator_data["match_result"]

    assert result["winner_team_id"] == str(first.batting_team_id)
    assert result["result"] == "won by runs"
    assert result["margin"] == 30


@pytest.mark.asyncio
async def test_finish_match_tie():
    db = make_db([])
    match = make_match()
    first = make_innings(1)
    second = make_innings(2)

    first.total_runs = 150
    second.total_runs = 150

    state = make_state(first)

    await simulator_service.finish_match(
        db, match, state, first, second
    )

    result = state.simulator_data["match_result"]

    assert result["winner_team_id"] is None
    assert result["result"] == "tie"
    assert result["margin"] == 0


@pytest.mark.asyncio
async def test_start_second_innings_successfully():
    db = make_db([
        make_result(None),
        make_result(items=[make_player() for _ in range(11)]),
        make_result(items=[make_player() for _ in range(11)])
    ])

    match = make_match()
    first = make_innings(1)
    first.total_runs = 175
    state = make_state(first)

    await simulator_service.start_second_innings(
        db, match, state, first
    )

    second = db.add.call_args.args[0]

    assert second.innings_number == 2
    assert second.batting_team_id == first.bowling_team_id
    assert second.bowling_team_id == first.batting_team_id
    assert second.total_runs == 0
    assert second.wickets == 0
    assert second.legal_balls == 0

    assert state.current_innings_id == second.id
    assert state.next_delivery_number == 1
    assert state.is_running is True
    assert state.simulator_data["target_runs"] == 176
    assert len(state.simulator_data["batting_order"]) == 11
    assert len(state.simulator_data["bowling_order"]) == 11
    assert match.status == "live"

    db.flush.assert_awaited_once()
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_start_second_innings_already_exists():
    existing = make_innings(2)
    db = make_db([make_result(existing)])

    first = make_innings(1)

    with pytest.raises(HTTPException) as exc:
        await simulator_service.start_second_innings(
            db,
            make_match(),
            make_state(first),
            first
        )

    assert exc.value.status_code == 409
    assert exc.value.detail == "Second innings already exists"


@pytest.mark.asyncio
async def test_start_second_innings_invalid_batting_team():
    db = make_db([
        make_result(None),
        make_result(items=[make_player() for _ in range(10)]),
        make_result(items=[make_player() for _ in range(11)])
    ])

    first = make_innings(1)

    with pytest.raises(HTTPException) as exc:
        await simulator_service.start_second_innings(
            db,
            make_match(),
            make_state(first),
            first
        )

    assert exc.value.status_code == 400
    assert exc.value.detail == (
        "Second innings batting team must have 11 players"
    )


@pytest.mark.asyncio
async def test_start_second_innings_insufficient_bowlers():
    db = make_db([
        make_result(None),
        make_result(items=[make_player() for _ in range(11)]),
        make_result(items=[make_player()])
    ])

    first = make_innings(1)

    with pytest.raises(HTTPException) as exc:
        await simulator_service.start_second_innings(
            db,
            make_match(),
            make_state(first),
            first
        )

    assert exc.value.status_code == 400
    assert exc.value.detail == (
        "Second innings bowling team needs at least two players"
    )


@pytest.mark.asyncio
async def test_simulate_delivery_state_not_found():
    db = make_db([make_result(None)])

    with pytest.raises(HTTPException) as exc:
        await simulator_service.simulate_one_delivery(db, uuid4())

    assert exc.value.status_code == 404
    assert exc.value.detail == "Simulator state not found"


@pytest.mark.asyncio
async def test_simulate_delivery_simulator_not_running():
    innings = make_innings()
    state = make_state(innings)
    state.is_running = False

    db = make_db([make_result(state)])

    with pytest.raises(HTTPException) as exc:
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    assert exc.value.status_code == 400
    assert exc.value.detail == "Simulator is not running"


@pytest.mark.asyncio
async def test_simulate_delivery_match_not_found():
    innings = make_innings()
    state = make_state(innings)

    db = make_db([
        make_result(state),
        make_result(None)
    ])

    with pytest.raises(HTTPException) as exc:
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    assert exc.value.status_code == 404
    assert exc.value.detail == "Match not found"


@pytest.mark.asyncio
async def test_simulate_delivery_current_innings_not_found():
    innings = make_innings()
    state = make_state(innings)
    match = make_match()

    db = make_db([
        make_result(state),
        make_result(match),
        make_result(None)
    ])

    with pytest.raises(HTTPException) as exc:
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    assert exc.value.status_code == 404
    assert exc.value.detail == "Current innings not found"


@pytest.mark.asyncio
async def test_simulate_second_innings_first_innings_not_found():
    innings = make_innings(2)
    state = make_state(innings)
    match = make_match()

    db = make_db([
        make_result(state),
        make_result(match),
        make_result(innings),
        make_result(None)
    ])

    with pytest.raises(HTTPException) as exc:
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    assert exc.value.status_code == 400
    assert exc.value.detail == "First innings not found"


@pytest.mark.asyncio
async def test_simulate_second_innings_target_already_reached():
    innings = make_innings(2)
    innings.total_runs = 151

    previous = make_innings(1)
    previous.total_runs = 150

    state = make_state(innings, {"target_runs": 151})
    match = make_match()

    db = make_db(
        delivery_results(state, match, innings, previous)
    )

    with pytest.raises(HTTPException) as exc:
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    assert exc.value.detail == "Match completed"
    assert match.status == "completed"
    assert state.is_running is False
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_simulate_first_innings_completion_starts_second_innings():
    innings = make_innings(1)
    innings.legal_balls = 120

    state = make_state(innings)
    match = make_match()

    db = make_db(
        delivery_results(state, match, innings)
    )

    with patch(
        "app.services.simulator_service.start_second_innings",
        new_callable=AsyncMock
    ) as start_mock:

        with pytest.raises(HTTPException) as exc:
            await simulator_service.simulate_one_delivery(
                db, state.match_id
            )

    assert exc.value.detail == (
        "First innings completed. Second innings started."
    )
    start_mock.assert_awaited_once_with(
        db, match, state, innings
    )


@pytest.mark.asyncio
async def test_simulate_second_innings_completion_finishes_match():
    innings = make_innings(2)
    innings.legal_balls = 120

    previous = make_innings(1)
    previous.total_runs = 150

    state = make_state(innings, {"target_runs": 151})
    match = make_match()

    db = make_db(
        delivery_results(state, match, innings, previous)
    )

    with patch(
        "app.services.simulator_service.finish_match",
        new_callable=AsyncMock
    ) as finish_mock:

        with pytest.raises(HTTPException) as exc:
            await simulator_service.simulate_one_delivery(
                db, state.match_id
            )

    assert exc.value.detail == "Match completed"
    finish_mock.assert_awaited_once_with(
        db, match, state, previous, innings
    )


@pytest.mark.asyncio
async def test_simulate_invalid_batting_order():
    innings = make_innings()
    state = make_state(innings, {"batting_order": []})

    db = make_db(
        delivery_results(state, make_match(), innings)
    )

    with pytest.raises(HTTPException) as exc:
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    assert exc.value.detail == (
        "Batting order must contain 11 players"
    )


@pytest.mark.asyncio
async def test_simulate_insufficient_bowling_options():
    data = valid_simulator_data()
    data["bowling_order"] = [data["bowling_order"][0]]

    innings = make_innings()
    state = make_state(innings, data)

    db = make_db(
        delivery_results(state, make_match(), innings)
    )

    with pytest.raises(HTTPException) as exc:
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    assert exc.value.detail == (
        "At least two bowling options are required"
    )


@pytest.mark.asyncio
async def test_simulate_duplicate_batting_players():
    data = valid_simulator_data()
    data["batting_order"][1] = data["batting_order"][0]

    innings = make_innings()
    state = make_state(innings, data)

    db = make_db(
        delivery_results(state, make_match(), innings)
    )

    with pytest.raises(HTTPException) as exc:
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    assert exc.value.detail == "Duplicate players in batting order"


@pytest.mark.asyncio
async def test_simulate_duplicate_bowling_players():
    data = valid_simulator_data()
    data["bowling_order"][1] = data["bowling_order"][0]

    innings = make_innings()
    state = make_state(innings, data)

    db = make_db(
        delivery_results(state, make_match(), innings)
    )

    with pytest.raises(HTTPException) as exc:
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    assert exc.value.detail == "Duplicate players in bowling order"


@pytest.mark.asyncio
async def test_simulate_invalid_bowler_index():
    data = valid_simulator_data()
    data["current_bowler_index"] = 20

    innings = make_innings()
    state = make_state(innings, data)

    db = make_db(
        delivery_results(state, make_match(), innings)
    )

    with pytest.raises(HTTPException) as exc:
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    assert exc.value.detail == "Invalid bowler index"


@pytest.mark.asyncio
async def test_simulate_wide_delivery():
    data = valid_simulator_data()
    innings = make_innings()
    state = make_state(innings, data)

    db = make_db(
        delivery_results(state, make_match(), innings)
    )

    delivery = make_delivery()

    with (
        patch(
            "app.services.simulator_service.random.randint",
            return_value=3
        ),
        patch(
            "app.services.simulator_service.create_delivery",
            new_callable=AsyncMock,
            return_value=delivery
        ) as create_mock
    ):
        result = await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    payload = create_mock.await_args.args[1]

    assert payload.extra_type == "wide"
    assert payload.extra_runs == 1
    assert payload.batter_runs == 0
    assert innings.legal_balls == 0
    assert result is delivery
    assert state.next_delivery_number == 2


@pytest.mark.asyncio
async def test_simulate_no_ball_delivery():
    data = valid_simulator_data()
    innings = make_innings()
    state = make_state(innings, data)

    db = make_db(
        delivery_results(state, make_match(), innings)
    )

    with (
        patch(
            "app.services.simulator_service.random.randint",
            return_value=7
        ),
        patch(
            "app.services.simulator_service.create_delivery",
            new_callable=AsyncMock,
            return_value=make_delivery()
        ) as create_mock
    ):
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    payload = create_mock.await_args.args[1]

    assert payload.extra_type == "no_ball"
    assert payload.extra_runs == 1
    assert innings.legal_balls == 0


@pytest.mark.asyncio
async def test_simulate_wicket_delivery():
    data = valid_simulator_data()
    innings = make_innings()
    state = make_state(innings, data)

    db = make_db(
        delivery_results(state, make_match(), innings)
    )

    with (
        patch(
            "app.services.simulator_service.random.randint",
            return_value=10
        ),
        patch(
            "app.services.simulator_service.random.choice",
            return_value="bowled"
        ),
        patch(
            "app.services.simulator_service.create_delivery",
            new_callable=AsyncMock,
            return_value=make_delivery()
        ) as create_mock
    ):
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    payload = create_mock.await_args.args[1]

    assert payload.wicket_type == "bowled"
    assert payload.dismissed_player_id == UUID(data["striker_id"])
    assert data["striker_id"] in state.simulator_data["dismissed_player_ids"]
    assert state.simulator_data["next_batter_index"] == 3


@pytest.mark.asyncio
async def test_simulate_no_remaining_batter():
    data = valid_simulator_data()
    data["next_batter_index"] = 11

    innings = make_innings()
    state = make_state(innings, data)

    db = make_db(
        delivery_results(state, make_match(), innings)
    )

    with (
        patch(
            "app.services.simulator_service.random.randint",
            return_value=10
        ),
        patch(
            "app.services.simulator_service.random.choice",
            return_value="caught"
        )
    ):
        with pytest.raises(HTTPException) as exc:
            await simulator_service.simulate_one_delivery(
                db, state.match_id
            )

    assert exc.value.detail == "No remaining batter available"


@pytest.mark.asyncio
async def test_simulate_odd_runs_rotate_strike():
    data = valid_simulator_data()
    innings = make_innings()
    state = make_state(innings, data)

    original_striker = data["striker_id"]
    original_non_striker = data["non_striker_id"]

    db = make_db(
        delivery_results(state, make_match(), innings)
    )

    with (
        patch(
            "app.services.simulator_service.random.randint",
            return_value=50
        ),
        patch(
            "app.services.simulator_service.random.choices",
            return_value=[1]
        ),
        patch(
            "app.services.simulator_service.create_delivery",
            new_callable=AsyncMock,
            return_value=make_delivery()
        )
    ):
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    assert state.simulator_data["striker_id"] == original_non_striker
    assert state.simulator_data["non_striker_id"] == original_striker


@pytest.mark.asyncio
async def test_simulate_over_completion_changes_bowler():
    data = valid_simulator_data()
    innings = make_innings()
    innings.legal_balls = 5

    state = make_state(innings, data)

    db = make_db(
        delivery_results(state, make_match(), innings)
    )

    with (
        patch(
            "app.services.simulator_service.random.randint",
            return_value=50
        ),
        patch(
            "app.services.simulator_service.random.choices",
            return_value=[0]
        ),
        patch(
            "app.services.simulator_service.create_delivery",
            new_callable=AsyncMock,
            return_value=make_delivery()
        )
    ):
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    assert state.simulator_data["current_bowler_index"] == 1


@pytest.mark.asyncio
async def test_simulate_successful_delivery():
    data = valid_simulator_data()
    innings = make_innings()
    state = make_state(innings, data)
    match = make_match()

    db = make_db(
        delivery_results(state, match, innings)
    )

    delivery = make_delivery()

    with (
        patch(
            "app.services.simulator_service.random.randint",
            return_value=50
        ),
        patch(
            "app.services.simulator_service.random.choices",
            return_value=[4]
        ),
        patch(
            "app.services.simulator_service.create_delivery",
            new_callable=AsyncMock,
            return_value=delivery
        ) as create_mock
    ):
        result = await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    assert result is delivery
    assert create_mock.await_count == 1
    assert state.next_delivery_number == 2
    assert state.simulator_data["next_batter_index"] == 2
    db.refresh.assert_any_await(innings)
    db.refresh.assert_any_await(match)
    db.refresh.assert_any_await(state)


@pytest.mark.asyncio
async def test_simulate_delivery_starts_second_innings_after_delivery():
    data = valid_simulator_data()
    innings = make_innings(1)
    innings.legal_balls = 119

    state = make_state(innings, data)
    match = make_match()

    async def refresh_side_effect(obj):
        if obj is innings:
            obj.legal_balls = 120

    db = make_db(
        delivery_results(state, match, innings)
    )
    db.refresh.side_effect = refresh_side_effect

    with (
        patch(
            "app.services.simulator_service.random.randint",
            return_value=50
        ),
        patch(
            "app.services.simulator_service.random.choices",
            return_value=[0]
        ),
        patch(
            "app.services.simulator_service.create_delivery",
            new_callable=AsyncMock,
            return_value=make_delivery()
        ),
        patch(
            "app.services.simulator_service.start_second_innings",
            new_callable=AsyncMock
        ) as start_mock
    ):
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    start_mock.assert_awaited_once_with(
        db, match, state, innings
    )


@pytest.mark.asyncio
async def test_simulate_delivery_finishes_match_after_chase():
    data = valid_simulator_data()
    data["target_runs"] = 10

    innings = make_innings(2)
    innings.total_runs = 9

    previous = make_innings(1)
    previous.total_runs = 9

    state = make_state(innings, data)
    match = make_match()

    async def refresh_side_effect(obj):
        if obj is innings:
            obj.total_runs = 10

    db = make_db(
        delivery_results(state, match, innings, previous)
    )
    db.refresh.side_effect = refresh_side_effect

    with (
        patch(
            "app.services.simulator_service.random.randint",
            return_value=50
        ),
        patch(
            "app.services.simulator_service.random.choices",
            return_value=[1]
        ),
        patch(
            "app.services.simulator_service.create_delivery",
            new_callable=AsyncMock,
            return_value=make_delivery()
        ),
        patch(
            "app.services.simulator_service.finish_match",
            new_callable=AsyncMock
        ) as finish_mock
    ):
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    finish_mock.assert_awaited_once_with(
        db, match, state, previous, innings
    )


@pytest.mark.asyncio
async def test_simulate_delivery_finishes_match_after_second_innings_all_out():
    data = valid_simulator_data()
    data["target_runs"] = 200

    innings = make_innings(2)
    innings.wickets = 9

    previous = make_innings(1)
    previous.total_runs = 150

    state = make_state(innings, data)
    match = make_match()

    async def refresh_side_effect(obj):
        if obj is innings:
            obj.wickets = 10

    db = make_db(
        delivery_results(state, match, innings, previous)
    )
    db.refresh.side_effect = refresh_side_effect

    with (
        patch(
            "app.services.simulator_service.random.randint",
            return_value=50
        ),
        patch(
            "app.services.simulator_service.random.choices",
            return_value=[0]
        ),
        patch(
            "app.services.simulator_service.create_delivery",
            new_callable=AsyncMock,
            return_value=make_delivery()
        ),
        patch(
            "app.services.simulator_service.finish_match",
            new_callable=AsyncMock
        ) as finish_mock
    ):
        await simulator_service.simulate_one_delivery(
            db, state.match_id
        )

    finish_mock.assert_awaited_once_with(
        db, match, state, previous, innings
    )
