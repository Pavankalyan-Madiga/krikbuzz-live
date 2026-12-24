import logging
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery import Delivery
from app.models.innings import Innings
from app.models.match import Match
from app.models.match_event import MatchEvent
from app.models.player import Player
from app.models.team import Team
from app.models.ai_commentary import AICommentary

from app.schemas.delivery import DeliveryCreate

from app.services.ai_commentary_service import generate_ball_commentary
from app.services.prediction_service import settle_over_predictions
from app.services.websocket_manager import manager


logger = logging.getLogger(__name__)


async def save_and_broadcast_commentary(
    db: AsyncSession,
    match_id: UUID,
    delivery_id: UUID,
    delivery_context: dict
):
    commentary_result = await generate_ball_commentary(
        delivery_context
    )

    commentary_text = commentary_result["commentary_text"]
    provider = commentary_result["provider"]
    model_name = commentary_result["model_name"]

    match_result = await db.execute(
        select(Match)
        .where(Match.id == match_id)
        .with_for_update()
    )

    match = match_result.scalar_one_or_none()

    if match is None:
        raise ValueError("Match not found while saving commentary")

    max_event_result = await db.execute(
        select(func.max(MatchEvent.sequence_number)).where(
            MatchEvent.match_id == match_id
        )
    )

    last_event_number = max_event_result.scalar_one()

    if last_event_number is None:
        event_sequence = 1
    else:
        event_sequence = last_event_number + 1

    new_commentary = AICommentary(
        match_id=match_id,
        delivery_id=delivery_id,
        commentary_text=commentary_text,
        provider=provider,
        model_name=model_name
    )

    db.add(new_commentary)

    commentary_event = MatchEvent(
        match_id=match_id,
        sequence_number=event_sequence,
        event_type="commentary_generated",
        payload={
            "delivery_id": str(delivery_id),
            "commentary_text": commentary_text,
            "provider": provider,
            "model_name": model_name
        }
    )

    db.add(commentary_event)

    await db.commit()
    await db.refresh(commentary_event)

    event_message = {
        "sequence_number": commentary_event.sequence_number,
        "event_type": commentary_event.event_type,
        "payload": commentary_event.payload,
        "created_at": commentary_event.created_at.isoformat()
    }

    await manager.broadcast(
        str(match_id),
        event_message
    )


async def create_delivery(
    db: AsyncSession,
    delivery_data: DeliveryCreate
):
    try:
        innings_result = await db.execute(
            select(Innings).where(
                Innings.id == delivery_data.innings_id
            )
        )

        existing_innings = innings_result.scalar_one_or_none()

        if existing_innings is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Innings not found"
            )

        match_result = await db.execute(
            select(Match)
            .where(Match.id == existing_innings.match_id)
            .with_for_update()
        )

        match = match_result.scalar_one_or_none()

        if match is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Match not found"
            )

        result = await db.execute(
            select(Innings)
            .where(Innings.id == delivery_data.innings_id)
            .with_for_update()
        )

        innings = result.scalar_one_or_none()

        if innings is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Innings not found"
            )

        if innings.wickets >= 10:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot record delivery because innings is all out"
            )

        player_ids = [
            delivery_data.striker_id,
            delivery_data.non_striker_id,
            delivery_data.bowler_id
        ]

        player_result = await db.execute(
            select(Player).where(
                Player.id.in_(player_ids)
            )
        )

        players = player_result.scalars().all()

        player_map = {
            player.id: player
            for player in players
        }

        if len(player_map) != 3:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="One or more players were not found"
            )

        striker = player_map[delivery_data.striker_id]
        non_striker = player_map[delivery_data.non_striker_id]
        bowler = player_map[delivery_data.bowler_id]

        if striker.team_id != innings.batting_team_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Striker does not belong to the batting team"
            )

        if non_striker.team_id != innings.batting_team_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Non-striker does not belong to the batting team"
            )

        if bowler.team_id != innings.bowling_team_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Bowler does not belong to the bowling team"
            )

        if delivery_data.dismissed_player_id is not None:
            if delivery_data.dismissed_player_id not in [
                delivery_data.striker_id,
                delivery_data.non_striker_id
            ]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Dismissed player must be the striker or non-striker"
                )

        team_result = await db.execute(
            select(Team).where(
                Team.id.in_([
                    innings.batting_team_id,
                    innings.bowling_team_id
                ])
            )
        )

        teams = team_result.scalars().all()

        team_map = {
            team.id: team
            for team in teams
        }

        batting_team = team_map.get(innings.batting_team_id)
        bowling_team = team_map.get(innings.bowling_team_id)

        if batting_team is None or bowling_team is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Batting team or bowling team not found"
            )

        is_legal = delivery_data.extra_type not in [
            "wide",
            "no_ball"
        ]

        max_delivery_result = await db.execute(
            select(func.max(Delivery.delivery_number)).where(
                Delivery.innings_id == innings.id
            )
        )

        last_delivery_number = max_delivery_result.scalar_one()

        if last_delivery_number is None:
            delivery_number = 1
        else:
            delivery_number = last_delivery_number + 1

        over_number = innings.legal_balls // 6
        ball_in_over = (innings.legal_balls % 6) + 1

        total_runs = (
            delivery_data.batter_runs
            + delivery_data.extra_runs
        )

        new_delivery = Delivery(
            innings_id=innings.id,
            delivery_number=delivery_number,
            over_number=over_number,
            ball_in_over=ball_in_over,
            striker_id=delivery_data.striker_id,
            non_striker_id=delivery_data.non_striker_id,
            bowler_id=delivery_data.bowler_id,
            batter_runs=delivery_data.batter_runs,
            extra_runs=delivery_data.extra_runs,
            total_runs=total_runs,
            extra_type=delivery_data.extra_type,
            is_legal=is_legal,
            wicket_type=delivery_data.wicket_type,
            dismissed_player_id=delivery_data.dismissed_player_id
        )

        db.add(new_delivery)

        await db.flush()

        innings.total_runs += total_runs

        if delivery_data.wicket_type is not None:
            innings.wickets += 1

        if is_legal:
            innings.legal_balls += 1

        innings_ended = (
            innings.wickets >= 10
            or innings.legal_balls >= 120
        )

        should_settle_over = (
            (
                is_legal
                and innings.legal_balls > 0
                and innings.legal_balls % 6 == 0
            )
            or innings_ended
        )

        settlement_over_number = over_number
        settlement_innings_id = innings.id
        delivery_id = new_delivery.id

        max_event_result = await db.execute(
            select(func.max(MatchEvent.sequence_number)).where(
                MatchEvent.match_id == match.id
            )
        )

        last_event_number = max_event_result.scalar_one()

        if last_event_number is None:
            event_sequence = 1
        else:
            event_sequence = last_event_number + 1

        new_event = MatchEvent(
            match_id=match.id,
            sequence_number=event_sequence,
            event_type="delivery_recorded",
            payload={
                "delivery_id": str(new_delivery.id),
                "innings_id": str(innings.id),
                "delivery_number": delivery_number,
                "over_number": over_number,
                "ball_in_over": ball_in_over,
                "striker_id": str(delivery_data.striker_id),
                "non_striker_id": str(delivery_data.non_striker_id),
                "bowler_id": str(delivery_data.bowler_id),
                "batter_runs": delivery_data.batter_runs,
                "extra_runs": delivery_data.extra_runs,
                "total_runs": total_runs,
                "extra_type": delivery_data.extra_type,
                "is_legal": is_legal,
                "wicket_type": delivery_data.wicket_type,
                "dismissed_player_id": (
                    str(delivery_data.dismissed_player_id)
                    if delivery_data.dismissed_player_id
                    else None
                ),
                "score": innings.total_runs,
                "wickets": innings.wickets,
                "legal_balls": innings.legal_balls
            }
        )

        db.add(new_event)

        await db.commit()

        await db.refresh(new_delivery)
        await db.refresh(new_event)

        match_id = match.id

        event_message = {
            "sequence_number": new_event.sequence_number,
            "event_type": new_event.event_type,
            "payload": new_event.payload,
            "created_at": new_event.created_at.isoformat()
        }

        delivery_context = {
            "batting_team": batting_team.name,
            "bowling_team": bowling_team.name,
            "striker_name": striker.full_name,
            "non_striker_name": non_striker.full_name,
            "bowler_name": bowler.full_name,
            "over_number": over_number,
            "ball_in_over": ball_in_over,
            "batter_runs": delivery_data.batter_runs,
            "extra_runs": delivery_data.extra_runs,
            "total_runs": total_runs,
            "extra_type": delivery_data.extra_type,
            "wicket_type": delivery_data.wicket_type,
            "score": innings.total_runs,
            "wickets": innings.wickets,
            "legal_balls": innings.legal_balls
        }

    except HTTPException:
        await db.rollback()
        raise

    except IntegrityError:
        await db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Delivery could not be recorded because of a database conflict"
        )

    except Exception:
        await db.rollback()
        raise

    await manager.broadcast(
        str(match_id),
        event_message
    )

    if should_settle_over:
        try:
            await settle_over_predictions(
                db=db,
                innings_id=settlement_innings_id,
                over_number=settlement_over_number
            )
        except Exception:
            await db.rollback()

            logger.exception(
                "Prediction settlement failed for innings %s, over %s",
                settlement_innings_id,
                settlement_over_number
            )

    try:
        await save_and_broadcast_commentary(
            db=db,
            match_id=match_id,
            delivery_id=delivery_id,
            delivery_context=delivery_context
        )

    except Exception:
        await db.rollback()

        logger.exception(
            "AI commentary processing failed for delivery %s",
            delivery_id
        )

        try:
            await db.refresh(new_delivery)
        except Exception:
            logger.exception(
                "Could not refresh delivery %s after rollback",
                delivery_id
            )

    return new_delivery


async def get_all_deliveries(
    db: AsyncSession
):
    result = await db.execute(
        select(Delivery).order_by(
            Delivery.created_at.asc(),
            Delivery.delivery_number.asc()
        )
    )

    return result.scalars().all()


async def get_delivery_by_id(
    db: AsyncSession,
    delivery_id: UUID
):
    result = await db.execute(
        select(Delivery).where(
            Delivery.id == delivery_id
        )
    )

    delivery = result.scalar_one_or_none()

    if delivery is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Delivery not found"
        )

    return delivery


async def get_deliveries_by_innings(
    db: AsyncSession,
    innings_id: UUID
):
    innings_result = await db.execute(
        select(Innings).where(
            Innings.id == innings_id
        )
    )

    innings = innings_result.scalar_one_or_none()

    if innings is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Innings not found"
        )

    result = await db.execute(
        select(Delivery)
        .where(
            Delivery.innings_id == innings_id
        )
        .order_by(
            Delivery.delivery_number.asc()
        )
    )

    return result.scalars().all()
