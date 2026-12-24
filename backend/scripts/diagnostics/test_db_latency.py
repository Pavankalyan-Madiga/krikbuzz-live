
import asyncio
import time

from sqlalchemy import text
from app.core.database import engine


async def main():
    try:
        async with engine.connect() as connection:

            for i in range(5):
                start = time.perf_counter()

                await connection.execute(text("SELECT 1"))

                query_time = time.perf_counter() - start

                print(
                    f"Query {i + 1}: {query_time:.3f} seconds"
                )

    except Exception as error:
        print("Database test failed:", error)

    finally:
        await engine.dispose()


asyncio.run(main())
