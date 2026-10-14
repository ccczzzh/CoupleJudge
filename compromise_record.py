from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    DateTime,
    ForeignKey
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
        primary_key=True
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

    created_at: Mapped[datetime | None] = mapped_column(
        DateTime
    )

    decision = relationship(
        "Decision",
        back_populates="compromise_records"
    )