from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.team import Team


async def create_team(
    db: AsyncSession,
    team_data
):
    result = await db.execute(
        select(Team).where(
            (Team.name == team_data.name.strip()) |
            (Team.short_name == team_data.short_name.strip().upper())
        )
    )

    existing_team = result.scalar_one_or_none()

    if existing_team:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Team name or short name already exists"
        )

    team = Team(
        name=team_data.name.strip(),
        short_name=team_data.short_name.strip().upper(),
        country=team_data.country.strip(),
        logo_url=team_data.logo_url
    )

    db.add(team)
    await db.commit()
    await db.refresh(team)

    return team


async def get_all_teams(db: AsyncSession):
    result = await db.execute(
        select(Team).order_by(Team.name)
    )

    return result.scalars().all()
