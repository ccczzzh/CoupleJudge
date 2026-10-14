"""Version disputed outcomes with private review archives.

Revision ID: 0004_outcome_revisions
Revises: 0003_outcome_reviews
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0004_outcome_revisions"
down_revision: Union[str, Sequence[str], None] = "0003_outcome_reviews"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("decisions") as batch:
        batch.add_column(sa.Column("outcome_revision", sa.Integer(), nullable=False, server_default="1"))

    op.create_table(
        "outcome_revisions",
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("old_choice", sa.String(20), nullable=False),
        sa.Column("old_decision", sa.Text()),
        sa.Column("old_reported_by", sa.Uuid()),
        sa.Column("old_completed_at", sa.DateTime()),
        sa.Column("old_reporter_score", sa.Integer()),
        sa.Column("old_reporter_repeat", sa.String(20)),
        sa.Column("old_reporter_resolved", sa.Boolean()),
        sa.Column("new_choice", sa.String(20), nullable=False),
        sa.Column("new_decision", sa.Text()),
        sa.Column("revised_by", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("revised_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["case_id"], ["decisions.case_id"], name="fk_outcome_revisions_case_id_decisions"),
        sa.ForeignKeyConstraint(["old_reported_by"], ["users.user_id"], name="fk_outcome_revisions_old_reported_by_users"),
        sa.ForeignKeyConstraint(["revised_by"], ["users.user_id"], name="fk_outcome_revisions_revised_by_users"),
        sa.PrimaryKeyConstraint("case_id", "revision", name="pk_outcome_revisions"),
    )
    op.create_table(
        "outcome_review_archives",
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("confirmation", sa.String(20)),
        sa.Column("confirmation_at", sa.DateTime()),
        sa.Column("satisfaction_score", sa.Integer()),
        sa.Column("would_repeat", sa.String(20)),
        sa.Column("resolved", sa.Boolean()),
        sa.Column("feedback_at", sa.DateTime()),
        sa.ForeignKeyConstraint(["case_id"], ["decisions.case_id"], name="fk_outcome_review_archives_case_id_decisions"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], name="fk_outcome_review_archives_user_id_users"),
        sa.PrimaryKeyConstraint("case_id", "revision", "user_id", name="pk_outcome_review_archives"),
    )


def downgrade() -> None:
    raise RuntimeError("不自动清除结果修订与私密反馈历史；需要先人工制定恢复方案")
