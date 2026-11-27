"""Mark future support entries as mutually confirmed; legacy rows stay unverified.

Revision ID: 0005_love_bank
Revises: 0004_outcome_revisions
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_love_bank"
down_revision = "0004_outcome_revisions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # A unique index is necessary for exactly-once posting. Refuse ambiguous
    # historic duplicate case IDs instead of silently deleting old records.
    connection = op.get_bind()
    dup = connection.execute(sa.text(
        "SELECT case_id FROM compromise_records GROUP BY case_id HAVING COUNT(*) > 1 LIMIT 1"
    )).first()
    if dup:
        raise RuntimeError("旧让步记录存在重复 case_id；请人工核查后再升级，禁止自动覆盖")
    with op.batch_alter_table("compromise_records") as batch:
        batch.add_column(sa.Column("confirmed_revision", sa.Integer(), nullable=True))
        batch.create_unique_constraint("uq_compromise_records_case_id", ["case_id"])


def downgrade() -> None:
    raise RuntimeError("禁止自动移除爱情银行验证字段与唯一约束，避免丢失验证信息")
