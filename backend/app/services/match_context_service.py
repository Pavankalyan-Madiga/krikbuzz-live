from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.match import Match
from app.models.innings import Innings
from app.models.delivery import Delivery
from app.models.ai_commentary import AICommentary


async def get_match_context(
    db: AsyncSession,
    match_id: UUID
) -> dict:

    # Fetch match and participating teams.
    match_result = await db.execute(
        select(Match)
        .options(
            selectinload(Match.home_team),
            selectinload(Match.away_team)
        )
        .where(Match.id == match_id)
    )

    match = match_result.scalar_one_or_none()

    if match is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found"
        )

    # Fetch the latest innings.
    innings_result = await db.execute(
        select(Innings)
        .options(
            selectinload(Innings.batting_team),
            selectinload(Innings.bowling_team)
        )
        .where(Innings.match_id == match_id)
        .order_by(Innings.innings_number.desc())
        .limit(1)
    )

    innings = innings_result.scalar_one_or_none()

    if innings is None:
        return {
            "match_id": str(match.id),
            "match_type": match.match_type,
            "venue": match.venue,
            "status": match.status,
            "home_team": match.home_team.name,
            "away_team": match.away_team.name,
            "innings": None,
            "message": "No innings have started yet."
        }

    # Calculate overs and current run rate.
    completed_overs = innings.legal_balls // 6
    remaining_balls = innings.legal_balls % 6

    overs = f"{completed_overs}.{remaining_balls}"

    if innings.legal_balls > 0:
        run_rate = (
            innings.total_runs / (innings.legal_balls / 6)
        )
    else:
        run_rate = 0.0

    # Fetch the latest deliveries.
    delivery_result = await db.execute(
        select(Delivery)
        .options(
            selectinload(Delivery.striker),
            selectinload(Delivery.non_striker),
            selectinload(Delivery.bowler),
            selectinload(Delivery.dismissed_player)
        )
        .where(Delivery.innings_id == innings.id)
        .order_by(Delivery.delivery_number.desc())
        .limit(12)
    )

    deliveries = delivery_result.scalars().all()

    # Reverse to present deliveries in chronological order.
    deliveries = list(reversed(deliveries))

    recent_deliveries = []

    for delivery in deliveries:
        recent_deliveries.append({
            "over": delivery.over_number,
            "ball": delivery.ball_in_over,
            "striker": delivery.striker.full_name,
            "non_striker": delivery.non_striker.full_name,
            "bowler": delivery.bowler.full_name,
            "batter_runs": delivery.batter_runs,
            "extra_runs": delivery.extra_runs,
            "total_runs": delivery.total_runs,
            "extra_type": delivery.extra_type,
            "wicket_type": delivery.wicket_type,
            "dismissed_player": (
                delivery.dismissed_player.full_name
                if delivery.dismissed_player
                else None
            )
        })

    # Fetch recent AI commentary for this match.
    commentary_result = await db.execute(
        select(AICommentary)
        .where(AICommentary.match_id == match_id)
        .order_by(AICommentary.created_at.desc())
        .limit(5)
    )

    commentaries = commentary_result.scalars().all()

    recent_commentary = [
        commentary.commentary_text
        for commentary in reversed(commentaries)
    ]

    return {
        "match_id": str(match.id),
        "match_type": match.match_type,
        "venue": match.venue,
        "status": match.status,
        "home_team": match.home_team.name,
        "away_team": match.away_team.name,
        "innings": {
            "innings_number": innings.innings_number,
            "batting_team": innings.batting_team.name,
            "bowling_team": innings.bowling_team.name,
            "score": innings.total_runs,
            "wickets": innings.wickets,
            "overs": overs,
            "legal_balls": innings.legal_balls,
            "run_rate": round(run_rate, 2),
            "recent_deliveries": recent_deliveries
        },
        "recent_ai_commentary": recent_commentary
    }
