
"""
Distributed Model Shard Manager.

Responsible for:
- Registering model shards.
- Assigning shards to workers.
- Tracking shard ownership and availability.
- Managing shard loading and unloading.
- Providing shard placement information.
- Supporting distributed model execution.

Actual model loading and tensor transfer are delegated
to injected callbacks.
"""

import asyncio
import logging

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Awaitable, Callable


logger = logging.getLogger(__name__)


class ShardStatus(str, Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    LOADING = "loading"
    READY = "ready"
    FAILED = "failed"
    UNLOADING = "unloading"
    UNLOADED = "unloaded"


class ShardStrategy(str, Enum):
    ROUND_ROBIN = "round_robin"
    LEAST_SHARDS = "least_shards"
    MANUAL = "manual"


@dataclass
class ModelShard:
    """Metadata describing one model shard."""

    shard_id: str
    model_id: str

    layer_start: int
    layer_end: int

    status: ShardStatus = ShardStatus.PENDING

    worker_id: str | None = None

    parameter_count: int = 0
    memory_required_mb: float = 0.0

    checkpoint_path: str | None = None

    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    updated_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def layer_count(self) -> int:
        return self.layer_end - self.layer_start + 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "shard_id": self.shard_id,
            "model_id": self.model_id,
            "layer_start": self.layer_start,
            "layer_end": self.layer_end,
            "layer_count": self.layer_count,
            "status": self.status.value,
            "worker_id": self.worker_id,
            "parameter_count": self.parameter_count,
            "memory_required_mb": self.memory_required_mb,
            "checkpoint_path": self.checkpoint_path,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "metadata": self.metadata,
        }


@dataclass
class WorkerShardInfo:
    """Tracks shard allocation for one worker."""

    worker_id: str

    assigned_shards: set[str] = field(default_factory=set)

    available_memory_mb: float = 0.0

    max_shards: int = 0

    active: bool = True

    @property
    def shard_count(self) -> int:
        return len(self.assigned_shards)


ShardLoadCallback = Callable[
    [str, ModelShard],
    Awaitable[Any] | Any,
]

ShardUnloadCallback = Callable[
    [str, ModelShard],
    Awaitable[Any] | Any,
]


class ModelShardError(Exception):
    """Raised when a model shard operation fails."""


class ModelShardManager:
    """
    Manages model shards across distributed workers.

    This class manages placement and lifecycle metadata.
    It does not itself split model tensors or transfer weights.
    """

    def __init__(
        self,
        strategy: ShardStrategy = ShardStrategy.LEAST_SHARDS,
        load_callback: ShardLoadCallback | None = None,
        unload_callback: ShardUnloadCallback | None = None,
    ):
        self.strategy = ShardStrategy(strategy)

        self.load_callback = load_callback
        self.unload_callback = unload_callback

        self._shards: dict[str, ModelShard] = {}
        self._workers: dict[str, WorkerShardInfo] = {}

        self._round_robin_index = 0

        self._lock = asyncio.Lock()
        self._running = False

    async def start(self) -> None:
        """Start the shard manager."""

        if self._running:
            return

        self._running = True

        logger.info("Model shard manager started")

    async def stop(self) -> None:
        """Stop the shard manager."""

        self._running = False

        logger.info("Model shard manager stopped")

    async def register_worker(
        self,
        worker_id: str,
        available_memory_mb: float = 0.0,
        max_shards: int = 0,
    ) -> WorkerShardInfo:
        """Register a worker for model shard placement."""

        if not worker_id:
            raise ValueError("worker_id cannot be empty")

        if available_memory_mb < 0:
            raise ValueError(
                "available_memory_mb cannot be negative"
            )

        if max_shards < 0:
            raise ValueError("max_shards cannot be negative")

        async with self._lock:
            existing = self._workers.get(worker_id)

            if existing:
                existing.available_memory_mb = available_memory_mb
                existing.max_shards = max_shards
                existing.active = True

                return existing

            worker = WorkerShardInfo(
                worker_id=worker_id,
                available_memory_mb=available_memory_mb,
                max_shards=max_shards,
            )

            self._workers[worker_id] = worker

            logger.info(
                "Registered shard worker %s",
                worker_id,
            )

            return worker

    async def unregister_worker(
        self,
        worker_id: str,
    ) -> list[str]:
        """
        Mark a worker inactive.

        Assigned shards are returned for recovery or reassignment.
        """

        async with self._lock:
            worker = self._workers.get(worker_id)

            if worker is None:
                return []

            worker.active = False

            affected_shards = list(worker.assigned_shards)

            for shard_id in affected_shards:
                shard = self._shards.get(shard_id)

                if shard is not None:
                    shard.status = ShardStatus.FAILED
                    shard.updated_at = datetime.now(timezone.utc)

            worker.assigned_shards.clear()

            logger.warning(
                "Worker %s unregistered; %s shards affected",
                worker_id,
                len(affected_shards),
            )

            return affected_shards

    async def register_shard(
        self,
        shard_id: str,
        model_id: str,
        layer_start: int,
        layer_end: int,
        parameter_count: int = 0,
        memory_required_mb: float = 0.0,
        checkpoint_path: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ModelShard:
        """Register a model shard."""

        if not shard_id or not model_id:
            raise ValueError(
                "shard_id and model_id are required"
            )

        if layer_start < 0 or layer_end < layer_start:
            raise ValueError("Invalid layer range")

        if parameter_count < 0 or memory_required_mb < 0:
            raise ValueError(
                "Parameter count and memory must be non-negative"
            )

        async with self._lock:
            if shard_id in self._shards:
                raise ModelShardError(
                    f"Shard already registered: {shard_id}"
                )

            shard = ModelShard(
                shard_id=shard_id,
                model_id=model_id,
                layer_start=layer_start,
                layer_end=layer_end,
                parameter_count=parameter_count,
                memory_required_mb=memory_required_mb,
                checkpoint_path=checkpoint_path,
                metadata=metadata or {},
            )

            self._shards[shard_id] = shard

            logger.info(
                "Registered shard %s for model %s",
                shard_id,
                model_id,
            )

            return shard

    async def assign_shard(
        self,
        shard_id: str,
        worker_id: str | None = None,
    ) -> ModelShard:
        """Assign a shard to a worker."""

        async with self._lock:
            shard = self._shards.get(shard_id)

            if shard is None:
                raise ModelShardError(
                    f"Unknown shard: {shard_id}"
                )

            if shard.status not in (
                ShardStatus.PENDING,
                ShardStatus.FAILED,
                ShardStatus.UNLOADED,
            ):
                raise ModelShardError(
                    f"Shard cannot be assigned in state {shard.status.value}"
                )

            if worker_id is None:
                worker = self._select_worker(shard)
            else:
                worker = self._workers.get(worker_id)

                if worker is None or not worker.active:
                    raise ModelShardError(
                        f"Worker unavailable: {worker_id}"
                    )

                if not self._worker_has_capacity(worker, shard):
                    raise ModelShardError(
                        f"Worker has insufficient capacity: {worker_id}"
                    )

            if worker is None:
                raise ModelShardError(
                    "No eligible worker available"
                )

            shard.worker_id = worker.worker_id
            shard.status = ShardStatus.ASSIGNED
            shard.updated_at = datetime.now(timezone.utc)

            worker.assigned_shards.add(shard_id)

            logger.info(
                "Assigned shard %s to worker %s",
                shard_id,
                worker.worker_id,
            )

            return shard

    def _select_worker(
        self,
        shard: ModelShard,
    ) -> WorkerShardInfo | None:
        """Select an eligible worker according to strategy."""

        candidates = [
            worker
            for worker in self._workers.values()
            if worker.active
            and self._worker_has_capacity(worker, shard)
        ]

        if not candidates:
            return None

        if self.strategy == ShardStrategy.MANUAL:
            return None

        if self.strategy == ShardStrategy.ROUND_ROBIN:
            candidates.sort(key=lambda item: item.worker_id)

            selected = candidates[
                self._round_robin_index % len(candidates)
            ]

            self._round_robin_index += 1

            return selected

        return min(
            candidates,
            key=lambda item: (
                item.shard_count,
                item.worker_id,
            ),
        )

    @staticmethod
    def _worker_has_capacity(
        worker: WorkerShardInfo,
        shard: ModelShard,
    ) -> bool:
        """Check worker shard and memory capacity."""

        if not worker.active:
            return False

        if (
            worker.max_shards > 0
            and worker.shard_count >= worker.max_shards
        ):
            return False

        if (
            worker.available_memory_mb > 0
            and shard.memory_required_mb > worker.available_memory_mb
        ):
            return False

        return True

    async def load_shard(
        self,
        shard_id: str,
    ) -> ModelShard:
        """Load an assigned shard on its owner worker."""

        async with self._lock:
            shard = self._shards.get(shard_id)

            if shard is None:
                raise ModelShardError(
                    f"Unknown shard: {shard_id}"
                )

            if shard.status != ShardStatus.ASSIGNED:
                raise ModelShardError(
                    "Only assigned shards can be loaded"
                )

            if shard.worker_id is None:
                raise ModelShardError(
                    "Shard has no assigned worker"
                )

            worker = self._workers.get(shard.worker_id)

            if worker is None or not worker.active:
                raise ModelShardError(
                    "Assigned worker is unavailable"
                )

            if self.load_callback is None:
                raise ModelShardError(
                    "Shard load callback is not configured"
                )

            shard.status = ShardStatus.LOADING
            shard.updated_at = datetime.now(timezone.utc)

            owner = shard.worker_id

        try:
            result = self.load_callback(owner, shard)

            if asyncio.iscoroutine(result):
                await result

            async with self._lock:
                shard.status = ShardStatus.READY
                shard.updated_at = datetime.now(timezone.utc)

            logger.info("Loaded shard %s", shard_id)

            return shard

        except Exception as exc:
            async with self._lock:
                shard.status = ShardStatus.FAILED
                shard.updated_at = datetime.now(timezone.utc)

            logger.exception(
                "Failed to load shard %s",
                shard_id,
            )

            raise ModelShardError(
                f"Failed to load shard {shard_id}: {exc}"
            ) from exc

    async def unload_shard(
        self,
        shard_id: str,
    ) -> ModelShard:
        """Unload a shard from its assigned worker."""

        async with self._lock:
            shard = self._shards.get(shard_id)

            if shard is None:
                raise ModelShardError(
                    f"Unknown shard: {shard_id}"
                )

            if shard.status != ShardStatus.READY:
                raise ModelShardError(
                    "Only ready shards can be unloaded"
                )

            if shard.worker_id is None:
                raise ModelShardError(
                    "Shard has no assigned worker"
                )

            if self.unload_callback is None:
                raise ModelShardError(
                    "Shard unload callback is not configured"
                )

            shard.status = ShardStatus.UNLOADING
            shard.updated_at = datetime.now(timezone.utc)

            owner = shard.worker_id

        try:
            result = self.unload_callback(owner, shard)

            if asyncio.iscoroutine(result):
                await result

            async with self._lock:
                worker = self._workers.get(owner)

                if worker:
                    worker.assigned_shards.discard(shard_id)

                shard.worker_id = None
                shard.status = ShardStatus.UNLOADED
                shard.updated_at = datetime.now(timezone.utc)

            return shard

        except Exception as exc:
            async with self._lock:
                shard.status = ShardStatus.READY
                shard.updated_at = datetime.now(timezone.utc)

            logger.exception(
                "Failed to unload shard %s",
                shard_id,
            )

            raise ModelShardError(
                f"Failed to unload shard {shard_id}: {exc}"
            ) from exc

    async def get_shard(
        self,
        shard_id: str,
    ) -> ModelShard | None:
        """Get shard metadata."""

        async with self._lock:
            return self._shards.get(shard_id)

    async def get_model_shards(
        self,
        model_id: str,
    ) -> list[ModelShard]:
        """Get all shards belonging to a model."""

        async with self._lock:
            return sorted(
                [
                    shard
                    for shard in self._shards.values()
                    if shard.model_id == model_id
                ],
                key=lambda item: item.layer_start,
            )

    async def get_worker_shards(
        self,
        worker_id: str,
    ) -> list[ModelShard]:
        """Get shards assigned to a worker."""

        async with self._lock:
            worker = self._workers.get(worker_id)

            if worker is None:
                return []

            return [
                self._shards[shard_id]
                for shard_id in worker.assigned_shards
                if shard_id in self._shards
            ]

    async def get_cluster_shard_status(self) -> dict[str, Any]:
        """Return cluster-wide shard allocation information."""

        async with self._lock:
            status_counts = {
                status.value: 0
                for status in ShardStatus
            }

            for shard in self._shards.values():
                status_counts[shard.status.value] += 1

            return {
                "total_shards": len(self._shards),
                "total_workers": len(self._workers),
                "active_workers": sum(
                    worker.active
                    for worker in self._workers.values()
                ),
                "status_counts": status_counts,
                "workers": {
                    worker_id: {
                        "active": worker.active,
                        "shard_count": worker.shard_count,
                        "assigned_shards": sorted(
                            worker.assigned_shards
                        ),
                    }
                    for worker_id, worker in self._workers.items()
                },
            }

    async def get_model_readiness(
        self,
        model_id: str,
    ) -> dict[str, Any]:
        """Check whether all registered model shards are ready."""

        shards = await self.get_model_shards(model_id)

        ready = bool(shards) and all(
            shard.status == ShardStatus.READY
            for shard in shards
        )

        return {
            "model_id": model_id,
            "total_shards": len(shards),
            "ready_shards": sum(
                shard.status == ShardStatus.READY
                for shard in shards
            ),
            "is_ready": ready,
        }
