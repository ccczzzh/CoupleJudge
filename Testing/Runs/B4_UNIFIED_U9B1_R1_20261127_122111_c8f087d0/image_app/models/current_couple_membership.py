"""G01: authoritative *current* couple membership, not historical ownership.

Membership rows only exist for active/paused relationships. Historical Couple,
Decision and feedback rows remain in their original tables after unlinking.
The service must lock/check both members before changing these rows.
"""
from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class CurrentCoupleMembership(Base):
    __tablename__ = "current_couple_memberships"

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.user_id"), primary_key=True
    )
    couple_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("couples.couple_id"), nullable=False,
        index=True,
    )
    side: Mapped[str] = mapped_column(String(1), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(), nullable=False)

    __table_args__ = (
        CheckConstraint("side IN ('A','B')", name="ck_current_membership_side"),
        UniqueConstraint("couple_id", "side", name="uq_current_membership_couple_side"),
    )
