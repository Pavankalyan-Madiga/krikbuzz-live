import asyncio
import logging
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.simulator_state import SimulatorState
from app.services.simulator_service import simulate_one_delivery


logger = logging.getLogger(__name__)

SIMULATION_INTERVAL = 3

active_simulators: dict[str, asyncio.Task] = {}


async def mark_simulator_stopped(match_id: UUID):
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(SimulatorState).where(
                SimulatorState.match_id == match_id
            )
        )

        simulator_state = result.scalar_one_or_none()

        if simulator_state is not None:
            simulator_state.is_running = False
            await db.commit()


async def run_simulator(match_id: UUID):
    match_key = str(match_id)

    logger.info(
        "Simulator started for match %s",
        match_key
    )

    try:
        while True:
            async with AsyncSessionLocal() as db:
                try:
                    delivery = await simulate_one_delivery(
                        db=db,
                        match_id=match_id
                    )

                    logger.info(
                        "Match %s: delivery %s",
                        match_key,
                        delivery.delivery_number
                    )

                except HTTPException as exc:
                    if exc.detail == "Simulator is not running":
                        break

                    if exc.detail in [
                        "First innings completed. Second innings started.",
                        "Match completed"
                    ]:
                        logger.info(
                            "Match %s lifecycle update: %s",
                            match_key,
                            exc.detail
                        )

                        if exc.detail == "Match completed":
                            break

                    else:
                        logger.error(
                            "Simulator error for %s: %s",
                            match_key,
                            exc.detail
                        )

                        await mark_simulator_stopped(match_id)
                        break

                except Exception:
                    logger.exception(
                        "Unexpected simulator error for %s",
                        match_key
                    )

                    await mark_simulator_stopped(match_id)
                    break

            await asyncio.sleep(SIMULATION_INTERVAL)

    finally:
        current_task = asyncio.current_task()

        if active_simulators.get(match_key) is current_task:
            active_simulators.pop(match_key, None)

        logger.info(
            "Simulator task finished for match %s",
            match_key
        )


def start_simulator_task(match_id: UUID) -> bool:
    match_key = str(match_id)

    existing_task = active_simulators.get(match_key)

    if existing_task is not None and not existing_task.done():
        return False

    task = asyncio.create_task(
        run_simulator(match_id)
    )

    active_simulators[match_key] = task

    return True


def is_simulator_task_active(match_id: UUID) -> bool:
    task = active_simulators.get(str(match_id))

    return task is not None and not task.done()
