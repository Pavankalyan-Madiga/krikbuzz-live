from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User

from app.schemas.scoreboard import MatchScoreboard

from app.services.scoreboard_service import (
    get_match_scoreboard
)


router = APIRouter(
    prefix="/scoreboard",
    tags=["Live Scoreboard"]
)


@router.get(
    "/{match_id}",
    response_model=MatchScoreboard
)
async def get_scoreboard(
    match_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_match_scoreboard(
        db,
        match_id
    )
