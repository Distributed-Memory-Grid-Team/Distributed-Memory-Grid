
"""
Cluster scheduling schemas.

Defines the data structures used by the distributed scheduler
to represent worker resources, inference tasks and scheduling decisions.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class NodeStatus(str, Enum):
    INITIALIZING = "initializing"
    AVAILABLE = "available"
    BUSY = "busy"
    DRAINING = "draining"
    UNHEALTHY = "unhealthy"
    FAILED = "failed"
    OFFLINE = "offline"


class TaskPriority(int, Enum):
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4


class SchedulingStrategy(str, Enum):
    ROUND_ROBIN = "round_robin"
    LEAST_LOADED = "least_loaded"
    RESOURCE_AWARE = "resource_aware"
    RANDOM = "random"


@dataclass
class WorkerResources:
    """Represents worker hardware and runtime resources."""

    cpu_cores: int = 0
    cpu_percent: float = 0.0

    memory_total_mb: float = 0.0
    memory_used_mb: float = 0.0

    gpu_count: int = 0
    gpu_memory_total_mb: float = 0.0
    gpu_memory_used_mb: float = 0.0
    gpu_utilization_percent: float = 0.0

    active_tasks: int = 0
    max_concurrent_tasks: int = 1

    network_bandwidth_mbps: float = 0.0

    def __post_init__(self):
        if self.cpu_cores < 0:
            raise ValueError("cpu_cores cannot be negative")

        if self.gpu_count < 0:
            raise ValueError("gpu_count cannot be negative")

        if self.active_tasks < 0:
            raise ValueError("active_tasks cannot be negative")

        if self.max_concurrent_tasks < 1:
            raise ValueError(
                "max_concurrent_tasks must be at least 1"
            )

        percentages = [
            self.cpu_percent,
            self.gpu_utilization_percent,
        ]

        if any(value < 0 or value > 100 for value in percentages):
            raise ValueError(
                "Utilization percentages must be between 0 and 100"
            )

        if self.memory_total_mb < 0 or self.memory_used_mb < 0:
            raise ValueError("Memory values cannot be negative")

        if self.gpu_memory_total_mb < 0:
            raise ValueError("GPU memory cannot be negative")

        if self.gpu_memory_used_mb < 0:
            raise ValueError("GPU memory cannot be negative")

    @property
    def memory_available_mb(self) -> float:
        return max(
            0.0,
            self.memory_total_mb - self.memory_used_mb,
        )

    @property
    def gpu_memory_available_mb(self) -> float:
        return max(
            0.0,
            self.gpu_memory_total_mb - self.gpu_memory_used_mb,
        )

    @property
    def memory_utilization_percent(self) -> float:
        if self.memory_total_mb <= 0:
            return 0.0

        return min(
            100.0,
            (self.memory_used_mb / self.memory_total_mb) * 100,
        )

    @property
    def gpu_memory_utilization_percent(self) -> float:
        if self.gpu_memory_total_mb <= 0:
            return 0.0

        return min(
            100.0,
            (
                self.gpu_memory_used_mb
                / self.gpu_memory_total_mb
            ) * 100,
        )

    @property
    def available_task_slots(self) -> int:
        return max(
            0,
            self.max_concurrent_tasks - self.active_tasks,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "cpu_cores": self.cpu_cores,
            "cpu_percent": self.cpu_percent,
            "memory_total_mb": self.memory_total_mb,
            "memory_used_mb": self.memory_used_mb,
            "memory_available_mb": self.memory_available_mb,
            "memory_utilization_percent": (
                self.memory_utilization_percent
            ),
            "gpu_count": self.gpu_count,
            "gpu_memory_total_mb": self.gpu_memory_total_mb,
            "gpu_memory_used_mb": self.gpu_memory_used_mb,
            "gpu_memory_available_mb": (
                self.gpu_memory_available_mb
            ),
            "gpu_utilization_percent": (
                self.gpu_utilization_percent
            ),
            "active_tasks": self.active_tasks,
            "max_concurrent_tasks": self.max_concurrent_tasks,
            "available_task_slots": self.available_task_slots,
            "network_bandwidth_mbps": (
                self.network_bandwidth_mbps
            ),
        }


@dataclass
class WorkerNodeInfo:
    """Scheduling representation of a worker node."""

    worker_id: str
    host: str
    port: int

    status: NodeStatus = NodeStatus.INITIALIZING

    resources: WorkerResources = field(
        default_factory=WorkerResources
    )

    capabilities: list[str] = field(default_factory=list)
    supported_models: list[str] = field(default_factory=list)

    region: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    registered_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    last_heartbeat: datetime | None = None

    def __post_init__(self):
        if not self.worker_id:
            raise ValueError("worker_id cannot be empty")

        if not self.host:
            raise ValueError("host cannot be empty")

        if not 1 <= self.port <= 65535:
            raise ValueError("port must be between 1 and 65535")

        if not isinstance(self.resources, WorkerResources):
            raise TypeError(
                "resources must be a WorkerResources instance"
            )

        if not isinstance(self.status, NodeStatus):
            self.status = NodeStatus(self.status)

    @property
    def is_available(self) -> bool:
        return (
            self.status == NodeStatus.AVAILABLE
            and self.resources.available_task_slots > 0
        )

    def supports_model(self, model_name: str) -> bool:
        if not self.supported_models:
            return True

        return model_name in self.supported_models

    def has_capability(self, capability: str) -> bool:
        return capability in self.capabilities

    def to_dict(self) -> dict[str, Any]:
        return {
            "worker_id": self.worker_id,
            "host": self.host,
            "port": self.port,
            "status": self.status.value,
            "resources": self.resources.to_dict(),
            "capabilities": list(self.capabilities),
            "supported_models": list(self.supported_models),
            "region": self.region,
            "metadata": dict(self.metadata),
            "registered_at": self.registered_at.isoformat(),
            "last_heartbeat": (
                self.last_heartbeat.isoformat()
                if self.last_heartbeat
                else None
            ),
            "is_available": self.is_available,
        }


@dataclass
class TaskRequirements:
    """Hardware and capability requirements for an inference task."""

    required_cpu_cores: int = 0
    required_memory_mb: float = 0.0
    required_gpu_count: int = 0
    required_gpu_memory_mb: float = 0.0

    required_capabilities: list[str] = field(
        default_factory=list
    )

    model_name: str | None = None
    preferred_region: str | None = None

    priority: TaskPriority = TaskPriority.NORMAL

    def __post_init__(self):
        if not isinstance(self.priority, TaskPriority):
            self.priority = TaskPriority(self.priority)

        numeric_values = [
            self.required_cpu_cores,
            self.required_memory_mb,
            self.required_gpu_count,
            self.required_gpu_memory_mb,
        ]

        if any(value < 0 for value in numeric_values):
            raise ValueError("Task requirements cannot be negative")


@dataclass
class SchedulingDecision:
    """Result of a scheduling operation."""

    task_id: str
    worker_id: str | None

    strategy: SchedulingStrategy

    selected_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    score: float | None = None
    reason: str | None = None

    alternatives: list[str] = field(default_factory=list)

    success: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "worker_id": self.worker_id,
            "strategy": self.strategy.value,
            "selected_at": self.selected_at.isoformat(),
            "score": self.score,
            "reason": self.reason,
            "alternatives": list(self.alternatives),
            "success": self.success,
        }


@dataclass
class ClusterSnapshot:
    """Snapshot of the worker nodes available to the scheduler."""

    workers: list[WorkerNodeInfo] = field(default_factory=list)

    updated_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    @property
    def total_workers(self) -> int:
        return len(self.workers)

    @property
    def available_workers(self) -> list[WorkerNodeInfo]:
        return [
            worker
            for worker in self.workers
            if worker.is_available
        ]

    @property
    def healthy_workers(self) -> list[WorkerNodeInfo]:
        return [
            worker
            for worker in self.workers
            if worker.status in {
                NodeStatus.AVAILABLE,
                NodeStatus.BUSY,
            }
        ]

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_workers": self.total_workers,
            "available_workers": len(self.available_workers),
            "healthy_workers": len(self.healthy_workers),
            "updated_at": self.updated_at.isoformat(),
            "workers": [
                worker.to_dict()
                for worker in self.workers
            ],
        }
