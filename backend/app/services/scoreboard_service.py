from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.models.match import Match
from app.models.team import Team
from app.models.innings import Innings
from app.models.delivery import Delivery

from app.schemas.scoreboard import (
    MatchScoreboard,
    ScoreboardInnings
)


async def get_match_scoreboard(
    db: AsyncSession,
    match_id: UUID
):
    home_team_alias = aliased(Team)
    away_team_alias = aliased(Team)

    match_query = (
        select(
            Match,
            home_team_alias,
            away_team_alias
        )
        .join(
            home_team_alias,
            Match.home_team_id == home_team_alias.id
        )
        .join(
            away_team_alias,
            Match.away_team_id == away_team_alias.id
        )
        .where(Match.id == match_id)
    )

    match_result = await db.execute(match_query)
    match_row = match_result.first()

    if match_row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found or team information missing"
        )

    match, home_team, away_team = match_row

    batting_team_alias = aliased(Team)
    bowling_team_alias = aliased(Team)

    extras_subquery = (
        select(
            func.coalesce(
                func.sum(Delivery.extra_runs),
                0
            )
        )
        .where(Delivery.innings_id == Innings.id)
        .correlate(Innings)
        .scalar_subquery()
    )

    innings_query = (
        select(
            Innings,
            batting_team_alias,
            bowling_team_alias,
            extras_subquery.label("total_extras")
        )
        .join(
            batting_team_alias,
            Innings.batting_team_id == batting_team_alias.id
        )
        .join(
            bowling_team_alias,
            Innings.bowling_team_id == bowling_team_alias.id
        )
        .where(Innings.match_id == match_id)
        .order_by(Innings.innings_number.asc())
    )

    innings_result = await db.execute(innings_query)
    innings_rows = innings_result.all()

    innings_response = []

    for row in innings_rows:
        (
            innings_record,
            batting_team,
            bowling_team,
            total_extras
        ) = row

        completed_overs = innings_record.legal_balls // 6
        remaining_balls = innings_record.legal_balls % 6

        overs = f"{completed_overs}.{remaining_balls}"

        if innings_record.legal_balls > 0:
            run_rate = round(
                innings_record.total_runs
                / (innings_record.legal_balls / 6),
                2
            )
        else:
            run_rate = 0.0

        innings_response.append(
            ScoreboardInnings(
                id=innings_record.id,
                innings_number=innings_record.innings_number,
                batting_team_id=batting_team.id,
                batting_team_name=batting_team.name,
                batting_team_short_name=batting_team.short_name,
                bowling_team_id=bowling_team.id,
                bowling_team_name=bowling_team.name,
                bowling_team_short_name=bowling_team.short_name,
                total_runs=innings_record.total_runs,
                wickets=innings_record.wickets,
                legal_balls=innings_record.legal_balls,
                overs=overs,
                run_rate=run_rate,
                total_extras=int(total_extras)
            )
        )

    delivery_query = (
        select(Delivery)
        .join(
            Innings,
            Delivery.innings_id == Innings.id
        )
        .where(Innings.match_id == match_id)
        .order_by(
            Innings.innings_number.desc(),
            Delivery.delivery_number.desc()
        )
        .limit(12)
    )

    delivery_result = await db.execute(delivery_query)

    recent_deliveries = list(
        delivery_result.scalars().all()
    )

    recent_deliveries.reverse()

    return MatchScoreboard(
        match_id=match.id,
        match_type=match.match_type,
        venue=match.venue,
        status=match.status,
        start_time=match.start_time,
        home_team_id=home_team.id,
        home_team_name=home_team.name,
        home_team_short_name=home_team.short_name,
        away_team_id=away_team.id,
        away_team_name=away_team.name,
        away_team_short_name=away_team.short_name,
        innings=innings_response,
        recent_deliveries=recent_deliveries
    )