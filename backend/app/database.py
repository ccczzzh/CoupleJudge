"""Server-side SQLAlchemy sessions.

A database URL must be explicitly configured. App startup neither creates nor
migrates schemas. WeChat authentication remains fail-closed until implemented.
"""
import os
import secrets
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
        self._p1b2_grant = admission.require_active_session_grant()
        super().__init__(*args, **kwargs)

    def get_bind(self, *args, **kwargs):
        # Explicit Session-bound grant survives FastAPI thread hops.
        with admission.grant_context(self._p1b2_grant):
            return super().get_bind(*args, **kwargs)

    def _connection_for_bind(self, *args, **kwargs):
        # Pool checkout may happen in a thread different from dependency entry.
        with admission.grant_context(self._p1b2_grant):
            return super()._connection_for_bind(*args, **kwargs)

    def close(self):
        # Pool checkin is attributed to the lease stored on connection_record.
        with admission.grant_context(self._p1b2_grant):
            return super().close()


@lru_cache(maxsize=1)
def _session_factory():
    # Guard BEFORE configuration or Engine construction.
    admission.require_active_session_grant()
    url = os.environ.get("COUPLEJUDGE_DATABASE_URL", "").strip()
    if not url:
        raise HTTPException(status_code=503, detail="数据库连接尚未配置")

    engine = create_engine(url, pool_pre_ping=True)

    @event.listens_for(engine.pool, "connect")
    def _p1b3_physical_dbapi_opened(dbapi_connection, connection_record):
        # SQLAlchemy can keep a physical connection open after a Session ends.
        # This record must survive until explicit pool disposal/driver close.
        grant = admission.require_active_session_grant()
        key = secrets.token_hex(24)
        proof = admission._physical_open_to_coordinator(grant, key)
        connection_record.info["p1b3_physical_id"] = key
        connection_record.info["p1b3_physical_proof"] = proof

    @event.listens_for(engine.pool, "close")
    def _p1b3_physical_dbapi_closed(dbapi_connection, connection_record):
        # This event may happen without any request ContextVar. Use the token
        # registered on opening and never infer a new requester from the thread.
        key = connection_record.info.get("p1b3_physical_id")
        proof = connection_record.info.get("p1b3_physical_proof")
        if not key or not proof:
            raise admission._unavailable()
        admission._physical_close_to_coordinator(key, proof)
        connection_record.info.pop("p1b3_physical_id", None)
        connection_record.info.pop("p1b3_physical_proof", None)

    @event.listens_for(engine.pool, "checkout")
    def _p1b_checkout_requires_active_lease(dbapi_connection, connection_record, proxy):
        # Connection identity is tracked independently of Engine caching.
        # A grant is authenticated before any DBAPI connection is handed out.
        grant = admission.require_active_session_grant()
        record_id = connection_record.info.setdefault("p1b2_record_id",
                                                       secrets.token_hex(24))
        admission._checkout_to_coordinator(grant, record_id)
        connection_record.info["p1b2_live_grant"] = grant

    @event.listens_for(engine.pool, "checkin")
    def _p1b_checkin_returns_the_original_lease(dbapi_connection, connection_record):
        # Do not guess the owner from this thread's ContextVar: FastAPI may
        # close the Session on a different worker thread than it opened it.
        grant = connection_record.info.get("p1b2_live_grant")
        record_id = connection_record.info.get("p1b2_record_id")
        if grant is None or record_id is None:
            raise admission._unavailable()
        admission._checkin_to_coordinator(grant, record_id)
        connection_record.info.pop("p1b2_live_grant", None)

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
    # FastAPI may resume a sync generator dependency in a different thread:
    # the lease must live on the Session, not on a ContextVar Token spanning
    # the yield boundary. The short-lived context is set/reset in one thread.
    grant = admission.begin_session("api")
    try:
        with admission.grant_context(grant):
            factory = _session_factory()
            session = factory()
        with session:
            yield session
    finally:
        admission.end_session(grant)
