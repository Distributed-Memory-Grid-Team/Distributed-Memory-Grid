from sqlalchemy import (
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class InferenceRequest(TimestampMixin, Base):
    __tablename__ = "inference_requests"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    request_id: Mapped[str] = mapped_column(
        String(150),
        unique=True,
        index=True,
        nullable=False,
    )

    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    model_id: Mapped[str] = mapped_column(
        String(150),
        index=True,
        nullable=False,
    )

    worker_id: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    prompt: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    generated_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="PENDING",
        index=True,
        nullable=False,
    )

    prompt_tokens: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    generated_tokens: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    max_tokens: Mapped[int] = mapped_column(
        Integer,
        default=100,
        nullable=False,
    )

    temperature: Mapped[float] = mapped_column(
        Float,
        default=0.7,
        nullable=False,
    )

    latency_ms: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    request_metadata: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    def __repr__(self):
        return f"<InferenceRequest(request_id={self.request_id})>"