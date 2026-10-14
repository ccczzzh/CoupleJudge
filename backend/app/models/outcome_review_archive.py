"""Private archive of stale partner confirmations and feedback for prior revisions.

Archive is server-only; do not expose another partner's individual feedback.
"""
from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base


class OutcomeReviewArchive(Base):
    __tablename__ = "outcome_review_archives"

    case_id: Mapped[UUID] = mapped_column(ForeignKey("decisions.case_id"), primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, primary_key=True)  # prior version
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.user_id"), primary_key=True)
    confirmation: Mapped[str | None] = mapped_column(String(20))
    confirmation_at: Mapped[datetime | None] = mapped_column(DateTime)
    satisfaction_score: Mapped[int | None] = mapped_column(Integer)
    would_repeat: Mapped[str | None] = mapped_column(String(20))
    resolved: Mapped[bool | None] = mapped_column(Boolean)
    feedback_at: Mapped[datetime | None] = mapped_column(DateTime)
