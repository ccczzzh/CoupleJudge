"""Add explicit final-choice classification and reporter, preserving old records.

Revision ID: 0002_outcomes
Revises: 0001_initial
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0002_outcomes"
down_revision: Union[str, Sequence[str], None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Alembic batch mode accommodates SQLite check/FK constraints safely.
    with op.batch_alter_table("decisions", recreate="never" if op.get_context().dialect.name == "mysql" else "always") as batch:
        batch.add_column(sa.Column("final_choice", sa.String(20), nullable=True))
        batch.add_column(sa.Column("outcome_reported_by", sa.Uuid(), nullable=True))
        batch.create_check_constraint(
            "ck_decisions_ck_final_choice",
            "final_choice IN ('option_a','option_b','other','undecided')",
        )
        batch.create_foreign_key(
            "fk_decisions_outcome_reported_by_users",
            "users", ["outcome_reported_by"], ["user_id"],
        )


def downgrade() -> None:
    raise RuntimeError("不自动删除第 12 步结果字段；请先备份并制定数据迁移方案。")
