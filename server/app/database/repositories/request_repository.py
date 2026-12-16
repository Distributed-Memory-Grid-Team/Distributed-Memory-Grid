from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.inference_request import InferenceRequest


class RequestRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, request_data: dict):
        request = InferenceRequest(**request_data)

        self.session.add(request)
        await self.session.commit()
        await self.session.refresh(request)

        return request

    async def get_by_id(self, request_db_id: int):
        result = await self.session.execute(
            select(InferenceRequest).where(
                InferenceRequest.id == request_db_id
            )
        )

        return result.scalar_one_or_none()

    async def get_by_request_id(self, request_id: str):
        result = await self.session.execute(
            select(InferenceRequest).where(
                InferenceRequest.request_id == request_id
            )
        )

        return result.scalar_one_or_none()

    async def list_requests(
        self,
        skip: int = 0,
        limit: int = 100,
        status: str = None,
        user_id: int = None,
    ):
        query = select(InferenceRequest)

        if status:
            query = query.where(
                InferenceRequest.status == status
            )

        if user_id is not None:
            query = query.where(
                InferenceRequest.user_id == user_id
            )

        result = await self.session.execute(
            query
            .order_by(InferenceRequest.id.desc())
            .offset(skip)
            .limit(limit)
        )

        return list(result.scalars().all())

    async def update(self, request_id: str, update_data: dict):
        request = await self.get_by_request_id(request_id)

        if request is None:
            return None

        for key, value in update_data.items():
            if key not in {"id", "request_id", "created_at"}:
                if hasattr(request, key):
                    setattr(request, key, value)

        await self.session.commit()
        await self.session.refresh(request)

        return request

    async def delete(self, request_id: str):
        request = await self.get_by_request_id(request_id)

        if request is None:
            return False

        await self.session.delete(request)
        await self.session.commit()

        return True