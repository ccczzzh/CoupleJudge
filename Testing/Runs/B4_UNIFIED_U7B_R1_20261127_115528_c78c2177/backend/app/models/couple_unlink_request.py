"""G01: two-person unlink request; unrelated to relationship status.

A nullable pending_slot with a unique (couple_id, pending_slot) constraint
allows multiple completed requests, but only one pending request per couple.
SQLite and MySQL both permit multiple NULLs in a UNIQUE constraint. The
status/slot CHECK makes pending_slot=1 mandatory exactly while pending.
"""
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint, DateTime, ForeignKey, Integer, String,
    UniqueConstraint, Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class CoupleUnlinkRequest(Base):
    __tablename__ = "couple_unlink_requests"

    request_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    couple_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("couples.couple_id"), nullable=False,
        index=True,
    )
    requester_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    responder_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    # 1 for pending; NULL for every terminal status. Never put 0 here.
    pending_slot: Mapped[int | None] = mapped_column(Integer(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(), nullable=False)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime())
    version: Mapped[int] = mapped_column(Integer(), nullable=False, default=0)

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending','accepted','rejected','cancelled','expired','superseded')",
            name="ck_unlink_request_status",
        ),
        CheckConstraint(
            "(status = 'pending' AND pending_slot IS NOT NULL AND pending_slot = 1) OR "
            "(status <> 'pending' AND pending_slot IS NULL)",
            name="ck_unlink_request_pending_slot",
        ),
        CheckConstraint(
            "requester_user_id <> responder_user_id",
            name="ck_unlink_request_distinct_users",
        ),
        CheckConstraint("expires_at > created_at", name="ck_unlink_request_expiry"),
        CheckConstraint("version >= 0", name="ck_unlink_request_version"),
        UniqueConstraint(
            "couple_id", "pending_slot", name="uq_unlink_request_one_pending"
        ),
    )
