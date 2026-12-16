from datetime import datetime, timezone

from app.core.logging import logger
from app.core.exceptions import WorkerNotFoundException
from app.schemas.worker_schema import (
    WorkerInfo,
    WorkerRegisterRequest,
    WorkerStatusUpdate,
)


class WorkerService:
    """Registers, tracks and manages distributed workers."""

    def __init__(self, worker_registry=None):
        self.worker_registry = worker_registry
        self.local_workers: dict[str, WorkerInfo] = {}

    def set_registry(self, worker_registry):
        self.worker_registry = worker_registry

    async def register_worker(
        self,
        request: WorkerRegisterRequest,
    ) -> WorkerInfo:

        worker = WorkerInfo(
            worker_id=request.worker_id,
            hostname=request.hostname,
            ip_address=request.ip_address,
            grpc_port=request.grpc_port,
            device=request.device,
            status="active",
            total_memory_mb=request.total_memory_mb,
            available_memory_mb=request.available_memory_mb,
            supported_models=request.supported_models,
            registered_at=datetime.now(timezone.utc),
            last_heartbeat=datetime.now(timezone.utc),
        )

        if self.worker_registry is not None:
            if hasattr(self.worker_registry, "register_worker"):
                result = self.worker_registry.register_worker(worker)

                if hasattr(result, "__await__"):
                    await result

        self.local_workers[worker.worker_id] = worker

        logger.info("Worker registered: %s", worker.worker_id)

        return worker

    def list_workers(self) -> list[WorkerInfo]:
        if self.worker_registry is not None:
            if hasattr(self.worker_registry, "list_workers"):
                result = self.worker_registry.list_workers()

                if isinstance(result, list):
                    return [
                        item if isinstance(item, WorkerInfo)
                        else WorkerInfo.model_validate(item)
                        for item in result
                    ]

        return list(self.local_workers.values())

    def get_worker(self, worker_id: str) -> WorkerInfo:
        if worker_id in self.local_workers:
            return self.local_workers[worker_id]

        if self.worker_registry is not None:
            if hasattr(self.worker_registry, "get_worker"):
                result = self.worker_registry.get_worker(worker_id)

                if result is not None:
                    if isinstance(result, WorkerInfo):
                        return result

                    return WorkerInfo.model_validate(result)

        raise WorkerNotFoundException(worker_id)

    async def update_worker_status(
        self,
        worker_id: str,
        update: WorkerStatusUpdate,
    ) -> WorkerInfo:

        worker = self.get_worker(worker_id)

        updated_worker = worker.model_copy(
            update={
                "status": update.status,
                "cpu_usage_percent": update.cpu_usage_percent,
                "memory_usage_percent": update.memory_usage_percent,
                "available_memory_mb": update.available_memory_mb,
                "last_heartbeat": datetime.now(timezone.utc),
            }
        )

        self.local_workers[worker_id] = updated_worker

        if self.worker_registry is not None:
            if hasattr(self.worker_registry, "update_worker"):
                result = self.worker_registry.update_worker(
                    worker_id,
                    updated_worker.model_dump(mode="json"),
                )

                if hasattr(result, "__await__"):
                    await result

        logger.info(
            "Worker status updated: %s -> %s",
            worker_id,
            update.status,
        )

        return updated_worker

    async def remove_worker(self, worker_id: str) -> bool:
        self.get_worker(worker_id)

        if self.worker_registry is not None:
            if hasattr(self.worker_registry, "remove_worker"):
                result = self.worker_registry.remove_worker(worker_id)

                if hasattr(result, "__await__"):
                    await result

        self.local_workers.pop(worker_id, None)

        logger.info("Worker removed: %s", worker_id)

        return True