from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select, union, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.match import Match
from app.models.leaderboard_entry import LeaderboardEntry
from app.models.prediction import Prediction


async def get_match_leaderboard(
    db: AsyncSession,
    match_id: UUID
):
    match_result = await db.execute(
        select(Match.id).where(
            Match.id == match_id
        )
    )

    match = match_result.scalar_one_or_none()

    if match is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found"
        )

    prediction_stats = (
        select(
            Prediction.user_id.label("user_id"),
            func.count(Prediction.id).label("total_predictions"),
            func.max(Prediction.submitted_at).label("last_submitted_at")
        )
        .where(
            Prediction.match_id == match_id
        )
        .group_by(
            Prediction.user_id
        )
        .subquery()
    )

    participants = union(
        select(Prediction.user_id.label("user_id"))
        .where(
            Prediction.match_id == match_id
        ),

        select(LeaderboardEntry.user_id.label("user_id"))
        .where(
            LeaderboardEntry.match_id == match_id
        )
    ).subquery()

    result = await db.execute(
        select(
            User.id.label("user_id"),
            User.full_name.label("full_name"),

            func.coalesce(
                LeaderboardEntry.total_points,
                0
            ).label("total_points"),

            func.coalesce(
                LeaderboardEntry.correct_predictions,
                0
            ).label("correct_predictions"),

            func.coalesce(
                prediction_stats.c.total_predictions,
                LeaderboardEntry.total_predictions,
                0
            ).label("total_predictions"),

            func.coalesce(
                LeaderboardEntry.updated_at,
                prediction_stats.c.last_submitted_at
            ).label("updated_at")
        )
        .select_from(participants)
        .join(
            User,
            User.id == participants.c.user_id
        )
        .outerjoin(
            LeaderboardEntry,
            (
                LeaderboardEntry.user_id == User.id
            ) & (
                LeaderboardEntry.match_id == match_id
            )
        )
        .outerjoin(
            prediction_stats,
            prediction_stats.c.user_id == User.id
        )
        .order_by(
            func.coalesce(
                LeaderboardEntry.total_points,
                0
            ).desc(),

            func.coalesce(
                LeaderboardEntry.correct_predictions,
                0
            ).desc(),

            func.coalesce(
                LeaderboardEntry.updated_at,
                prediction_stats.c.last_submitted_at
            ).asc()
        )
    )

    rows = result.all()

    leaderboard = []

    for row in rows:
        leaderboard.append({
            "user_id": row.user_id,
            "full_name": row.full_name,
            "total_points": row.total_points,
            "correct_predictions": row.correct_predictions,
            "total_predictions": row.total_predictions,
            "updated_at": row.updated_at
        })

    return leaderboard
