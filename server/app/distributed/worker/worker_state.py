
"""
Worker state management.

Tracks worker lifecycle, health, current execution task,
resource utilization, and state transitions.
"""

import asyncio
import logging
from copy import deepcopy
from datetime import datetime, timezone
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


class WorkerStatus(str, Enum):
    INITIALIZING = "initializing"
    REGISTERING = "registering"
    IDLE = "idle"
    BUSY = "busy"
    DRAINING = "draining"
    UNHEALTHY = "unhealthy"
    FAILED = "failed"
    STOPPED = "stopped"


class WorkerState:
    """
    Maintains the current state of a worker node.

    All state mutations are protected by an asyncio lock.
    """

    ALLOWED_TRANSITIONS = {
        WorkerStatus.INITIALIZING: {
            WorkerStatus.REGISTERING,
            WorkerStatus.FAILED,
            WorkerStatus.STOPPED,
        },
        WorkerStatus.REGISTERING: {
            WorkerStatus.IDLE,
            WorkerStatus.UNHEALTHY,
            WorkerStatus.FAILED,
            WorkerStatus.STOPPED,
        },
        WorkerStatus.IDLE: {
            WorkerStatus.BUSY,
            WorkerStatus.DRAINING,
            WorkerStatus.UNHEALTHY,
            WorkerStatus.FAILED,
            WorkerStatus.STOPPED,
        },
        WorkerStatus.BUSY: {
            WorkerStatus.IDLE,
            WorkerStatus.DRAINING,
            WorkerStatus.UNHEALTHY,
            WorkerStatus.FAILED,
            WorkerStatus.STOPPED,
        },
        WorkerStatus.DRAINING: {
            WorkerStatus.IDLE,
            WorkerStatus.STOPPED,
            WorkerStatus.FAILED,
            WorkerStatus.UNHEALTHY,
        },
        WorkerStatus.UNHEALTHY: {
            WorkerStatus.IDLE,
            WorkerStatus.BUSY,
            WorkerStatus.FAILED,
            WorkerStatus.STOPPED,
        },
        WorkerStatus.FAILED: {
            WorkerStatus.STOPPED,
        },
        WorkerStatus.STOPPED: set(),
    }

    def __init__(
        self,
        worker_id: str,
        initial_status: WorkerStatus = WorkerStatus.INITIALIZING,
        metadata: dict[str, Any] | None = None,
    ):
        if not worker_id:
            raise ValueError("worker_id cannot be empty")

        self.worker_id = worker_id
        self.status = initial_status

        self.metadata = deepcopy(metadata or {})
        self.resources: dict[str, Any] = {}

        self.current_task_id: str | None = None
        self.completed_tasks = 0
        self.failed_tasks = 0

        self.created_at = datetime.now(timezone.utc)
        self.updated_at = self.created_at
        self.last_heartbeat: datetime | None = None
        self.last_error: str | None = None

        self._lock = asyncio.Lock()

    async def transition_to(
        self,
        new_status: WorkerStatus,
        force: bool = False,
    ) -> None:
        """Change worker status after validating the transition."""

        if not isinstance(new_status, WorkerStatus):
            new_status = WorkerStatus(new_status)

        async with self._lock:
            if new_status == self.status:
                return

            allowed = self.ALLOWED_TRANSITIONS[self.status]

            if not force and new_status not in allowed:
                raise ValueError(
                    f"Invalid worker state transition: "
                    f"{self.status.value} -> {new_status.value}"
                )

            old_status = self.status
            self.status = new_status
            self.updated_at = datetime.now(timezone.utc)

            if new_status in {
                WorkerStatus.FAILED,
                WorkerStatus.UNHEALTHY,
            }:
                self.current_task_id = None

            if new_status in {
                WorkerStatus.IDLE,
                WorkerStatus.STOPPED,
                WorkerStatus.FAILED,
            }:
                self.current_task_id = None

            logger.info(
                "Worker %s state changed: %s -> %s",
                self.worker_id,
                old_status.value,
                new_status.value,
            )

    async def set_busy(self, task_id: str) -> None:
        """Mark the worker as executing a task."""

        if not task_id:
            raise ValueError("task_id cannot be empty")

        async with self._lock:
            if self.status != WorkerStatus.IDLE:
                raise RuntimeError(
                    f"Worker cannot accept a task while "
                    f"status is {self.status.value}"
                )

            self.status = WorkerStatus.BUSY
            self.current_task_id = task_id
            self.updated_at = datetime.now(timezone.utc)

    async def complete_task(self, success: bool = True) -> None:
        """Record task completion and return worker to idle."""

        async with self._lock:
            if self.status != WorkerStatus.BUSY:
                raise RuntimeError(
                    "Worker is not currently executing a task"
                )

            if success:
                self.completed_tasks += 1
            else:
                self.failed_tasks += 1

            self.current_task_id = None
            self.status = WorkerStatus.IDLE
            self.updated_at = datetime.now(timezone.utc)

    async def update_resources(
        self,
        resources: dict[str, Any],
    ) -> None:
        """Update CPU, memory, GPU and other resource information."""

        if not isinstance(resources, dict):
            raise TypeError("resources must be a dictionary")

        async with self._lock:
            self.resources = deepcopy(resources)
            self.updated_at = datetime.now(timezone.utc)

    async def update_metadata(
        self,
        metadata: dict[str, Any],
    ) -> None:
        """Update worker metadata."""

        if not isinstance(metadata, dict):
            raise TypeError("metadata must be a dictionary")

        async with self._lock:
            self.metadata.update(deepcopy(metadata))
            self.updated_at = datetime.now(timezone.utc)

    async def record_heartbeat(self) -> None:
        """Record the latest successfully received heartbeat."""

        async with self._lock:
            now = datetime.now(timezone.utc)
            self.last_heartbeat = now
            self.updated_at = now

    async def record_error(self, error: Exception | str) -> None:
        """Record the latest worker error."""

        async with self._lock:
            self.last_error = str(error)
            self.updated_at = datetime.now(timezone.utc)

    async def mark_unhealthy(
        self,
        reason: str | None = None,
    ) -> None:
        """Mark the worker unhealthy."""

        async with self._lock:
            if self.status in {
                WorkerStatus.STOPPED,
                WorkerStatus.FAILED,
            }:
                return

            self.status = WorkerStatus.UNHEALTHY
            self.current_task_id = None
            self.last_error = reason
            self.updated_at = datetime.now(timezone.utc)

            logger.warning(
                "Worker %s marked unhealthy: %s",
                self.worker_id,
                reason,
            )

    async def mark_failed(
        self,
        reason: str | None = None,
    ) -> None:
        """Mark the worker as failed."""

        async with self._lock:
            if self.status == WorkerStatus.STOPPED:
                return

            self.status = WorkerStatus.FAILED
            self.current_task_id = None
            self.last_error = reason
            self.updated_at = datetime.now(timezone.utc)

            logger.error(
                "Worker %s marked failed: %s",
                self.worker_id,
                reason,
            )

    async def mark_stopped(self) -> None:
        """Mark the worker as stopped."""

        await self.transition_to(
            WorkerStatus.STOPPED,
            force=True,
        )

    async def get_snapshot(self) -> dict[str, Any]:
        """Return a consistent snapshot of worker state."""

        async with self._lock:
            return {
                "worker_id": self.worker_id,
                "status": self.status.value,
                "metadata": deepcopy(self.metadata),
                "resources": deepcopy(self.resources),
                "current_task_id": self.current_task_id,
                "completed_tasks": self.completed_tasks,
                "failed_tasks": self.failed_tasks,
                "created_at": self.created_at.isoformat(),
                "updated_at": self.updated_at.isoformat(),
                "last_heartbeat": (
                    self.last_heartbeat.isoformat()
                    if self.last_heartbeat
                    else None
                ),
                "last_error": self.last_error,
                "is_available": (
                    self.status == WorkerStatus.IDLE
                ),
                "is_healthy": (
                    self.status not in {
                        WorkerStatus.UNHEALTHY,
                        WorkerStatus.FAILED,
                        WorkerStatus.STOPPED,
                    }
                ),
            }

    async def is_available(self) -> bool:
        async with self._lock:
            return self.status == WorkerStatus.IDLE

    async def is_healthy(self) -> bool:
        async with self._lock:
            return self.status not in {
                WorkerStatus.UNHEALTHY,
                WorkerStatus.FAILED,
                WorkerStatus.STOPPED,
            }

    async def get_status(self) -> dict[str, Any]:
        return await self.get_snapshot()
