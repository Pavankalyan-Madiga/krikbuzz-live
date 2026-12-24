from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.innings import Innings
from app.models.match import Match

from app.schemas.innings import (
    InningsCreate,
    InningsScoreUpdate
)


async def create_innings(
    db: AsyncSession,
    innings_data: InningsCreate
):
    # Check whether the match exists
    result = await db.execute(
        select(Match).where(
            Match.id == innings_data.match_id
        )
    )

    match = result.scalar_one_or_none()

    if match is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found"
        )

    # Check whether both teams belong to this match
    match_team_ids = {
        match.home_team_id,
        match.away_team_id
    }

    requested_team_ids = {
        innings_data.batting_team_id,
        innings_data.bowling_team_id
    }

    if requested_team_ids != match_team_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Batting and bowling teams must be the two teams registered for this match"
        )

    # Check whether this innings number already exists
    existing_result = await db.execute(
        select(Innings).where(
            Innings.match_id == innings_data.match_id,
            Innings.innings_number == innings_data.innings_number
        )
    )

    existing_innings = existing_result.scalar_one_or_none()

    if existing_innings is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This innings number already exists for the match"
        )

    # Create innings
    new_innings = Innings(
        match_id=innings_data.match_id,
        batting_team_id=innings_data.batting_team_id,
        bowling_team_id=innings_data.bowling_team_id,
        innings_number=innings_data.innings_number,
        total_runs=0,
        wickets=0,
        legal_balls=0
    )

    db.add(new_innings)

    try:
        await db.commit()
        await db.refresh(new_innings)

    except IntegrityError:
        await db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This innings already exists for the match"
        )

    except Exception:
        await db.rollback()
        raise

    return new_innings


async def get_all_innings(
    db: AsyncSession
):
    result = await db.execute(
        select(Innings).order_by(
            Innings.match_id,
            Innings.innings_number
        )
    )

    return result.scalars().all()


async def get_innings_by_id(
    db: AsyncSession,
    innings_id: UUID
):
    result = await db.execute(
        select(Innings).where(
            Innings.id == innings_id
        )
    )

    innings = result.scalar_one_or_none()

    if innings is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Innings not found"
        )

    return innings


async def update_innings_score(
    db: AsyncSession,
    innings_id: UUID,
    score_data: InningsScoreUpdate
):
    innings = await get_innings_by_id(
        db,
        innings_id
    )

    innings.total_runs = score_data.total_runs
    innings.wickets = score_data.wickets
    innings.legal_balls = score_data.legal_balls

    try:
        await db.commit()
        await db.refresh(innings)

    except Exception:
        await db.rollback()
        raise

    return innings
