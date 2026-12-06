"""G01: minimal, append-only-by-service lifecycle audit record.

Database-level append-only protections are separately reviewed with the G01
SQLite migration; importing this model alone does NOT enforce immutability.
Never persist token bodies, WeChat codes, private feedback or exit reasons.
"""
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class CoupleLifecycleEvent(Base):
    __tablename__ = "couple_lifecycle_events"

    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    couple_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("couples.couple_id"), nullable=False,
        index=True,
    )
    actor_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    request_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("couple_unlink_requests.request_id")
    )
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "event_type IN ('unlink_requested','unlink_accepted','unlink_rejected',"
            "'unlink_cancelled','unlink_expired','unlink_superseded','safety_exit')",
            name="ck_couple_lifecycle_event_type",
        ),
    )
