from sqlalchemy import (
    Boolean,
    Float,
    Integer,
    JSON,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class Worker(TimestampMixin, Base):
    __tablename__ = "workers"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    worker_id: Mapped[str] = mapped_column(
        String(150),
        unique=True,
        index=True,
        nullable=False,
    )

    hostname: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    ip_address: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    grpc_port: Mapped[int] = mapped_column(
        Integer,
        default=50051,
        nullable=False,
    )

    device: Mapped[str] = mapped_column(
        String(100),
        default="cpu",
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="REGISTERED",
        index=True,
        nullable=False,
    )

    cpu_usage_percent: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    memory_usage_percent: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    available_memory_mb: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    active_tasks: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    supported_models: Mapped[list] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    last_heartbeat: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    def __repr__(self):
        return f"<Worker(worker_id={self.worker_id}, status={self.status})>"