from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.model_record import ModelRecord


class ModelRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, model_data: dict):
        record = ModelRecord(**model_data)

        self.session.add(record)
        await self.session.commit()
        await self.session.refresh(record)

        return record

    async def get_by_id(self, record_id: int):
        result = await self.session.execute(
            select(ModelRecord).where(
                ModelRecord.id == record_id
            )
        )

        return result.scalar_one_or_none()

    async def get_by_model_id(self, model_id: str):
        result = await self.session.execute(
            select(ModelRecord).where(
                ModelRecord.model_id == model_id
            )
        )

        return result.scalar_one_or_none()

    async def list_models(
        self,
        skip: int = 0,
        limit: int = 100,
    ):
        result = await self.session.execute(
            select(ModelRecord)
            .order_by(ModelRecord.id.desc())
            .offset(skip)
            .limit(limit)
        )

        return list(result.scalars().all())

    async def update(self, model_id: str, update_data: dict):
        record = await self.get_by_model_id(model_id)

        if record is None:
            return None

        for key, value in update_data.items():
            if key not in {"id", "model_id", "created_at"}:
                if hasattr(record, key):
                    setattr(record, key, value)

        await self.session.commit()
        await self.session.refresh(record)

        return record

    async def delete(self, model_id: str):
        record = await self.get_by_model_id(model_id)

        if record is None:
            return False

        await self.session.delete(record)
        await self.session.commit()

        return True

    async def set_loaded_status(
        self,
        model_id: str,
        is_loaded: bool,
    ):
        return await self.update(
            model_id,
            {
                "is_loaded": is_loaded,
                "status": "LOADED" if is_loaded else "UNLOADED",
            },
        )