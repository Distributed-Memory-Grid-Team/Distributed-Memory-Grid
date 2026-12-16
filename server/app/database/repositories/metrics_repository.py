from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.metrics import Metric


class MetricsRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, metric_data: dict):
        metric = Metric(**metric_data)

        self.session.add(metric)
        await self.session.commit()
        await self.session.refresh(metric)

        return metric

    async def create_many(self, metrics_data: list[dict]):
        metrics = [
            Metric(**item)
            for item in metrics_data
        ]

        self.session.add_all(metrics)
        await self.session.commit()

        return metrics

    async def list_metrics(
        self,
        skip: int = 0,
        limit: int = 100,
        metric_name: str = None,
        worker_id: str = None,
        model_id: str = None,
    ):
        query = select(Metric)

        if metric_name:
            query = query.where(
                Metric.metric_name == metric_name
            )

        if worker_id:
            query = query.where(
                Metric.worker_id == worker_id
            )

        if model_id:
            query = query.where(
                Metric.model_id == model_id
            )

        result = await self.session.execute(
            query
            .order_by(Metric.id.desc())
            .offset(skip)
            .limit(limit)
        )

        return list(result.scalars().all())

    async def get_average(
        self,
        metric_name: str,
        minutes: int = 60,
    ):
        since = datetime.now(timezone.utc) - timedelta(
            minutes=minutes
        )

        result = await self.session.execute(
            select(func.avg(Metric.metric_value)).where(
                Metric.metric_name == metric_name,
                Metric.created_at >= since,
            )
        )

        return result.scalar_one_or_none()

    async def delete_before(self, before: datetime):
        result = await self.session.execute(
            select(Metric).where(
                Metric.created_at < before
            )
        )

        metrics = list(result.scalars().all())

        for metric in metrics:
            await self.session.delete(metric)

        await self.session.commit()

        return len(metrics)