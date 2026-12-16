import asyncio
from typing import Any

from app.core.logging import logger
from app.distributed.worker.worker_executor import WorkerExecutor


class WorkerManager:
    """
    Manages worker execution and task lifecycle.
    """

    def __init__(self, executor: WorkerExecutor | None = None):
        self.executor = executor or WorkerExecutor()

        self.tasks: dict[str, dict[str, Any]] = {}
        self._semaphore = asyncio.Semaphore(4)

        self.running = False

    async def start(self):
        self.running = True
        logger.info("Worker manager started.")

    async def stop(self):
        self.running = False
        logger.info("Worker manager stopped.")

    async def execute_task(
        self,
        task_id: str,
        task_type: str,
        payload: dict[str, Any],
    ):
        if not self.running:
            raise RuntimeError("Worker manager is not running.")

        if task_id in self.tasks:
            raise ValueError(f"Task '{task_id}' already exists.")

        self.tasks[task_id] = {
            "task_id": task_id,
            "task_type": task_type,
            "status": "pending",
            "result": None,
            "error": None,
        }

        async with self._semaphore:
            self.tasks[task_id]["status"] = "running"

            result = await self.executor.execute(
                task_type=task_type,
                payload=payload,
            )

            if result["success"]:
                self.tasks[task_id]["status"] = "completed"
                self.tasks[task_id]["result"] = result["result"]
            else:
                self.tasks[task_id]["status"] = "failed"
                self.tasks[task_id]["error"] = result["error"]

            return self.tasks[task_id].copy()

    def get_task(self, task_id: str):
        task = self.tasks.get(task_id)

        return task.copy() if task else None

    def get_all_tasks(self):
        return [
            task.copy()
            for task in self.tasks.values()
        ]

    def get_statistics(self):
        return {
            **self.executor.get_statistics(),
            "total_tasks": len(self.tasks),
            "worker_running": self.running,
        }