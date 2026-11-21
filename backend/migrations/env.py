"""Alembic migration environment for Step 11 (local SQLite ONLY).

We deliberately do not reuse COUPLEJUDGE_DATABASE_URL: a production URL
must never be used accidentally when running the Step 11 migration commands.
A temporary SQLite target can be specified for testing via the path override.
"""
# P1C-1: enforced at the ORIGINAL entrypoint before DB/FS/migration imports.
from p1c_gate import require_entrypoint as _p1c_require_entrypoint
_p1c_require_entrypoint("sqlite_alembic_env")

from logging.config import fileConfig
from pathlib import Path
import os

from alembic import context
from sqlalchemy import create_engine, pool
from sqlalchemy.engine import make_url

from app.models import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
BACKEND = Path(__file__).resolve().parents[1]
DEFAULT_LOCAL_DB = BACKEND / "instance" / "couplejudge_dev.sqlite3"


def migration_db_path() -> Path:
    override = os.environ.get("COUPLEJUDGE_MIGRATION_SQLITE_PATH", "").strip()
    db_path = Path(override) if override else DEFAULT_LOCAL_DB
    if db_path.suffix.lower() != ".sqlite3":
        raise ValueError("Alembic 本阶段只允许 *.sqlite3 本地开发数据库")
    return db_path.resolve()


def migration_url() -> str:
    db_path = migration_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    url = f"sqlite+pysqlite:///{db_path.as_posix()}"
    if make_url(url).get_backend_name() != "sqlite":
        raise ValueError("禁止对非 SQLite 数据库执行第 11 步迁移")
    return url


def run_migrations_offline() -> None:
    context.configure(url=migration_url(), target_metadata=target_metadata,
                      literal_binds=True, dialect_opts={"paramstyle": "named"},
                      compare_type=True, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(migration_url(), poolclass=pool.NullPool)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata,
                              compare_type=True, render_as_batch=True)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
