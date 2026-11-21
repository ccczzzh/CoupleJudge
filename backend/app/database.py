"""Server-side SQLAlchemy sessions.

A database URL must be explicitly configured. App startup neither creates nor
migrates schemas. WeChat authentication remains fail-closed until implemented.
"""
import os
from functools import lru_cache

from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app import maintenance_admission as admission


class _P1BGuardedSession(Session):
    """Deny direct cached-factory use outside an admitted session scope.

    This staging implementation does not yet carry durable cross-thread lease
    provenance; the coordinator is deliberately unavailable and all DB work
    fails closed. Do not deploy until context propagation and pool-hook
    integration have independent runtime evidence.
    """

    def __init__(self, *args, **kwargs):
        admission.require_active_session_grant()
        super().__init__(*args, **kwargs)

    def get_bind(self, *args, **kwargs):
        admission.require_active_session_grant()
        return super().get_bind(*args, **kwargs)


@lru_cache(maxsize=1)
def _session_factory():
    # Guard BEFORE configuration or Engine construction.
    admission.require_active_session_grant()
    url = os.environ.get("COUPLEJUDGE_DATABASE_URL", "").strip()
    if not url:
        raise HTTPException(status_code=503, detail="数据库连接尚未配置")

    engine = create_engine(url, pool_pre_ping=True)

    @event.listens_for(engine.pool, "checkout")
    def _p1b_checkout_requires_active_lease(dbapi_connection, connection_record, proxy):
        admission.require_active_session_grant()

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

    return sessionmaker(bind=engine, class_=_P1BGuardedSession,
                        autoflush=False, expire_on_commit=False)


def get_db():
    # Hold a distinct business/API scope through Session.close(), including
    # exceptional generator-finalization paths. The broker is not installed.
    with admission.admitted_session("api"):
        factory = _session_factory()
        with factory() as session:
            yield session
