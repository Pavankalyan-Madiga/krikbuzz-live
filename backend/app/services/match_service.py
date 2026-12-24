from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.models.match import Match
from app.models.team import Team
from app.schemas.match import MatchCreate


async def create_match(
    db: AsyncSession,
    match_data: MatchCreate
):
    if match_data.home_team_id == match_data.away_team_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Home and away teams cannot be the same"
        )

    result = await db.execute(
        select(Team).where(
            Team.id.in_([
                match_data.home_team_id,
                match_data.away_team_id
            ])
        )
    )

    teams = result.scalars().all()

    if len(teams) != 2:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or both teams were not found"
        )

    new_match = Match(
        home_team_id=match_data.home_team_id,
        away_team_id=match_data.away_team_id,
        match_type=match_data.match_type,
        venue=match_data.venue,
        start_time=match_data.start_time,
        status="scheduled"
    )

    db.add(new_match)

    try:
        await db.commit()
        await db.refresh(new_match)

    except Exception:
        await db.rollback()
        raise

    return new_match


async def get_all_matches(
    db: AsyncSession
):
    HomeTeam = aliased(Team)
    AwayTeam = aliased(Team)

    result = await db.execute(
        select(
            Match.id,
            Match.home_team_id,
            Match.away_team_id,

            HomeTeam.name.label("home_team_name"),
            AwayTeam.name.label("away_team_name"),

            Match.match_type,
            Match.venue,
            Match.status,
            Match.start_time,
            Match.created_at
        )
        .join(
            HomeTeam,
            HomeTeam.id == Match.home_team_id
        )
        .join(
            AwayTeam,
            AwayTeam.id == Match.away_team_id
        )
        .order_by(
            Match.start_time.desc()
        )
    )

    return [
        dict(row)
        for row in result.mappings().all()
    ]


async def get_match_by_id(
    db: AsyncSession,
    match_id: UUID
):
    result = await db.execute(
        select(Match).where(
            Match.id == match_id
        )
    )

    match = result.scalar_one_or_none()

    if match is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found"
        )

    return match


async def update_match_status(
    db: AsyncSession,
    match_id: UUID,
    new_status: str
):
    match = await get_match_by_id(db, match_id)

    allowed_statuses = [
        "scheduled",
        "live",
        "completed",
        "abandoned"
    ]

    if new_status not in allowed_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid match status"
        )

    match.status = new_status

    try:
        await db.commit()
        await db.refresh(match)

    except Exception:
        await db.rollback()
        raise

    return match
