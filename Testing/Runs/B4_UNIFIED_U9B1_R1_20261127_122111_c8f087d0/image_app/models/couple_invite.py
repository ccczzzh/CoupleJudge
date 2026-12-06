"""One-time, expiring invite for creating a Couple.

Plain invitation codes are never persisted: only a SHA-256 digest is stored.
Time columns use naive UTC at this stage to work consistently in SQLite tests.
"""
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class CoupleInvite(Base):
    __tablename__ = "couple_invites"

    invite_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    inviter_user_id: Mapped[UUID] = mapped_column(ForeignKey("users.user_id"), nullable=False)
    code_hash: Mapped[str] = mapped_column(String(64).with_variant(String(64, collation="utf8mb4_bin"), "mysql"), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    accepted_by_user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.user_id"))
    used_at: Mapped[datetime | None] = mapped_column(DateTime)

    __table_args__ = (
        CheckConstraint("status IN ('pending','accepted','revoked')", name="ck_invite_status"),
        Index("ix_couple_invites_inviter_user_id", "inviter_user_id"),
    )
