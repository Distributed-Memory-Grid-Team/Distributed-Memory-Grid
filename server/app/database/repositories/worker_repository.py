from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.worker import Worker


class WorkerRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, worker_data: dict):
        worker = Worker(**worker_data)

        self.session.add(worker)
        await self.session.commit()
        await self.session.refresh(worker)

        return worker

    async def get_by_id(self, worker_id: int):
        result = await self.session.execute(
            select(Worker).where(Worker.id == worker_id)
        )

        return result.scalar_one_or_none()

    async def get_by_worker_id(self, worker_id: str):
        result = await self.session.execute(
            select(Worker).where(
                Worker.worker_id == worker_id
            )
        )

        return result.scalar_one_or_none()

    async def list_workers(
        self,
        skip: int = 0,
        limit: int = 100,
        active_only: bool = False,
    ):
        query = select(Worker)

        if active_only:
            query = query.where(Worker.is_active.is_(True))

        result = await self.session.execute(
            query
            .order_by(Worker.id.desc())
            .offset(skip)
            .limit(limit)
        )

        return list(result.scalars().all())

    async def update(self, worker_id: str, update_data: dict):
        worker = await self.get_by_worker_id(worker_id)

        if worker is None:
            return None

        for key, value in update_data.items():
            if key not in {"id", "worker_id", "created_at"}:
                if hasattr(worker, key):
                    setattr(worker, key, value)

        await self.session.commit()
        await self.session.refresh(worker)

        return worker

    async def update_heartbeat(
        self,
        worker_id: str,
        heartbeat_data: dict,
    ):
        return await self.update(worker_id, heartbeat_data)

    async def delete(self, worker_id: str):
        worker = await self.get_by_worker_id(worker_id)

        if worker is None:
            return False

        await self.session.delete(worker)
        await self.session.commit()

        return True