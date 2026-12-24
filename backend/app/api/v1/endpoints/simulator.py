from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_role

from app.models.user import User
from app.models.simulator_state import SimulatorState
from app.models.match import Match

from app.schemas.delivery import DeliveryResponse

from app.services.simulator_service import simulate_one_delivery

from app.services.simulator_runner import (
    start_simulator_task,
    is_simulator_task_active,
)


router = APIRouter()


@router.post(
    "/simulator/{match_id}/step",
    response_model=DeliveryResponse
)
async def simulate_delivery(
    match_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    delivery = await simulate_one_delivery(
        db=db,
        match_id=match_id
    )

    return delivery


@router.post("/simulator/{match_id}/start")
async def start_simulator(
    match_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    state_result = await db.execute(
        select(SimulatorState)
        .where(SimulatorState.match_id == match_id)
        .with_for_update()
    )

    simulator_state = state_result.scalar_one_or_none()

    if simulator_state is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Simulator state not found"
        )

    match_result = await db.execute(
        select(Match)
        .where(Match.id == match_id)
        .with_for_update()
    )

    match = match_result.scalar_one_or_none()

    if match is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found"
        )

    if match.status.lower() == "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Completed matches cannot be restarted"
        )

    if simulator_state.current_innings_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active innings configured"
        )

    if simulator_state.is_running and is_simulator_task_active(match_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Simulator is already running"
        )

    simulator_state.is_running = True
    match.status = "live"

    await db.commit()

    task_started = start_simulator_task(match_id)

    if not task_started:
        await mark_start_failure(db, match_id)

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Simulator task is already active"
        )

    return {
        "message": "Simulator started successfully",
        "match_id": str(match_id),
        "status": "live",
        "interval_seconds": 3
    }


@router.post("/simulator/{match_id}/stop")
async def stop_simulator(
    match_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    result = await db.execute(
        select(SimulatorState)
        .where(SimulatorState.match_id == match_id)
        .with_for_update()
    )

    simulator_state = result.scalar_one_or_none()

    if simulator_state is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Simulator state not found"
        )

    if not simulator_state.is_running:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Simulator is already stopped"
        )

    simulator_state.is_running = False

    await db.commit()

    return {
        "message": "Simulator stop requested successfully",
        "match_id": str(match_id)
    }


async def mark_start_failure(
    db: AsyncSession,
    match_id: UUID
):
    result = await db.execute(
        select(SimulatorState)
        .where(SimulatorState.match_id == match_id)
    )

    simulator_state = result.scalar_one_or_none()

    if simulator_state is not None:
        simulator_state.is_running = False
        await db.commit()
