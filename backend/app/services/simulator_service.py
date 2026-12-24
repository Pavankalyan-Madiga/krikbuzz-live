import random
import logging
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select

from app.models.simulator_state import SimulatorState
from app.models.innings import Innings
from app.models.match import Match
from app.models.player import Player
from app.schemas.delivery import DeliveryCreate
from app.services.delivery_service import create_delivery


logger = logging.getLogger(__name__)


def get_player_id(simulator_data: dict, key: str) -> UUID:
    value = simulator_data.get(key)

    if not value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Simulator configuration is missing: {key}"
        )

    try:
        return UUID(str(value))
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid player ID: {key}"
        )


async def finish_match(db, match, state, first_innings, second_innings):
    if second_innings.total_runs > first_innings.total_runs:
        result = {
            "winner_team_id": str(second_innings.batting_team_id),
            "result": "won by wickets",
            "margin": 10 - second_innings.wickets
        }

    elif second_innings.total_runs < first_innings.total_runs:
        result = {
            "winner_team_id": str(first_innings.batting_team_id),
            "result": "won by runs",
            "margin": first_innings.total_runs - second_innings.total_runs
        }

    else:
        result = {
            "winner_team_id": None,
            "result": "tie",
            "margin": 0
        }

    simulator_data = dict(state.simulator_data or {})
    simulator_data["match_result"] = result

    state.simulator_data = simulator_data
    state.is_running = False
    match.status = "completed"

    await db.commit()

    logger.info(
        "Match %s completed: %s",
        match.id,
        result
    )


async def start_second_innings(
    db,
    match,
    state,
    first_innings
):
    result = await db.execute(
        select(Innings).where(
            Innings.match_id == match.id,
            Innings.innings_number == 2
        )
    )

    second_innings = result.scalar_one_or_none()

    if second_innings is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Second innings already exists"
        )

    second_innings = Innings(
        match_id=match.id,
        innings_number=2,
        batting_team_id=first_innings.bowling_team_id,
        bowling_team_id=first_innings.batting_team_id,
        total_runs=0,
        wickets=0,
        legal_balls=0
    )

    db.add(second_innings)
    await db.flush()

    batting_result = await db.execute(
        select(Player)
        .where(
            Player.team_id == second_innings.batting_team_id
        )
        .order_by(Player.full_name.asc())
    )

    batting_players = batting_result.scalars().all()

    bowling_result = await db.execute(
        select(Player)
        .where(
            Player.team_id == second_innings.bowling_team_id
        )
        .order_by(Player.full_name.asc())
    )

    bowling_players = bowling_result.scalars().all()

    if len(batting_players) != 11:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Second innings batting team must have 11 players"
        )

    if len(bowling_players) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Second innings bowling team needs at least two players"
        )

    batting_order = [
        str(player.id)
        for player in batting_players
    ]

    bowling_order = [
        str(player.id)
        for player in bowling_players
    ]

    simulator_data = {
        "batting_order": batting_order,
        "bowling_order": bowling_order,
        "striker_id": batting_order[0],
        "non_striker_id": batting_order[1],
        "next_batter_index": 2,
        "current_bowler_index": 0,
        "dismissed_player_ids": [],
        "target_runs": first_innings.total_runs + 1
    }

    state.current_innings_id = second_innings.id
    state.simulator_data = simulator_data
    state.next_delivery_number = 1
    state.is_running = True

    match.status = "live"

    await db.commit()

    logger.info(
        "Second innings started for match %s. Target: %s",
        match.id,
        first_innings.total_runs + 1
    )


async def simulate_one_delivery(db, match_id: UUID):

    state_result = await db.execute(
        select(SimulatorState)
        .where(SimulatorState.match_id == match_id)
        .with_for_update()
    )

    simulator_state = state_result.scalar_one_or_none()

    if simulator_state is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Simulator state not found"
        )

    if not simulator_state.is_running:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Simulator is not running"
        )

    match_result = await db.execute(
        select(Match)
        .where(Match.id == match_id)
        .with_for_update()
    )

    match = match_result.scalar_one_or_none()

    if match is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found"
        )

    innings_result = await db.execute(
        select(Innings)
        .where(Innings.id == simulator_state.current_innings_id)
        .with_for_update()
    )

    innings = innings_result.scalar_one_or_none()

    if innings is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Current innings not found"
        )

    previous_innings = None

    if innings.innings_number == 2:
        previous_result = await db.execute(
            select(Innings).where(
                Innings.match_id == match_id,
                Innings.innings_number == 1
            )
        )

        previous_innings = previous_result.scalar_one_or_none()

        if previous_innings is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="First innings not found"
            )

    simulator_data = dict(
        simulator_state.simulator_data or {}
    )

    target_runs = simulator_data.get("target_runs")

    if (
        innings.innings_number == 2
        and target_runs is not None
        and innings.total_runs >= target_runs
    ):
        await finish_match(
            db,
            match,
            simulator_state,
            previous_innings,
            innings
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Match completed"
        )

    innings_completed = (
        innings.wickets >= 10
        or innings.legal_balls >= 120
    )

    if innings_completed:

        if innings.innings_number == 1:
            await start_second_innings(
                db,
                match,
                simulator_state,
                innings
            )

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="First innings completed. Second innings started."
            )

        await finish_match(
            db,
            match,
            simulator_state,
            previous_innings,
            innings
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Match completed"
        )

    batting_order = simulator_data.get("batting_order", [])
    bowling_order = simulator_data.get("bowling_order", [])

    if len(batting_order) != 11:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Batting order must contain 11 players"
        )

    if len(bowling_order) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least two bowling options are required"
        )

    if len(set(batting_order)) != 11:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Duplicate players in batting order"
        )

    if len(set(bowling_order)) != len(bowling_order):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Duplicate players in bowling order"
        )

    striker_id = get_player_id(simulator_data, "striker_id")
    non_striker_id = get_player_id(simulator_data, "non_striker_id")

    bowler_index = int(
        simulator_data.get("current_bowler_index", 0)
    )

    if bowler_index < 0 or bowler_index >= len(bowling_order):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid bowler index"
        )

    bowler_id = UUID(str(bowling_order[bowler_index]))

    next_batter_index = int(
        simulator_data.get("next_batter_index", 2)
    )

    dismissed_player_ids = list(
        simulator_data.get("dismissed_player_ids", [])
    )

    outcome = random.randint(1, 100)

    batter_runs = 0
    extra_runs = 0
    extra_type = None
    wicket_type = None
    dismissed_player_id = None

    if outcome <= 5:
        extra_type = "wide"
        extra_runs = 1

    elif outcome <= 8:
        extra_type = "no_ball"
        extra_runs = 1

    elif outcome <= 15:
        wicket_type = random.choice([
            "bowled",
            "caught",
            "lbw",
            "stumped",
            "hit_wicket"
        ])
        dismissed_player_id = striker_id

    else:
        batter_runs = random.choices(
            [0, 1, 2, 3, 4, 6],
            weights=[25, 35, 15, 5, 15, 5],
            k=1
        )[0]

    delivery_data = DeliveryCreate(
        innings_id=innings.id,
        striker_id=striker_id,
        non_striker_id=non_striker_id,
        bowler_id=bowler_id,
        batter_runs=batter_runs,
        extra_runs=extra_runs,
        extra_type=extra_type,
        wicket_type=wicket_type,
        dismissed_player_id=dismissed_player_id
    )

    new_striker_id = striker_id
    new_non_striker_id = non_striker_id

    total_runs = batter_runs + extra_runs

    if wicket_type is not None:
        dismissed_player_ids.append(str(dismissed_player_id))

        if innings.wickets + 1 < 10:
            if next_batter_index >= len(batting_order):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No remaining batter available"
                )

            new_striker_id = UUID(
                str(batting_order[next_batter_index])
            )

            next_batter_index += 1

    elif total_runs % 2 == 1:
        new_striker_id, new_non_striker_id = (
            new_non_striker_id,
            new_striker_id
        )

    is_legal = extra_type not in ["wide", "no_ball"]

    legal_balls_after = innings.legal_balls

    if is_legal:
        legal_balls_after += 1

    over_completed = (
        is_legal
        and legal_balls_after % 6 == 0
    )

    if over_completed:
        new_striker_id, new_non_striker_id = (
            new_non_striker_id,
            new_striker_id
        )

        bowler_index = (
            bowler_index + 1
        ) % len(bowling_order)

    simulator_data["striker_id"] = str(new_striker_id)
    simulator_data["non_striker_id"] = str(new_non_striker_id)
    simulator_data["next_batter_index"] = next_batter_index
    simulator_data["current_bowler_index"] = bowler_index
    simulator_data["dismissed_player_ids"] = dismissed_player_ids

    simulator_state.simulator_data = simulator_data
    simulator_state.next_delivery_number += 1

    new_delivery = await create_delivery(
        db,
        delivery_data
    )

    await db.refresh(innings)
    await db.refresh(match)
    await db.refresh(simulator_state)

    innings_completed = (
        innings.wickets >= 10
        or innings.legal_balls >= 120
    )

    chase_completed = (
        innings.innings_number == 2
        and innings.total_runs >= target_runs
    )

    if innings.innings_number == 1 and innings_completed:
        await start_second_innings(
            db,
            match,
            simulator_state,
            innings
        )

    elif innings.innings_number == 2 and (
        innings_completed or chase_completed
    ):
        await finish_match(
            db,
            match,
            simulator_state,
            previous_innings,
            innings
        )

    return new_delivery
