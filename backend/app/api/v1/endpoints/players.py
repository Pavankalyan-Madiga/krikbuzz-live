from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role

from app.models.user import User

from app.schemas.player import PlayerCreate, PlayerResponse

from app.services.player_service import (
    create_player,
    get_all_players,
    get_players_by_team
)


router = APIRouter(
    prefix="/players",
    tags=["Players"]
)


@router.post(
    "/",
    response_model=PlayerResponse,
    status_code=status.HTTP_201_CREATED
)
async def add_player(
    player_data: PlayerCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    return await create_player(db, player_data)


@router.get(
    "/",
    response_model=list[PlayerResponse]
)
async def list_players(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_all_players(db)


@router.get(
    "/team/{team_id}",
    response_model=list[PlayerResponse]
)
async def list_players_by_team(
    team_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_players_by_team(db, team_id)
