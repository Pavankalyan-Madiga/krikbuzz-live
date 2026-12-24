from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role

from app.models.user import User

from app.schemas.team import TeamCreate, TeamResponse

from app.services.team_service import (
    create_team,
    get_all_teams
)


router = APIRouter(
    prefix="/teams",
    tags=["Teams"]
)


@router.post(
    "/",
    response_model=TeamResponse,
    status_code=status.HTTP_201_CREATED
)
async def add_team(
    team_data: TeamCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    return await create_team(db, team_data)


@router.get(
    "/",
    response_model=list[TeamResponse]
)
async def list_teams(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_all_teams(db)
