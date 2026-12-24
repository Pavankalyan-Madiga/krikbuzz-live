import asyncio
import time

from sqlalchemy import text
from app.core.database import engine


async def main():
    for i in range(5):
        start = time.perf_counter()

        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))

        elapsed = time.perf_counter() - start

        print(f"Test {i + 1}: {elapsed:.3f} seconds")

    await engine.dispose()


asyncio.run(main())