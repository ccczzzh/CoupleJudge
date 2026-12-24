"""Additive G02 candidate; never execute against protected data without approval."""
from alembic import op
import sqlalchemy as sa

revision = "0010_g02_account_closure"
down_revision = "0009_g01_unlink_lifecycle"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_bind().dialect.name not in ("sqlite", "mysql"):
        raise RuntimeError("STOP: unsupported G02 dialect")
    op.add_column("users", sa.Column("closed_at", sa.DateTime(), nullable=True))
    op.add_column("users", sa.Column("closed_wechat_openid",
        sa.String(100).with_variant(sa.String(100, collation="utf8mb4_bin"), "mysql"),
        nullable=True))


def downgrade():
    raise RuntimeError("STOP: destructive downgrade prohibited; approved recovery required")
