"""Each partner's explicit agreement and private feedback about a reported outcome.

One row per (decision, partner). This table does NOT change the reporter's
shared result and does NOT automatically create compromise/love-bank records.
"""
from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class OutcomeReview(Base):
    __tablename__ = "outcome_reviews"

    case_id: Mapped[UUID] = mapped_column(ForeignKey("decisions.case_id"), primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.user_id"), primary_key=True)

    # Explicit confirmation is different from simply reporting a result.
    confirmation: Mapped[str | None] = mapped_column(String(20), nullable=True)
    confirmation_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Only the user who owns the row can submit/read this raw personal feedback.
    satisfaction_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    would_repeat: Mapped[str | None] = mapped_column(String(20), nullable=True)
    resolved: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    feedback_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    __table_args__ = (
        CheckConstraint("confirmation IN ('confirmed','disputed')", name="ck_confirmation"),
        CheckConstraint("satisfaction_score BETWEEN 1 AND 5", name="ck_score"),
        CheckConstraint("would_repeat IN ('yes','no','maybe')", name="ck_repeat"),
    )
