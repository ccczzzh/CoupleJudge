from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    UniqueConstraint
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from .base import Base


class CompromiseRecord(Base):
    __tablename__ = "compromise_records"

    compromise_id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4
    )

    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("decisions.case_id"),
        nullable=False
    )

    compromising_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.user_id")
    )

    supported_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.user_id")
    )

    # NULL for records created before Step 15: legacy rows are never used in Love Bank.
    confirmed_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)

    __table_args__ = (UniqueConstraint("case_id", name="uq_compromise_records_case_id"),)

    created_at: Mapped[datetime | None] = mapped_column(
        DateTime
    )

    decision = relationship(
        "Decision",
        back_populates="compromise_records"
    )
