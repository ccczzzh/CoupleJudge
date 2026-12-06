"""Add opt-in confirmations and independent per-person feedback.

Revision ID: 0003_outcome_reviews
Revises: 0002_outcomes
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0003_outcome_reviews"
down_revision: Union[str, Sequence[str], None] = "0002_outcomes"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "outcome_reviews",
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("confirmation", sa.String(length=20), nullable=True),
        sa.Column("confirmation_at", sa.DateTime(), nullable=True),
        sa.Column("satisfaction_score", sa.Integer(), nullable=True),
        sa.Column("would_repeat", sa.String(length=20), nullable=True),
        sa.Column("resolved", sa.Boolean(), nullable=True),
        sa.Column("feedback_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["case_id"], ["decisions.case_id"], name="fk_outcome_reviews_case_id_decisions"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], name="fk_outcome_reviews_user_id_users"),
        sa.PrimaryKeyConstraint("case_id", "user_id", name="pk_outcome_reviews"),
        sa.CheckConstraint("confirmation IN ('confirmed','disputed')", name="ck_outcome_reviews_ck_confirmation"),
        sa.CheckConstraint("satisfaction_score BETWEEN 1 AND 5", name="ck_outcome_reviews_ck_score"),
        sa.CheckConstraint("would_repeat IN ('yes','no','maybe')", name="ck_outcome_reviews_ck_repeat"),
    )


def downgrade() -> None:
    raise RuntimeError("不自动删除情侣双方的确认与反馈数据；请先单独制定恢复方案")
