from typing import Optional

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


class Database:
    """
    Creates and manages an asynchronous SQLAlchemy database connection.
    """

    def __init__(
        self,
        database_url: str,
        echo: bool = False,
        pool_size: int = 5,
        max_overflow: int = 10,
    ):
        connect_args = {}

        if database_url.startswith("sqlite+aiosqlite"):
            connect_args["check_same_thread"] = False

        engine_options = {
            "echo": echo,
            "pool_pre_ping": True,
            "connect_args": connect_args,
        }

        if not database_url.startswith("sqlite"):
            engine_options["pool_size"] = pool_size
            engine_options["max_overflow"] = max_overflow

        self.engine: AsyncEngine = create_async_engine(
            database_url,
            **engine_options,
        )

        self.session_factory = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )

    async def get_session(self):
        async with self.session_factory() as session:
            yield session

    async def create_tables(self):
        from . import models  # Ensure all model classes are registered.
        from .base import Base

        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    async def drop_tables(self):
        from . import models
        from .base import Base

        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)

    async def close(self):
        await self.engine.dispose()