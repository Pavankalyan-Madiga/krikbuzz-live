import asyncio

from sqlalchemy.ext.asyncio import create_async_engine
from app.core.config import settings


async def test_connection():

    engine = create_async_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True
    )

    try:
        async with engine.connect() as connection:

            result = await connection.exec_driver_sql(
                "SELECT version();"
            )

            print("Neon PostgreSQL Connected Successfully!")
            print(result.scalar())

    except Exception as error:
        print("Database connection failed:")
        print(error)

    finally:
        await engine.dispose()


asyncio.run(test_connection())
