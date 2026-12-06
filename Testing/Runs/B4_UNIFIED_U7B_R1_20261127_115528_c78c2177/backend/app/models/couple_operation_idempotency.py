"""G01: authenticated, scoped idempotency ledger (digests only).

The service must compare payload_digest on a replay and must not return a
stored result to an unauthorised actor. Do not store raw keys or Bearer tokens.
Retention policy is separately governed by G05.
"""
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint, Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class CoupleOperationIdempotency(Base):
    __tablename__ = "couple_operation_idempotency"

    record_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    couple_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("couples.couple_id"), nullable=False
    )
    actor_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    operation: Mapped[str] = mapped_column(String(40), nullable=False)
    key_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    result_status: Mapped[str] = mapped_column(String(30), nullable=False)
    result_request_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("couple_unlink_requests.request_id")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(), nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "couple_id", "actor_user_id", "operation", "key_digest",
            name="uq_couple_operation_idempotency_scope",
        ),
        CheckConstraint(
            "operation IN ('create_request','respond','cancel','safety_exit')",
            name="ck_couple_operation_idempotency_operation",
        ),
    )
