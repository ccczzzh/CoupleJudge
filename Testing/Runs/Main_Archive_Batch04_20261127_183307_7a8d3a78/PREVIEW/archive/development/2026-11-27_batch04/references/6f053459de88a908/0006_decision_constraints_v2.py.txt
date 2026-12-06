"""Step18: per-partner structured option facts and saved recommendation metadata.

Revision ID: 0006_decision_constraints
Revises: 0005_love_bank
"""
from alembic import op
import sqlalchemy as sa

revision = "0006_decision_constraints"
down_revision = "0005_love_bank"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "decision_constraints",
        sa.Column("constraint_id", sa.Uuid(), primary_key=True),
        sa.Column("case_id", sa.Uuid(), sa.ForeignKey("decisions.case_id"), nullable=False),
        sa.Column("submitted_by", sa.Uuid(), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("side", sa.String(length=1), nullable=False),
        sa.Column("budget_max_minor", sa.Integer(), nullable=True),
        sa.Column("available_minutes", sa.Integer(), nullable=True),
        sa.Column("required_features", sa.JSON(), nullable=False),
        sa.Column("option_cost_minor", sa.Integer(), nullable=True),
        sa.Column("option_minutes", sa.Integer(), nullable=True),
        sa.Column("offered_features", sa.JSON(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=True),
        sa.UniqueConstraint("case_id", "side", name="uq_decision_constraints_case_side"),
        sa.CheckConstraint("side IN ('A','B')", name="ck_decision_constraint_side"),
        sa.CheckConstraint("budget_max_minor IS NULL OR budget_max_minor >= 0", name="ck_dc_budget_positive"),
        sa.CheckConstraint("option_cost_minor IS NULL OR option_cost_minor >= 0", name="ck_dc_cost_positive"),
        sa.CheckConstraint("available_minutes IS NULL OR available_minutes >= 1", name="ck_dc_availability_positive"),
        sa.CheckConstraint("option_minutes IS NULL OR option_minutes >= 1", name="ck_dc_duration_positive"),
    )
    with op.batch_alter_table("decisions") as batch:
        batch.add_column(sa.Column("recommendation_rule_version", sa.String(20), nullable=True))
        batch.add_column(sa.Column("recommendation_strategy", sa.String(40), nullable=True))
        batch.add_column(sa.Column("recommendation_category", sa.String(40), nullable=True))


def downgrade() -> None:
    raise RuntimeError("禁止自动移除结构化条件与推荐版本数据；如需回退，请使用升级前的数据库备份")
