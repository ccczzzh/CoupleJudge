"""Stage-only MySQL G01 unlink write-scope experiment.

NOT routed, NOT production-ready, NOT a migration.

The caller must obtain an authenticated actor before entering this scope.
Existing SQLite service semantics are preserved.

Post-unlink idempotent replay, recent WeChat authentication, and all
business-writer coordination remain separate acceptance gates.
"""

from contextlib import contextmanager
from uuid import UUID

from sqlalchemy.orm import Session

from app.services.couple_access import (
    CurrentCoupleContext,
    G01RelationshipUnavailable,
    current_couple_for_write as sqlite_current_for_write,
    require_g01_sqlite_lock as sqlite_require_lock,
)
from app.services.g01_mysql_lock_v2 import lock_current_pair


_CONTEXT_KEY = "_p8f6i_mysql_unlink_scope_v1"
_CLAIM_KEY = "_p8f6i_mysql_claim"


def require_g01_unlink_write_lock(session: Session) -> None:
    """Require the same exclusive V2 transaction and actor context."""
    if not isinstance(session, Session):
        raise TypeError("SQLAlchemy Session required")

    dialect = session.get_bind().dialect.name

    if dialect == "sqlite":
        return sqlite_require_lock(session)

    if dialect != "mysql":
        raise RuntimeError("STOP: unsupported G01 unlink dialect")

    txn = session.get_transaction()
    claim = session.info.get(_CLAIM_KEY)
    saved = session.info.get(_CONTEXT_KEY)

    if (
        txn is None
        or not txn.is_active
        or session.in_nested_transaction()
        or not isinstance(claim, tuple)
        or len(claim) != 3
        or claim[0] is not txn
        or claim[1] != "exclusive"
        or not isinstance(saved, tuple)
        or len(saved) != 3
        or saved[0] is not txn
        or not isinstance(saved[1], UUID)
        or not isinstance(saved[2], CurrentCoupleContext)
        or claim[2] != saved[2].couple_id
        or saved[1] not in (
            saved[2].partner_a_id,
            saved[2].partner_b_id,
        )
    ):
        raise RuntimeError(
            "STOP: active exclusive MySQL unlink scope required"
        )


def current_couple_for_unlink_write(
    session: Session,
    actor: UUID,
) -> CurrentCoupleContext:
    """Reuse the validated current pair without acquiring a second lock."""
    if session.get_bind().dialect.name == "sqlite":
        return sqlite_current_for_write(session, actor)

    require_g01_unlink_write_lock(session)
    saved = session.info[_CONTEXT_KEY]

    if not isinstance(actor, UUID) or actor != saved[1]:
        raise G01RelationshipUnavailable("共享资源不存在")

    return saved[2]


@contextmanager
def mysql_unlink_write_scope(session: Session, actor: UUID):
    """Own a fresh, exclusive MySQL transaction for G01 service calls.

    This context manager is intentionally not connected to HTTP.
    No service is invoked automatically; caller must call it inside
    the yielded scope and build response DTO before scope exit.
    """
    if not isinstance(session, Session):
        raise TypeError("SQLAlchemy Session required")

    if not isinstance(actor, UUID):
        raise TypeError("Authenticated actor UUID required")

    if session.get_bind().dialect.name != "mysql":
        raise RuntimeError("STOP: MySQL unlink scope only")

    if (
        session.get_transaction() is not None
        or session.in_nested_transaction()
        or session.new
        or session.dirty
        or session.deleted
        or session.identity_map
        or _CONTEXT_KEY in session.info
    ):
        raise RuntimeError(
            "STOP: fresh empty outer transaction required"
        )

    with session.begin():
        ctx = lock_current_pair(
            session,
            actor,
            exclusive=True,
        )

        txn = session.get_transaction()
        session.info[_CONTEXT_KEY] = (txn, actor, ctx)

        try:
            require_g01_unlink_write_lock(session)
            yield ctx
        finally:
            session.info.pop(_CONTEXT_KEY, None)
