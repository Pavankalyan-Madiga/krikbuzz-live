from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    require_role
)

from app.models.user import User

from app.schemas.delivery import (
    DeliveryCreate,
    DeliveryResponse
)

from app.services.delivery_service import (
    create_delivery,
    get_all_deliveries,
    get_delivery_by_id,
    get_deliveries_by_innings
)


router = APIRouter(
    prefix="/deliveries",
    tags=["Delivery Management"]
)


# Record a delivery (Admin only)
@router.post(
    "/",
    response_model=DeliveryResponse,
    status_code=status.HTTP_201_CREATED
)
async def record_delivery(
    delivery_data: DeliveryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    return await create_delivery(
        db,
        delivery_data
    )


# Get all deliveries (Authenticated users)
@router.get(
    "/",
    response_model=list[DeliveryResponse]
)
async def list_deliveries(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_all_deliveries(db)


# Get deliveries belonging to an innings
@router.get(
    "/innings/{innings_id}",
    response_model=list[DeliveryResponse]
)
async def list_innings_deliveries(
    innings_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_deliveries_by_innings(
        db,
        innings_id
    )


# Get delivery by ID
@router.get(
    "/{delivery_id}",
    response_model=DeliveryResponse
)
async def retrieve_delivery(
    delivery_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_delivery_by_id(
        db,
        delivery_id
    )
