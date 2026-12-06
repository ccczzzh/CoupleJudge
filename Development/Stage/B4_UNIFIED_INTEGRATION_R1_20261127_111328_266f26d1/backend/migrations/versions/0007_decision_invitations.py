"""Invitation response state for newly created decisions.

Revision ID: 0007_decision_invitations
Revises: 0006_decision_constraints

Historical rows remain NULL. NULL means legacy/unmigrated invitation flow,
NEVER that a partner accepted an invitation.
"""
from alembic import op
import sqlalchemy as sa

revision = "0007_decision_invitations"
down_revision = "0006_decision_constraints"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("decisions") as batch:
        batch.add_column(sa.Column("invitation_status", sa.String(length=20), nullable=True))
        batch.add_column(sa.Column("invitation_responded_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    raise RuntimeError("禁止自动丢弃邀请回应记录；如需回退，请使用升级前备份")
