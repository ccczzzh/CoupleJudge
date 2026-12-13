"""Server-side SQLAlchemy sessions.

A database URL must be explicitly configured. App startup neither creates nor
migrates schemas. WeChat authentication remains fail-closed until implemented.
"""
import os
from functools import lru_cache

from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker


@lru_cache(maxsize=1)
def _session_factory():
    url = os.environ.get("COUPLEJUDGE_DATABASE_URL", "").strip()
    if not url:
        raise HTTPException(status_code=503, detail="数据库连接尚未配置")

    # Bound values can contain private proposals and authentication material.
    engine = (
        create_engine(
            url,
            pool_pre_ping=True,
            hide_parameters=True,
            isolation_level="READ COMMITTED",
        )
        if make_url(url).get_backend_name() == "mysql"
        else create_engine(url, pool_pre_ping=True, hide_parameters=True)
    )

    # SQLite disables foreign-key checks by default, unlike PostgreSQL.
    # Enforce them for the local development database as well.
    if make_url(url).get_backend_name() == "sqlite":
        @event.listens_for(engine, "connect")
        def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys=ON")
            finally:
                cursor.close()

    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    factory = _session_factory()
    with factory() as session:
        yield session
