from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from .connection import Database


database = Database(
    database_url=settings.DATABASE_URL,
    echo=getattr(settings, "DEBUG", False),
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with database.session_factory() as session:
        yield session


# Alias for FastAPI dependency injection.
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_session():
        yield session