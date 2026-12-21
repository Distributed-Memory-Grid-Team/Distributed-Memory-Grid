
"""
Distributed inference executor.

Dispatches inference tasks to available worker nodes,
executes tasks concurrently, and collects their results.

Worker communication is injected through an async callback so
the executor can use the existing gRPC transport.
"""

import asyncio
import inspect
import logging
import time
import uuid

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable

logger = logging.getLogger(__name__)


class ExecutionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ExecutionTask:
    task_id: str
    worker_id: str
    payload: dict[str, Any]

    status: ExecutionStatus = ExecutionStatus.PENDING

    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    started_at: datetime | None = None
    completed_at: datetime | None = None

    result: Any = None
    error: str | None = None
    execution_time: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "worker_id": self.worker_id,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "started_at": (
                self.started_at.isoformat()
                if self.started_at else None
            ),
            "completed_at": (
                self.completed_at.isoformat()
                if self.completed_at else None
            ),
            "execution_time": self.execution_time,
            "error": self.error,
        }


class DistributedExecutionError(RuntimeError):
    """Raised when distributed execution fails."""


class DistributedExecutor:
    """
    Asynchronous distributed inference executor.

    worker_provider:
        Async or synchronous callback returning available workers.

    task_sender:
        Async or synchronous callback accepting:
        (worker_id, payload) and returning the worker result.
    """

    def __init__(
        self,
        worker_provider: Callable[..., Any],
        task_sender: Callable[..., Any],
        max_concurrent_tasks: int = 32,
        task_timeout: float = 120.0,
        max_retries: int = 1,
    ):
        if not callable(worker_provider):
            raise TypeError("worker_provider must be callable")

        if not callable(task_sender):
            raise TypeError("task_sender must be callable")

        if max_concurrent_tasks < 1:
            raise ValueError(
                "max_concurrent_tasks must be at least 1"
            )

        if task_timeout <= 0:
            raise ValueError("task_timeout must be positive")

        if max_retries < 0:
            raise ValueError("max_retries cannot be negative")

        self.worker_provider = worker_provider
        self.task_sender = task_sender

        self.max_concurrent_tasks = max_concurrent_tasks
        self.task_timeout = task_timeout
        self.max_retries = max_retries

        self._semaphore = asyncio.Semaphore(
            max_concurrent_tasks
        )

        self._tasks: dict[str, ExecutionTask] = {}
        self._lock = asyncio.Lock()

        self._running = False

        self._completed_count = 0
        self._failed_count = 0
        self._cancelled_count = 0

    async def start(self) -> None:
        """Start the distributed executor."""

        if self._running:
            return

        self._running = True

        logger.info("Distributed executor started")

    async def stop(self) -> None:
        """Stop accepting new execution tasks."""

        self._running = False

        logger.info("Distributed executor stopped")

    async def _invoke(self, callback, *args):
        result = callback(*args)

        if inspect.isawaitable(result):
            return await result

        return result

    async def get_available_workers(self) -> list[Any]:
        """Retrieve currently available workers."""

        workers = await self._invoke(self.worker_provider)

        if not workers:
            return []

        if not isinstance(workers, (list, tuple)):
            raise TypeError(
                "worker_provider must return a list or tuple"
            )

        return list(workers)

    @staticmethod
    def _get_worker_id(worker: Any) -> str:
        """Extract a worker ID from a string or worker object."""

        if isinstance(worker, str):
            worker_id = worker
        elif isinstance(worker, dict):
            worker_id = worker.get("worker_id") or worker.get("node_id")
        else:
            worker_id = (
                getattr(worker, "worker_id", None)
                or getattr(worker, "node_id", None)
                or getattr(worker, "id", None)
            )

        if not worker_id:
            raise ValueError(
                f"Worker does not contain a valid ID: {worker!r}"
            )

        return str(worker_id)

    async def select_worker(
        self,
        excluded_workers: set[str] | None = None,
    ) -> str:
        """Select an available worker."""

        excluded_workers = excluded_workers or set()

        workers = await self.get_available_workers()

        candidates = [
            self._get_worker_id(worker)
            for worker in workers
        ]

        candidates = [
            worker_id
            for worker_id in candidates
            if worker_id not in excluded_workers
        ]

        if not candidates:
            raise DistributedExecutionError(
                "No available worker nodes"
            )

        # Simple round-robin selection.
        selected = candidates[
            int(time.monotonic_ns()) % len(candidates)
        ]

        return selected

    async def submit(
        self,
        payload: dict[str, Any],
        worker_id: str | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """
        Submit one inference task.

        If worker_id is omitted, an available worker is selected.
        Failed tasks may be retried on another worker.
        """

        if not self._running:
            raise RuntimeError(
                "Distributed executor is not running"
            )

        if not isinstance(payload, dict):
            raise TypeError("payload must be a dictionary")

        task_id = str(uuid.uuid4())

        task = ExecutionTask(
            task_id=task_id,
            worker_id=worker_id or "unassigned",
            payload=payload,
        )

        async with self._lock:
            self._tasks[task_id] = task

        effective_timeout = (
            timeout if timeout is not None
            else self.task_timeout
        )

        if effective_timeout <= 0:
            raise ValueError("timeout must be positive")

        try:
            async with self._semaphore:
                return await asyncio.wait_for(
                    self._execute(task),
                    timeout=effective_timeout,
                )

        except asyncio.TimeoutError:
            task.status = ExecutionStatus.FAILED
            task.error = "Task execution timed out"
            task.completed_at = datetime.now(timezone.utc)
            self._failed_count += 1

            raise DistributedExecutionError(
                f"Task {task_id} timed out"
            )

        except asyncio.CancelledError:
            task.status = ExecutionStatus.CANCELLED
            task.completed_at = datetime.now(timezone.utc)
            self._cancelled_count += 1
            raise

        except Exception as exc:
            if task.status != ExecutionStatus.FAILED:
                task.status = ExecutionStatus.FAILED
                task.error = str(exc)
                task.completed_at = datetime.now(timezone.utc)
                self._failed_count += 1

            raise

    async def _execute(
        self,
        task: ExecutionTask,
    ) -> dict[str, Any]:
        """Execute a task with worker retry support."""

        task.status = ExecutionStatus.RUNNING
        task.started_at = datetime.now(timezone.utc)

        started = time.monotonic()
        excluded_workers: set[str] = set()

        try:
            for attempt in range(self.max_retries + 1):
                selected_worker = (
                    task.worker_id
                    if attempt == 0
                    and task.worker_id != "unassigned"
                    else await self.select_worker(excluded_workers)
                )

                excluded_workers.add(selected_worker)
                task.worker_id = selected_worker

                try:
                    result = await self._invoke(
                        self.task_sender,
                        selected_worker,
                        {
                            "task_id": task.task_id,
                            **task.payload,
                        },
                    )

                    task.result = result
                    task.status = ExecutionStatus.COMPLETED
                    task.completed_at = datetime.now(
                        timezone.utc
                    )

                    task.execution_time = (
                        time.monotonic() - started
                    )

                    self._completed_count += 1

                    logger.info(
                        "Task %s completed by worker %s",
                        task.task_id,
                        selected_worker,
                    )

                    return {
                        "task_id": task.task_id,
                        "worker_id": selected_worker,
                        "status": task.status.value,
                        "result": result,
                        "execution_time": task.execution_time,
                    }

                except asyncio.CancelledError:
                    raise

                except Exception as exc:
                    logger.warning(
                        "Worker %s failed task %s: %s",
                        selected_worker,
                        task.task_id,
                        exc,
                    )

                    task.error = str(exc)

                    if attempt >= self.max_retries:
                        raise

            raise DistributedExecutionError(
                f"Task {task.task_id} failed on all attempts"
            )

        except Exception:
            task.status = ExecutionStatus.FAILED
            task.completed_at = datetime.now(timezone.utc)
            task.execution_time = time.monotonic() - started
            raise

    async def execute_batch(
        self,
        payloads: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Execute multiple inference tasks concurrently."""

        if not isinstance(payloads, list):
            raise TypeError("payloads must be a list")

        results = await asyncio.gather(
            *[
                self.submit(payload)
                for payload in payloads
            ],
            return_exceptions=True,
        )

        return [
            (
                {
                    "status": "failed",
                    "error": str(result),
                }
                if isinstance(result, Exception)
                else result
            )
            for result in results
        ]

    async def get_task(self, task_id: str) -> dict[str, Any] | None:
        """Retrieve task information."""

        async with self._lock:
            task = self._tasks.get(task_id)

            if task is None:
                return None

            return task.to_dict()

    async def get_all_tasks(self) -> list[dict[str, Any]]:
        """Retrieve all tracked tasks."""

        async with self._lock:
            return [
                task.to_dict()
                for task in self._tasks.values()
            ]

    async def get_status(self) -> dict[str, Any]:
        """Return executor metrics."""

        async with self._lock:
            return {
                "running": self._running,
                "max_concurrent_tasks": self.max_concurrent_tasks,
                "tracked_tasks": len(self._tasks),
                "completed_tasks": self._completed_count,
                "failed_tasks": self._failed_count,
                "cancelled_tasks": self._cancelled_count,
            }
