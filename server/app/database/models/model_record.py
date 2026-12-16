from sqlalchemy import (
    Boolean,
    Float,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class ModelRecord(TimestampMixin, Base):
    __tablename__ = "model_records"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    model_id: Mapped[str] = mapped_column(
        String(150),
        unique=True,
        index=True,
        nullable=False,
    )

    model_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    model_path: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )

    framework: Mapped[str] = mapped_column(
        String(50),
        default="pytorch",
        nullable=False,
    )

    model_type: Mapped[str] = mapped_column(
        String(100),
        default="causal_lm",
        nullable=False,
    )

    device: Mapped[str] = mapped_column(
        String(100),
        default="cpu",
        nullable=False,
    )

    parameter_count: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    size_mb: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="REGISTERED",
        nullable=False,
    )

    is_loaded: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    config: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    def __repr__(self):
        return f"<ModelRecord(model_id={self.model_id})>"