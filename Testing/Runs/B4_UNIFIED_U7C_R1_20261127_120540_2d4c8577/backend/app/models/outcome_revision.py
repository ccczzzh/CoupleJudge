"""Append-only audit event for a disputed outcome being corrected by its reporter.

The public API exposes only the current outcome; this table retains previous
versions for traceability. Never use it to decide who compromised.
"""
from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base


class OutcomeRevision(Base):
    __tablename__ = "outcome_revisions"

    case_id: Mapped[UUID] = mapped_column(ForeignKey("decisions.case_id"), primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, primary_key=True)  # new version: 2, 3, ...
    old_choice: Mapped[str] = mapped_column(String(20), nullable=False)
    old_decision: Mapped[str | None] = mapped_column(Text)
    old_reported_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.user_id"))
    old_completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    old_reporter_score: Mapped[int | None] = mapped_column(Integer)
    old_reporter_repeat: Mapped[str | None] = mapped_column(String(20))
    old_reporter_resolved: Mapped[bool | None]
    new_choice: Mapped[str] = mapped_column(String(20), nullable=False)
    new_decision: Mapped[str | None] = mapped_column(Text)
    revised_by: Mapped[UUID] = mapped_column(ForeignKey("users.user_id"), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    revised_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
