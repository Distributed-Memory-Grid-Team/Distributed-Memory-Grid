from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


WorkerStatus = Literal[
    "initializing",
    "active",
    "busy",
    "unavailable",
    "failed",
    "disconnected"
]


class WorkerRegisterRequest(BaseModel):
    worker_id: str = Field(..., min_length=1)
    hostname: str = "localhost"
    ip_address: str = "127.0.0.1"

    grpc_port: int = Field(default=50052, ge=1, le=65535)
    device: str = "cpu"

    total_memory_mb: float = Field(default=0.0, ge=0)
    available_memory_mb: float = Field(default=0.0, ge=0)

    supported_models: list[str] = Field(default_factory=list)


class WorkerStatusUpdate(BaseModel):
    status: WorkerStatus = "active"

    cpu_usage_percent: float = Field(default=0.0, ge=0, le=100)
    memory_usage_percent: float = Field(default=0.0, ge=0, le=100)

    available_memory_mb: float = Field(default=0.0, ge=0)


class WorkerInfo(BaseModel):
    worker_id: str
    hostname: str
    ip_address: str

    grpc_port: int = 50052
    device: str = "cpu"

    status: WorkerStatus = "initializing"

    total_memory_mb: float = 0.0
    available_memory_mb: float = 0.0

    cpu_usage_percent: float = 0.0
    memory_usage_percent: float = 0.0

    supported_models: list[str] = Field(default_factory=list)

    registered_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    last_heartbeat: datetime | None = None