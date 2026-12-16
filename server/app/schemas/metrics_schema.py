from datetime import datetime, timezone

from pydantic import BaseModel, Field


class SystemMetrics(BaseModel):
    cpu_usage_percent: float = 0.0
    memory_usage_percent: float = 0.0

    total_memory_mb: float = 0.0
    available_memory_mb: float = 0.0

    disk_usage_percent: float = 0.0

    active_requests: int = 0
    completed_requests: int = 0
    failed_requests: int = 0

    uptime_seconds: float = 0.0

    collected_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class WorkerMetrics(BaseModel):
    worker_id: str

    cpu_usage_percent: float = 0.0
    memory_usage_percent: float = 0.0

    total_memory_mb: float = 0.0
    available_memory_mb: float = 0.0

    active_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0

    inference_latency_ms: float = 0.0
    tokens_per_second: float = 0.0

    collected_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class ClusterMetrics(BaseModel):
    total_workers: int = 0
    active_workers: int = 0
    busy_workers: int = 0
    failed_workers: int = 0

    total_cpu_usage_percent: float = 0.0
    total_memory_mb: float = 0.0
    available_memory_mb: float = 0.0

    total_requests: int = 0
    average_latency_ms: float = 0.0
    average_tokens_per_second: float = 0.0

    workers: list[WorkerMetrics] = Field(
        default_factory=list
    )

    collected_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )