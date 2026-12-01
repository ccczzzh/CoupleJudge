from datetime import datetime, date
from uuid import UUID, uuid4

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    CheckConstraint,
    text,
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
        primary_key=True,
        default=uuid4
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

    # G01 lifecycle metadata. Existing legacy 'unlinked' rows may have NULL
    # audit fields; never invent a historical unlink timestamp/method.
    unlinked_at: Mapped[datetime | None] = mapped_column(DateTime())
    unlink_method: Mapped[str | None] = mapped_column(String(16))
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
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
        CheckConstraint("version >= 0", name="ck_couple_version_nonnegative"),
        CheckConstraint(
            "status = 'unlinked' OR (unlinked_at IS NULL AND unlink_method IS NULL)",
            name="ck_couple_unlink_fields_only_terminal",
        ),
        CheckConstraint(
            "(unlinked_at IS NULL AND unlink_method IS NULL) OR "
            "(unlinked_at IS NOT NULL AND unlink_method IS NOT NULL AND unlink_method IN ('mutual','safety'))",
            name="ck_couple_unlink_fields_pair",
        ),
    )

    decisions = relationship(
        "Decision",
        back_populates="couple"
    )
