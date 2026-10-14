from datetime import datetime, date
from uuid import UUID

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    CheckConstraint
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from .base import Base


class Couple(Base):
    __tablename__ = "couples"

    couple_id: Mapped[UUID] = mapped_column(
        primary_key=True
    )

    partner_a_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.user_id"),
        nullable=False
    )

    partner_b_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.user_id"),
        nullable=False
    )

    linked_date: Mapped[datetime | None] = mapped_column(
        DateTime
    )

    anniversary_date: Mapped[date | None] = mapped_column(
        Date
    )

    relationship_health_score: Mapped[int | None] = mapped_column(
        Integer
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="active"
    )

    __table_args__ = (
        CheckConstraint(
            "relationship_health_score BETWEEN 0 AND 100",
            name="ck_relationship_health_score"
        ),
        CheckConstraint(
            "status IN ('active','paused','unlinked')",
            name="ck_couple_status"
        ),
    )

    decisions = relationship(
        "Decision",
        back_populates="couple"
    )