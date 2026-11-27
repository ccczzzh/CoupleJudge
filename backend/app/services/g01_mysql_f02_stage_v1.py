"""Stage-only F02 MySQL locking adapter.

Not routed, not deployable. Explicit caller-owned transaction scopes.
Never use code-hint discovery as authorization; revalidate the real
invitation after both user rows have been locked.
"""

from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.services.g01_mysql_lock_v2 import lock_binding_users


_INFO = "_p8f6i_f02_mysql_stage_scope"


def _fresh(session):
    if not isinstance(session, Session):
        raise TypeError("SQLAlchemy Session required")

    if session.get_bind().dialect.name != "mysql":
        raise RuntimeError("STOP: Stage F02 MySQL only")

    if (
        session.get_transaction() is not None
        or session.in_nested_transaction()
        or session.new
        or session.dirty
        or session.deleted
        or session.identity_map
        or _INFO in session.info
        or "_p8f6i_mysql_claim" in session.info
    ):
        raise RuntimeError(
            "STOP: fresh empty F02 Session required"
        )

    if not isinstance(session, Session):
        raise TypeError("SQLAlchemy Session required")


def _check(session, *, allow_nested=False):
    if not isinstance(session, Session):
        raise TypeError("SQLAlchemy Session required")

    if session.get_bind().dialect.name != "mysql":
        raise RuntimeError("STOP: Stage F02 MySQL only")

    txn = session.get_transaction()
    scope = session.info.get(_INFO)

    if (
        txn is None
        or not txn.is_active
        or (session.in_nested_transaction() and not allow_nested)
        or not isinstance(scope, tuple)
        or len(scope) != 5
        or scope[0] is not txn
    ):
        raise RuntimeError(
            "STOP: active Stage F02 lock scope required"
        )

    if scope[1] == "accept":
        expected = (
            txn,
            "binding",
            scope[4],
        )

        if session.info.get("_p8f6i_mysql_claim") != expected:
            raise RuntimeError(
                "STOP: V2 binding claim missing"
            )

    elif scope[1] in ("create", "revoke"):
        if (
            scope[3] is not None
            or scope[4] != (scope[2],)
            or "_p8f6i_mysql_claim" in session.info
        ):
            raise RuntimeError(
                "STOP: single-user F02 scope invalid"
            )

    else:
        raise RuntimeError(
            "STOP: unsupported F02 operation scope"
        )

    return scope


def require_f02_mysql_lock(session):
    """Require a recorded, transaction-owned F02 lock."""
    _check(session, allow_nested=False)


def require_f02_operation(session, mode, actor):
    """Prevent service calls using another user's F02 scope."""
    scope = _check(session, allow_nested=False)

    if (
        not isinstance(actor, UUID)
        or scope[1] != mode
        or scope[2] != actor
    ):
        raise RuntimeError(
            "STOP: F02 operation actor or mode mismatch"
        )


def require_f02_invite_pair(session, inviter, invitee):
    """Recheck that the actual invitation belongs to locked users.

    This check runs after the original service has loaded the
    invitation inside its nested transaction.
    """
    scope = _check(session, allow_nested=True)

    if (
        not isinstance(inviter, UUID)
        or not isinstance(invitee, UUID)
        or inviter == invitee
        or scope[1] != "accept"
        or scope[2] != invitee
        or scope[3] != inviter
        or scope[4] != tuple(
            sorted((inviter, invitee), key=lambda uid: uid.bytes)
        )
    ):
        raise RuntimeError(
            "STOP: invitation owner differs from locked pair"
        )


@contextmanager
def mysql_f02_single_user_scope(session, actor, mode):
    """Use for invite creation and revocation only."""
    if not isinstance(actor, UUID):
        raise TypeError("Authenticated actor UUID required")

    if mode not in ("create", "revoke"):
        raise ValueError("Unsupported single-user operation")

    _fresh(session)

    with session.begin():
        isolation = session.connection().get_isolation_level().upper()

        if isolation != "READ COMMITTED":
            raise RuntimeError("STOP: READ COMMITTED required")

        user = session.scalar(
            select(User)
            .where(User.user_id == actor)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        if user is None:
            raise ValueError("User not found")

        txn = session.get_transaction()
        session.info[_INFO] = (
            txn, mode, actor, None, (actor,)
        )

        try:
            require_f02_operation(session, mode, actor)
            yield
        finally:
            session.info.pop(_INFO, None)


@contextmanager
def mysql_f02_accept_scope(session, inviter, invitee):
    """Lock two users before calling the actual F02 accept service.

    The inviter argument must be a hint obtained from a separately
    completed read-only lookup. The service must re-read the code
    and verify invitation ownership under these locks.
    """
    if not isinstance(inviter, UUID) or not isinstance(invitee, UUID):
        raise TypeError("Server-validated user UUIDs required")

    if inviter == invitee:
        raise ValueError("Cannot accept your own invitation")

    _fresh(session)

    ids = tuple(
        sorted((inviter, invitee), key=lambda uid: uid.bytes)
    )

    with session.begin():
        lock_binding_users(session, inviter, invitee)

        txn = session.get_transaction()
        session.info[_INFO] = (
            txn, "accept", invitee, inviter, ids
        )

        try:
            require_f02_operation(session, "accept", invitee)
            yield
        finally:
            session.info.pop(_INFO, None)
