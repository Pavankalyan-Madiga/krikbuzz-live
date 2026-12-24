
import asyncio
import json
import os
import time

import websockets

MATCH_ID = os.getenv("MATCH_ID", "")
FAN_TOKEN = os.getenv("FAN_TOKEN", "")

async def main():

    url = (
        f"ws://127.0.0.1:8000/api/v1/ws/matches/"
        f"{MATCH_ID}?token={FAN_TOKEN}&last_event_id=0"
    )

    start_time = time.perf_counter()
    received_count = 0

    try:
        async with websockets.connect(
            url,
            open_timeout=15,
            close_timeout=10
        ) as websocket:

            print("WebSocket connected")

            while True:

                message = await asyncio.wait_for(
                    websocket.recv(),
                    timeout=60
                )

                event = json.loads(message)
                received_count += 1

                event_type = event.get("event_type")

                if event_type == "connection_ready":

                    elapsed = time.perf_counter() - start_time

                    print("\nSUCCESS: WebSocket registered")
                    print("Events received:", received_count - 1)
                    print("Last sequence:", event.get("last_sequence"))
                    print(f"Total connection time: {elapsed:.3f} seconds")

                    break

                print("Received:", event_type)

    except Exception as exc:
        print("FAILED:", type(exc).__name__, str(exc))


asyncio.run(main())
