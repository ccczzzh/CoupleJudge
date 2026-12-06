"""Add hashed-token sessions for WeChat mini-program authentication.

Revision ID: 0008_wechat_auth_sessions
Revises: 0007_decision_invitations

Existing users/couples/decisions are untouched.
"""
from alembic import op
import sqlalchemy as sa

revision = "0008_wechat_auth_sessions"
down_revision = "0007_decision_invitations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auth_sessions",
        sa.Column("session_id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("token_hash", sa.String(64).with_variant(sa.String(64, collation="utf8mb4_bin"), "mysql"), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("expires_at > created_at", name=op.f("ck_auth_sessions_expires_after_created")),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])


def downgrade() -> None:
    raise RuntimeError("不能自动删除登录会话表；需要回退时请恢复升级前数据库备份")
