"""One structured constraint + option fact sheet per partner (Step 18)."""
from uuid import UUID, uuid4
from sqlalchemy import CheckConstraint, ForeignKey, Integer, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base


class DecisionConstraint(Base):
    __tablename__ = "decision_constraints"

    constraint_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    case_id: Mapped[UUID] = mapped_column(ForeignKey("decisions.case_id"), nullable=False)
    submitted_by: Mapped[UUID] = mapped_column(ForeignKey("users.user_id"), nullable=False)
    side: Mapped[str] = mapped_column(String(1), nullable=False)
    budget_max_minor: Mapped[int | None] = mapped_column(Integer)
    available_minutes: Mapped[int | None] = mapped_column(Integer)
    required_features: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    option_cost_minor: Mapped[int | None] = mapped_column(Integer)
    option_minutes: Mapped[int | None] = mapped_column(Integer)
    offered_features: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    currency: Mapped[str | None] = mapped_column(String(3))

    __table_args__ = (
        UniqueConstraint("case_id", "side", name="uq_decision_constraints_case_side"),
        CheckConstraint("side IN ('A','B')", name="ck_decision_constraint_side"),
        CheckConstraint("budget_max_minor IS NULL OR budget_max_minor >= 0", name="ck_dc_budget_positive"),
        CheckConstraint("option_cost_minor IS NULL OR option_cost_minor >= 0", name="ck_dc_cost_positive"),
        CheckConstraint("available_minutes IS NULL OR available_minutes >= 1", name="ck_dc_availability_positive"),
        CheckConstraint("option_minutes IS NULL OR option_minutes >= 1", name="ck_dc_duration_positive"),
    )
