import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any

from app.core.logging import logger


class TaskDispatcher:
    """
    Assigns tasks to available worker nodes.

    Supports:
    - Worker selection
    - Task assignment
    - Task tracking
    - Task completion and failure tracking
    """

    def __init__(self, worker_registry):
        self.worker_registry = worker_registry
        self.tasks: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    async def dispatch_task(
        self,
        task_type: str,
        payload: dict[str, Any],
        preferred_worker: str | None = None,
    ):
        workers = await self.worker_registry.get_active_workers()

        if preferred_worker:
            workers = [
                worker for worker in workers
                if worker["worker_id"] == preferred_worker
            ]

        if not workers:
            raise RuntimeError("No active workers available.")

        # Simple load-aware selection.
        selected_worker = min(
            workers,
            key=lambda worker: worker.get(
                "cpu_usage_percent", 0
            ),
        )

        task_id = str(uuid.uuid4())

        task = {
            "task_id": task_id,
            "task_type": task_type,
            "payload": payload,
            "worker_id": selected_worker["worker_id"],
            "status": "pending",
            "result": None,
            "error": None,
            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "completed_at": None,
        }

        async with self._lock:
            self.tasks[task_id] = task

        await self.worker_registry.update_worker(
            selected_worker["worker_id"],
            {"status": "busy"},
        )

        logger.info(
            "Task %s assigned to worker %s",
            task_id,
            selected_worker["worker_id"],
        )

        return task.copy()

    async def mark_running(self, task_id: str):
        async with self._lock:
            task = self.tasks.get(task_id)

            if task is None:
                raise KeyError(f"Task '{task_id}' not found.")

            task["status"] = "running"

            return task.copy()

    async def complete_task(
        self,
        task_id: str,
        result: Any,
    ):
        async with self._lock:
            task = self.tasks.get(task_id)

            if task is None:
                raise KeyError(f"Task '{task_id}' not found.")

            task["status"] = "completed"
            task["result"] = result
            task["completed_at"] = datetime.now(
                timezone.utc
            ).isoformat()

            worker_id = task["worker_id"]

        await self._release_worker(worker_id)

        logger.info("Task completed: %s", task_id)

        return task.copy()

    async def fail_task(
        self,
        task_id: str,
        error: str,
    ):
        async with self._lock:
            task = self.tasks.get(task_id)

            if task is None:
                raise KeyError(f"Task '{task_id}' not found.")

            task["status"] = "failed"
            task["error"] = error
            task["completed_at"] = datetime.now(
                timezone.utc
            ).isoformat()

            worker_id = task["worker_id"]

        await self._release_worker(worker_id)

        logger.error("Task failed: %s - %s", task_id, error)

        return task.copy()

    async def _release_worker(self, worker_id: str):
        worker = await self.worker_registry.get_worker(worker_id)

        if worker is not None and worker.get("status") == "busy":
            await self.worker_registry.update_worker(
                worker_id,
                {"status": "active"},
            )

    async def get_task(self, task_id: str):
        async with self._lock:
            task = self.tasks.get(task_id)

            return task.copy() if task else None

    async def list_tasks(self):
        async with self._lock:
            return [
                task.copy()
                for task in self.tasks.values()
            ]

    async def get_pending_tasks(self):
        async with self._lock:
            return [
                task.copy()
                for task in self.tasks.values()
                if task["status"] == "pending"
            ]