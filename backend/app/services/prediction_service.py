import logging
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery import Delivery
from app.models.innings import Innings
from app.models.match import Match
from app.models.match_event import MatchEvent
from app.models.prediction import Prediction
from app.models.leaderboard_entry import LeaderboardEntry
from app.services.websocket_manager import manager


logger = logging.getLogger(__name__)


async def settle_over_predictions(
    db: AsyncSession,
    innings_id: UUID,
    over_number: int
):
    match_result = await db.execute(
        select(Match)
        .join(Innings, Innings.match_id == Match.id)
        .where(Innings.id == innings_id)
        .with_for_update()
    )

    match = match_result.scalar_one_or_none()

    if match is None:
        raise ValueError("Match not found while settling predictions")

    innings_result = await db.execute(
        select(Innings)
        .where(Innings.id == innings_id)
        .with_for_update()
    )

    innings = innings_result.scalar_one_or_none()

    if innings is None:
        raise ValueError("Innings not found while settling predictions")

    score_result = await db.execute(
        select(
            func.coalesce(func.sum(Delivery.total_runs), 0),
            func.count(Delivery.id).filter(
                Delivery.wicket_type.is_not(None)
            )
        ).where(
            Delivery.innings_id == innings_id,
            Delivery.over_number == over_number
        )
    )

    actual_runs, actual_wickets = score_result.one()

    predictions_result = await db.execute(
        select(Prediction)
        .where(
            Prediction.innings_id == innings_id,
            Prediction.over_number == over_number,
            Prediction.actual_runs.is_(None),
            Prediction.actual_wickets.is_(None)
        )
        .with_for_update()
    )

    predictions = predictions_result.scalars().all()

    if not predictions:
        return

    settlement_results = []

    for prediction in predictions:
        runs_correct = prediction.predicted_runs == actual_runs
        wickets_correct = prediction.predicted_wickets == actual_wickets

        points = 0

        if runs_correct:
            points += 10

        if wickets_correct:
            points += 10

        prediction.actual_runs = actual_runs
        prediction.actual_wickets = actual_wickets
        prediction.points = points

        leaderboard_result = await db.execute(
            select(LeaderboardEntry)
            .where(
                LeaderboardEntry.user_id == prediction.user_id,
                LeaderboardEntry.match_id == match.id
            )
            .with_for_update()
        )

        leaderboard_entry = leaderboard_result.scalar_one_or_none()

        if leaderboard_entry is None:
            leaderboard_entry = LeaderboardEntry(
                user_id=prediction.user_id,
                match_id=match.id,
                total_points=0,
                correct_predictions=0,
                total_predictions=0
            )
            db.add(leaderboard_entry)

        leaderboard_entry.total_points += points
        leaderboard_entry.total_predictions += 1

        if runs_correct and wickets_correct:
            leaderboard_entry.correct_predictions += 1

        settlement_results.append({
            "prediction_id": str(prediction.id),
            "user_id": str(prediction.user_id),
            "predicted_runs": prediction.predicted_runs,
            "predicted_wickets": prediction.predicted_wickets,
            "actual_runs": actual_runs,
            "actual_wickets": actual_wickets,
            "points_awarded": points
        })

    max_event_result = await db.execute(
        select(func.max(MatchEvent.sequence_number)).where(
            MatchEvent.match_id == match.id
        )
    )

    last_event_number = max_event_result.scalar_one()

    event_sequence = (
        1 if last_event_number is None
        else last_event_number + 1
    )

    settlement_event = MatchEvent(
        match_id=match.id,
        sequence_number=event_sequence,
        event_type="over_predictions_settled",
        payload={
            "innings_id": str(innings_id),
            "over_number": over_number,
            "actual_runs": actual_runs,
            "actual_wickets": actual_wickets,
            "settlements": settlement_results
        }
    )

    db.add(settlement_event)

    await db.commit()
    await db.refresh(settlement_event)

    event_message = {
        "sequence_number": settlement_event.sequence_number,
        "event_type": settlement_event.event_type,
        "payload": settlement_event.payload,
        "created_at": settlement_event.created_at.isoformat()
    }

    await manager.broadcast(
        str(match.id),
        event_message
    )

    logger.info(
        "Settled %s predictions for innings %s, over %s",
        len(predictions),
        innings_id,
        over_number
    )