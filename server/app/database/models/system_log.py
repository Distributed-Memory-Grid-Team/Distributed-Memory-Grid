from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class SystemLog(TimestampMixin, Base):
    __tablename__ = "system_logs"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    level: Mapped[str] = mapped_column(
        String(20),
        default="INFO",
        index=True,
        nullable=False,
    )

    component: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    request_id: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
        index=True,
    )

    details: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    def __repr__(self):
        return (
            f"<SystemLog(level={self.level}, "
            f"component={self.component})>"
        )