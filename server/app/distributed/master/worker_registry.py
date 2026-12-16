import asyncio
from datetime import datetime, timezone
from typing import Any

from app.core.logging import logger


class WorkerRegistry:
    """
    Central registry for all connected worker nodes.

    Stores worker information and provides methods for
    registering, updating, retrieving and removing workers.
    """

    def __init__(self):
        self._workers: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    async def register_worker(self, worker):
        """Register a new worker or update an existing worker."""

        worker_data = (
            worker.model_dump(mode="json")
            if hasattr(worker, "model_dump")
            else dict(worker)
        )

        worker_id = worker_data.get("worker_id")

        if not worker_id:
            raise ValueError("worker_id is required.")

        async with self._lock:
            existing = self._workers.get(worker_id, {})

            worker_data["registered_at"] = existing.get(
                "registered_at",
                worker_data.get(
                    "registered_at",
                    datetime.now(timezone.utc).isoformat(),
                ),
            )

            worker_data["last_heartbeat"] = (
                datetime.now(timezone.utc).isoformat()
            )

            self._workers[worker_id] = worker_data

        logger.info("Worker registered: %s", worker_id)

        return worker_data

    async def update_worker(
        self,
        worker_id: str,
        updates: dict[str, Any],
    ):
        """Update worker information."""

        async with self._lock:
            if worker_id not in self._workers:
                return None

            self._workers[worker_id].update(updates)

            self._workers[worker_id]["last_heartbeat"] = (
                datetime.now(timezone.utc).isoformat()
            )

            return self._workers[worker_id].copy()

    async def heartbeat(self, worker_id: str):
        """Update the last heartbeat timestamp."""

        return await self.update_worker(
            worker_id,
            {
                "status": "active",
                "last_heartbeat": datetime.now(
                    timezone.utc
                ).isoformat(),
            },
        )

    async def get_worker(self, worker_id: str):
        async with self._lock:
            worker = self._workers.get(worker_id)

            return worker.copy() if worker else None

    async def list_workers(self):
        async with self._lock:
            return [
                worker.copy()
                for worker in self._workers.values()
            ]

    async def remove_worker(self, worker_id: str):
        async with self._lock:
            removed = self._workers.pop(worker_id, None)

        if removed is not None:
            logger.info("Worker removed: %s", worker_id)
            return True

        return False

    async def get_active_workers(self):
        async with self._lock:
            return [
                worker.copy()
                for worker in self._workers.values()
                if worker.get("status") == "active"
            ]

    async def get_worker_count(self):
        async with self._lock:
            return len(self._workers)

    async def get_cluster_summary(self):
        workers = await self.list_workers()

        return {
            "total_workers": len(workers),
            "active_workers": sum(
                worker.get("status") == "active"
                for worker in workers
            ),
            "busy_workers": sum(
                worker.get("status") == "busy"
                for worker in workers
            ),
            "failed_workers": sum(
                worker.get("status") in (
                    "failed",
                    "unavailable",
                    "disconnected",
                )
                for worker in workers
            ),
        }