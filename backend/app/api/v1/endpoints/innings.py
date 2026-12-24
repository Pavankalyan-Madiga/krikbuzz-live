from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    require_role
)

from app.models.user import User

from app.schemas.innings import (
    InningsCreate,
    InningsResponse,
    InningsScoreUpdate
)

from app.services.innings_service import (
    create_innings,
    get_all_innings,
    get_innings_by_id,
    update_innings_score
)


router = APIRouter(
    prefix="/innings",
    tags=["Innings Management"]
)


# Create innings (Admin only)
@router.post(
    "/",
    response_model=InningsResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_new_innings(
    innings_data: InningsCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    return await create_innings(
        db,
        innings_data
    )


# Get all innings (Authenticated users)
@router.get(
    "/",
    response_model=list[InningsResponse]
)
async def list_innings(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_all_innings(db)


# Get innings by ID (Authenticated users)
@router.get(
    "/{innings_id}",
    response_model=InningsResponse
)
async def retrieve_innings(
    innings_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_innings_by_id(
        db,
        innings_id
    )


# Update innings score (Admin only)
@router.patch(
    "/{innings_id}/score",
    response_model=InningsResponse
)
async def change_innings_score(
    innings_id: UUID,
    score_data: InningsScoreUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    return await update_innings_score(
        db,
        innings_id,
        score_data
    )
