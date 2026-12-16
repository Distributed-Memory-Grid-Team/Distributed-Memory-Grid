from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.user import User


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, user_data: dict):
        user = User(**user_data)

        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)

        return user

    async def get_by_id(self, user_id: int):
        result = await self.session.execute(
            select(User).where(User.id == user_id)
        )

        return result.scalar_one_or_none()

    async def get_by_email(self, email: str):
        result = await self.session.execute(
            select(User).where(User.email == email)
        )

        return result.scalar_one_or_none()

    async def get_by_username(self, username: str):
        result = await self.session.execute(
            select(User).where(User.username == username)
        )

        return result.scalar_one_or_none()

    async def list_users(self, skip: int = 0, limit: int = 100):
        result = await self.session.execute(
            select(User)
            .order_by(User.id)
            .offset(skip)
            .limit(limit)
        )

        return list(result.scalars().all())

    async def update(self, user_id: int, update_data: dict):
        user = await self.get_by_id(user_id)

        if user is None:
            return None

        for key, value in update_data.items():
            if key not in {"id", "created_at"} and hasattr(user, key):
                setattr(user, key, value)

        await self.session.commit()
        await self.session.refresh(user)

        return user

    async def delete(self, user_id: int):
        user = await self.get_by_id(user_id)

        if user is None:
            return False

        await self.session.delete(user)
        await self.session.commit()

        return True