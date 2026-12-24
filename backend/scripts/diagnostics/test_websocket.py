import asyncio
import os
import websockets
from urllib.parse import urlencode


MATCH_ID = "e3b2d332-29fc-437e-9d5e-dd8b2ce9b674"

TOKEN = os.getenv("ACCESS_TOKEN")

if not TOKEN:
    raise ValueError("ACCESS_TOKEN environment variable is missing")

PARAMETERS = urlencode({
    "token": TOKEN,
    "last_event_id": 52
})

URL = (
    f"ws://127.0.0.1:8000/api/v1/ws/matches/"
    f"{MATCH_ID}?{PARAMETERS}"
)


async def test_websocket():

    print("Connecting to authenticated WebSocket...")

    try:
        async with websockets.connect(URL) as websocket:

            print("Authenticated WebSocket Connected Successfully!")
            print("Waiting for match events...\n")

            while True:
                message = await websocket.recv()

                print("Received Match Event:")
                print(message)
                print("-" * 50)

    except websockets.exceptions.InvalidStatus as error:
        print("WebSocket handshake failed:", error)

    except websockets.exceptions.ConnectionClosed as error:
        print("WebSocket connection closed:", error)


asyncio.run(test_websocket())
