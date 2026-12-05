"""Candidate: add monotonic edit version to decisions; synthetic targets only."""
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec
from alembic import op
import sqlalchemy as sa

revision = "0010_b53_edit_revision"
down_revision = "0009_g01_unlink_lifecycle"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    if connection.dialect.name == "sqlite":
        if ((connection.engine.url.database != ":memory:"
                and connection.info.get("b4_cli_sqlite_file") != connection.engine.url.database)
                or connection.info.get("b4_3b1_synthetic") is not True
                or connection.exec_driver_sql("PRAGMA foreign_keys").scalar() != 1):
            raise RuntimeError("STOP: synthetic SQLite target only")
    elif connection.dialect.name == "mysql":
        # Reuse the established synthetic-only MySQL target/version/settings guard.
        source = Path(__file__).resolve().parents[1] / "g01_mysql_implementation.py"
        spec = spec_from_file_location("g01_mysql_guard", source)
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        module._require_synthetic(connection)
    else:
        raise RuntimeError("STOP: unsupported dialect")
    op.add_column("decisions", sa.Column("edit_revision", sa.Integer(), nullable=False, server_default="1"))


def downgrade():
    raise RuntimeError("STOP: destructive downgrade of edit-version protection prohibited")
