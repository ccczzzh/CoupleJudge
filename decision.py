from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from .base import Base


class Decision(Base):
    __tablename__ = "decisions"

    case_id: Mapped[UUID] = mapped_column(
        primary_key=True
    )

    decision_type: Mapped[str | None] = mapped_column(
        String(50)
    )

    created_by: Mapped[UUID] = mapped_column(
        ForeignKey("users.user_id"),
        nullable=False
    )

    couple_id: Mapped[UUID] = mapped_column(
        ForeignKey("couples.couple_id"),
        nullable=False
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text
    )

    option_a: Mapped[str | None] = mapped_column(
        Text
    )

    reason_a: Mapped[str | None] = mapped_column(
        Text
    )

    option_b: Mapped[str | None] = mapped_column(
        Text
    )

    reason_b: Mapped[str | None] = mapped_column(
        Text
    )

    recommendation: Mapped[str | None] = mapped_column(
        Text
    )

    recommendation_reason: Mapped[str | None] = mapped_column(
        Text
    )

    final_decision: Mapped[str | None] = mapped_column(
        Text
    )

    outcome_submitted: Mapped[bool] = mapped_column(
        Boolean,
        default=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="created"
    )

    satisfaction_score: Mapped[int | None] = mapped_column(
        Integer
    )

    would_repeat: Mapped[str | None] = mapped_column(
        String(20)
    )

    resolved: Mapped[bool | None] = mapped_column(
        Boolean
    )

    created_at: Mapped[datetime | None] = mapped_column(
        DateTime
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('created','recommended','awaiting_outcome','completed')",
            name="ck_decision_status"
        ),
        CheckConstraint(
            "satisfaction_score BETWEEN 1 AND 5",
            name="ck_satisfaction_score"
        ),
        CheckConstraint(
            "would_repeat IN ('yes','no','maybe')",
            name="ck_would_repeat"
        ),
    )

    couple = relationship(
        "Couple",
        back_populates="decisions"
    )

    compromise_records = relationship(
        "CompromiseRecord",
        back_populates="decision"
    )
``