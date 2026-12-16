from sqlalchemy import Float, ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class Metric(TimestampMixin, Base):
    __tablename__ = "metrics"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    metric_name: Mapped[str] = mapped_column(
        String(150),
        index=True,
        nullable=False,
    )

    metric_value: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    metric_unit: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    worker_id: Mapped[str | None] = mapped_column(
        ForeignKey("workers.worker_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    model_id: Mapped[str | None] = mapped_column(
        ForeignKey("model_records.model_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    metric_metadata: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    def __repr__(self):
        return (
            f"<Metric(name={self.metric_name}, "
            f"value={self.metric_value})>"
        )