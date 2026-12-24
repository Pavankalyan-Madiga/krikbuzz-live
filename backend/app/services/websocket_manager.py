import asyncio
import logging
from typing import Dict

from fastapi import WebSocket


logger = logging.getLogger(__name__)


class ConnectionManager:

    def __init__(self):

        # Active WebSocket connections:
        # match_id -> {websocket: last_sequence}
        self.active_connections: Dict[
            str,
            Dict[WebSocket, int]
        ] = {}

        # Protects connection registration, removal and snapshots.
        self.match_locks: Dict[str, asyncio.Lock] = {}

        # Ensures broadcasts for a match are processed in order.
        # Network sends happen outside the match lock.
        self.broadcast_locks: Dict[str, asyncio.Lock] = {}

    def get_match_lock(self, match_id: str) -> asyncio.Lock:

        if match_id not in self.match_locks:
            self.match_locks[match_id] = asyncio.Lock()

        return self.match_locks[match_id]

    def get_broadcast_lock(self, match_id: str) -> asyncio.Lock:

        if match_id not in self.broadcast_locks:
            self.broadcast_locks[match_id] = asyncio.Lock()

        return self.broadcast_locks[match_id]

    async def register_locked(
        self,
        websocket: WebSocket,
        match_id: str,
        last_sequence: int
    ):

        # Caller must already hold the match lock.
        if match_id not in self.active_connections:
            self.active_connections[match_id] = {}

        self.active_connections[match_id][websocket] = last_sequence

        logger.info(
            "WebSocket registered for match %s. Connections: %s",
            match_id,
            len(self.active_connections[match_id])
        )

    async def disconnect(
        self,
        websocket: WebSocket,
        match_id: str
    ):

        match_lock = self.get_match_lock(match_id)

        async with match_lock:

            connections = self.active_connections.get(match_id)

            if connections is None:
                return

            connections.pop(websocket, None)

            if not connections:
                self.active_connections.pop(match_id, None)

            logger.info(
                "WebSocket disconnected from match %s",
                match_id
            )

    async def _send_to_connection(
        self,
        websocket: WebSocket,
        message: dict
    ) -> bool:

        try:

            await asyncio.wait_for(
                websocket.send_json(message),
                timeout=3.0
            )

            return True

        except Exception:

            logger.warning(
                "Failed to deliver WebSocket message",
                exc_info=True
            )

            return False

    async def broadcast(
        self,
        match_id: str,
        message: dict
    ):

        # Serialize broadcasts without blocking registration
        # during network transmission.
        broadcast_lock = self.get_broadcast_lock(match_id)

        async with broadcast_lock:

            match_lock = self.get_match_lock(match_id)

            # Take a snapshot under the short-lived match lock.
            async with match_lock:

                connections = self.active_connections.get(match_id)

                if not connections:
                    return

                sequence_number = message.get("sequence_number")

                targets = [
                    (websocket, last_sequence)
                    for websocket, last_sequence in connections.items()
                    if (
                        sequence_number is None
                        or sequence_number > last_sequence
                    )
                ]

            if not targets:
                return

            # IMPORTANT:
            # Network sends happen OUTSIDE the match lock.
            results = await asyncio.gather(
                *[
                    self._send_to_connection(websocket, message)
                    for websocket, _ in targets
                ],
                return_exceptions=True
            )

            # Update connection state after sending.
            async with match_lock:

                current_connections = self.active_connections.get(
                    match_id
                )

                if current_connections is None:
                    return

                for (websocket, _), result in zip(targets, results):

                    if websocket not in current_connections:
                        continue

                    success = result is True

                    if success:

                        if sequence_number is not None:
                            current_connections[websocket] = sequence_number

                    else:

                        current_connections.pop(websocket, None)

                if not current_connections:
                    self.active_connections.pop(match_id, None)

    async def get_connection_count(
        self,
        match_id: str
    ) -> int:

        match_lock = self.get_match_lock(match_id)

        async with match_lock:

            return len(
                self.active_connections.get(match_id, {})
            )


manager = ConnectionManager()
