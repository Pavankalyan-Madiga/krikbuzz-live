from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.player import Player
from app.models.team import Team


async def create_player(
    db: AsyncSession,
    player_data
):

    team_result = await db.execute(
        select(Team).where(Team.id == player_data.team_id)
    )

    team = team_result.scalar_one_or_none()

    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )

    player = Player(
        team_id=player_data.team_id,
        full_name=player_data.full_name.strip(),
        role=player_data.role.strip(),
        batting_style=player_data.batting_style,
        bowling_style=player_data.bowling_style,
        jersey_number=player_data.jersey_number
    )

    db.add(player)

    await db.commit()
    await db.refresh(player)

    return player


async def get_all_players(db: AsyncSession):

    result = await db.execute(
        select(Player).order_by(Player.full_name)
    )

    return result.scalars().all()


async def get_players_by_team(
    db: AsyncSession,
    team_id
):

    team_result = await db.execute(
        select(Team).where(Team.id == team_id)
    )

    team = team_result.scalar_one_or_none()

    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )

    result = await db.execute(
        select(Player)
        .where(Player.team_id == team_id)
        .order_by(Player.full_name)
    )

    return result.scalars().all()
