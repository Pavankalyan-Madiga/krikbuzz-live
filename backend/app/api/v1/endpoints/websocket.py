import asyncio
import logging
import time
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from jose import JWTError
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.security import decode_access_token
from app.models.user import User
from app.models.match import Match
from app.models.match_event import MatchEvent
from app.services.websocket_manager import manager


router = APIRouter()
logger = logging.getLogger(__name__)


def ws_debug(message: str):
    print(f"[WS DEBUG] {message}", flush=True)


async def fetch_events(match_id: UUID, after_sequence: int):
    """Fetch events after a given sequence number."""

    async with AsyncSessionLocal() as db:

        result = await db.execute(
            select(MatchEvent)
            .where(
                MatchEvent.match_id == match_id,
                MatchEvent.sequence_number > after_sequence
            )
            .order_by(MatchEvent.sequence_number.asc())
        )

        return result.scalars().all()


async def send_events(websocket, events, last_sequence):
    """Send events in sequence order and return the latest sequence."""

    for event in events:

        await websocket.send_json({
            "sequence_number": event.sequence_number,
            "event_type": event.event_type,
            "payload": event.payload,
            "created_at": event.created_at.isoformat()
        })

        last_sequence = event.sequence_number

    return last_sequence


@router.websocket("/ws/matches/{match_id}")
async def match_websocket(
    websocket: WebSocket,
    match_id: UUID,
    token: str,
    last_event_id: int = 0
):
    match_id_string = str(match_id)
    connected = False

    await websocket.accept()

    try:
        # 1. Validate JWT
        ws_debug(f"Validating connection for match={match_id_string}")

        try:
            payload = decode_access_token(token)

            user_id = payload.get("sub")

            if not user_id:
                raise ValueError("Missing user ID")

            user_uuid = UUID(user_id)

        except (JWTError, ValueError, TypeError):

            await websocket.close(
                code=1008,
                reason="Invalid or expired token"
            )
            return

        # 2. Validate user and match
        async with AsyncSessionLocal() as db:

            user_result = await db.execute(
                select(User).where(User.id == user_uuid)
            )

            user = user_result.scalar_one_or_none()

            if user is None or not user.is_active:

                await websocket.close(
                    code=1008,
                    reason="User not found or inactive"
                )
                return

            match_result = await db.execute(
                select(Match).where(Match.id == match_id)
            )

            match = match_result.scalar_one_or_none()

            if match is None:

                await websocket.close(
                    code=1008,
                    reason="Match not found"
                )
                return

        ws_debug("User and match validated")

        # 3. Fetch historical events OUTSIDE the match lock
        replay_start = time.perf_counter()

        ws_debug("Starting historical replay")

        missed_events = await fetch_events(
            match_id,
            last_event_id
        )

        ws_debug(
            f"Fetched {len(missed_events)} historical events "
            f"in {time.perf_counter() - replay_start:.3f}s"
        )

        last_sequence = await send_events(
            websocket,
            missed_events,
            last_event_id
        )

        ws_debug(
            f"Historical replay completed. Last sequence={last_sequence}"
        )

        # 4. Acquire match lock for final catch-up and registration
        match_lock = manager.get_match_lock(match_id_string)

        lock_start = time.perf_counter()

        ws_debug("Waiting for final registration lock")

        async with match_lock:

            ws_debug(
                f"Registration lock acquired after "
                f"{time.perf_counter() - lock_start:.3f}s"
            )

            # 5. Fetch events created during historical replay
            catchup_events = await fetch_events(
                match_id,
                last_sequence
            )

            ws_debug(
                f"Final catch-up fetched {len(catchup_events)} events"
            )

            # 6. Send catch-up events before registration
            last_sequence = await send_events(
                websocket,
                catchup_events,
                last_sequence
            )

            # 7. Register connection
            await manager.register_locked(
                websocket,
                match_id_string,
                last_sequence
            )

            connected = True

            # 8. Notify client
            await websocket.send_json({
                "event_type": "connection_ready",
                "match_id": match_id_string,
                "last_sequence": last_sequence
            })

            ws_debug(
                f"Client registered successfully. "
                f"Last sequence={last_sequence}"
            )

        # 9. Keep connection alive
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        ws_debug(f"Client disconnected: {match_id_string}")

    except asyncio.CancelledError:
        raise

    except Exception:
        logger.exception(
            "Unexpected WebSocket error for match %s",
            match_id_string
        )

        try:
            await websocket.close(
                code=1011,
                reason="Internal server error"
            )
        except Exception:
            pass

    finally:
        # 10. Cleanup
        if connected:

            try:
                await manager.disconnect(
                    websocket,
                    match_id_string
                )

                ws_debug(
                    f"Connection cleanup completed: {match_id_string}"
                )

            except Exception:
                logger.exception(
                    "WebSocket cleanup failed for match %s",
                    match_id_string
                )
