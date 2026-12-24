
import asyncio
import json
import os
import statistics
import time

import httpx
import websockets


BASE_HTTP = "http://127.0.0.1:8000/api/v1"
BASE_WS = "ws://127.0.0.1:8000/api/v1"

MATCH_ID = os.getenv("MATCH_ID", "")
FAN_TOKEN = os.getenv("FAN_TOKEN", "")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "")

CLIENT_COUNT = 50
TEST_DURATION = 20


async def websocket_client(
    client_id,
    token,
    received_events,
    connected_clients,
    ready_clients
):
    url = (
        f"{BASE_WS}/ws/matches/{MATCH_ID}"
        f"?token={token}&last_event_id=0"
    )

    try:
        async with websockets.connect(
            url,
            open_timeout=15,
            ping_interval=20,
            ping_timeout=20,
            max_size=2**20
        ) as websocket:

            connected_clients.add(client_id)

            print(
                f"Client {client_id + 1} connected"
            )

            async for message in websocket:

                received_at = time.perf_counter()

                try:
                    event = json.loads(message)
                except json.JSONDecodeError:
                    continue

                # Wait for server-side registration confirmation
                if event.get("event_type") == "connection_ready":

                    ready_clients.add(client_id)

                    print(
                        f"Client {client_id + 1} is ready"
                    )

                    continue

                # Record delivery events
                if event.get("event_type") == "delivery_recorded":

                    sequence = event.get("sequence_number")

                    if sequence is not None:

                        received_events[client_id].append({
                            "sequence": sequence,
                            "received_at": received_at
                        })

    except asyncio.CancelledError:
        raise

    except Exception as exc:

        print(
            f"Client {client_id + 1} error: {exc}"
        )


async def main():

    if not MATCH_ID or not FAN_TOKEN or not ADMIN_TOKEN:

        print(
            "Set MATCH_ID, FAN_TOKEN and ADMIN_TOKEN."
        )

        return

    received_events = {
        client_id: []
        for client_id in range(CLIENT_COUNT)
    }

    connected_clients = set()
    ready_clients = set()

    tasks = []

    simulator_started = False

    async with httpx.AsyncClient(timeout=30) as client:

        try:

            # Step 1: Connect 50 clients
            print(
                f"Connecting {CLIENT_COUNT} WebSocket clients..."
            )

            for client_id in range(CLIENT_COUNT):

                task = asyncio.create_task(
                    websocket_client(
                        client_id,
                        FAN_TOKEN,
                        received_events,
                        connected_clients,
                        ready_clients
                    )
                )

                tasks.append(task)

            # Step 2: Wait for all clients to register
            connection_deadline = time.monotonic() + 45

            while time.monotonic() < connection_deadline:

                if len(ready_clients) == CLIENT_COUNT:
                    break

                await asyncio.sleep(0.2)

            print("\n========== CONNECTION STATUS ==========")

            print(
                f"WebSocket connections: "
                f"{len(connected_clients)}/{CLIENT_COUNT}"
            )

            print(
                f"Registered clients: "
                f"{len(ready_clients)}/{CLIENT_COUNT}"
            )

            if len(ready_clients) != CLIENT_COUNT:

                print(
                    "Not all clients registered. "
                    "Aborting load test."
                )

                return

            # Step 3: Clear historical replay events
            # This ensures only new simulator events are measured.
            for events in received_events.values():
                events.clear()

            print(
                "\nAll clients are registered. "
                "Starting simulator..."
            )

            # Step 4: Start simulator using admin token
            response = await client.post(
                f"{BASE_HTTP}/simulator/{MATCH_ID}/start",
                headers={
                    "Authorization": f"Bearer {ADMIN_TOKEN}"
                }
            )

            print(
                "Simulator response:",
                response.status_code
            )

            print(response.text)

            if response.status_code not in (200, 201, 202):

                print("Could not start simulator.")

                return

            simulator_started = True

            # Step 5: Collect events
            print(
                f"\nCollecting events for "
                f"{TEST_DURATION} seconds..."
            )

            await asyncio.sleep(TEST_DURATION)

        finally:

            # Step 6: Stop simulator
            if simulator_started:

                print("\nStopping simulator...")

                try:

                    stop_response = await client.post(
                        f"{BASE_HTTP}/simulator/{MATCH_ID}/stop",
                        headers={
                            "Authorization": f"Bearer {ADMIN_TOKEN}"
                        }
                    )

                    print(
                        "Stop response:",
                        stop_response.status_code
                    )

                    print(stop_response.text)

                except Exception as exc:

                    print(
                        "Could not stop simulator:",
                        exc
                    )

            # Step 7: Close all WebSocket clients
            for task in tasks:
                task.cancel()

            await asyncio.gather(
                *tasks,
                return_exceptions=True
            )

    # Step 8: Calculate results

    client_sequences = {}

    for client_id, events in received_events.items():

        client_sequences[client_id] = {
            event["sequence"]
            for event in events
        }

    all_sequences = set()

    for sequences in client_sequences.values():
        all_sequences.update(sequences)

    expected_deliveries = (
        len(ready_clients) * len(all_sequences)
    )

    actual_deliveries = sum(
        len(sequences)
        for sequences in client_sequences.values()
    )

    coverage = (
        actual_deliveries / expected_deliveries * 100
        if expected_deliveries > 0
        else 0
    )

    # Step 9: Calculate client-to-client delivery spread
    event_skews = []

    for sequence in all_sequences:

        timestamps = []

        for events in received_events.values():

            for event in events:

                if event["sequence"] == sequence:
                    timestamps.append(event["received_at"])

        if len(timestamps) == len(ready_clients):

            event_skews.append(
                max(timestamps) - min(timestamps)
            )

    # Step 10: Print report
    print("\n========== WEBSOCKET LOAD TEST ==========")

    print(
        "Connected clients:",
        len(connected_clients)
    )

    print(
        "Registered clients:",
        len(ready_clients)
    )

    print(
        "Unique delivery events:",
        len(all_sequences)
    )

    print(
        "Expected deliveries:",
        expected_deliveries
    )

    print(
        "Unique deliveries received:",
        actual_deliveries
    )

    print(
        f"Delivery coverage: {coverage:.2f}%"
    )

    if event_skews:

        print(
            "Average client-to-client spread:",
            round(
                statistics.mean(event_skews) * 1000,
                2
            ),
            "ms"
        )

        print(
            "Maximum client-to-client spread:",
            round(
                max(event_skews) * 1000,
                2
            ),
            "ms"
        )

    else:

        print(
            "No delivery events were received "
            "by all registered clients."
        )

    print("\nEvents received per client:")

    for client_id in range(CLIENT_COUNT):

        print(
            f"Client {client_id + 1}: "
            f"{len(client_sequences[client_id])} unique events"
        )

    print("\nTest completed.")


if __name__ == "__main__":

    asyncio.run(main())
