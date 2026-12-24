from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role

from app.models.user import User

from app.schemas.match import (
    MatchCreate,
    MatchResponse,
    MatchStatusUpdate
)

from app.services.match_service import (
    create_match,
    get_all_matches,
    get_match_by_id,
    update_match_status
)


router = APIRouter(
    prefix="/matches",
    tags=["Match Management"]
)


# Create a new match (Admin only)
@router.post(
    "/",
    response_model=MatchResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_new_match(
    match_data: MatchCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    return await create_match(db, match_data)


# Get all matches (Authenticated users)
@router.get(
    "/",
    response_model=list[MatchResponse]
)
async def list_matches(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_all_matches(db)


# Get match by ID (Authenticated users)
@router.get(
    "/{match_id}",
    response_model=MatchResponse
)
async def retrieve_match(
    match_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_match_by_id(db, match_id)


# Update match status (Admin only)
@router.patch(
    "/{match_id}/status",
    response_model=MatchResponse
)
async def change_match_status(
    match_id: UUID,
    status_data: MatchStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    return await update_match_status(
        db,
        match_id,
        status_data.status
    )
