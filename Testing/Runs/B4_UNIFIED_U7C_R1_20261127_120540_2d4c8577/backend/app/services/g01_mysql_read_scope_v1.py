"""P8-F6I.3C-4C-1: experimental MySQL shared GET scope.

STAGE ONLY. Not connected to existing API routes.

Call at the very beginning of each registered private GET.
All private queries, response DTO construction and sensitive
field selection must take place INSIDE this scope.

Caller must use a fresh Session transaction and must not
return ORM objects requiring later database access.

This does NOT authorize write operations.
"""

from contextlib import contextmanager
from uuid import UUID

from sqlalchemy.orm import Session

from app.services.couple_access import (
    CurrentCoupleContext,
    G01RelationshipUnavailable,
)

from app.services.g01_mysql_lock_v2 import (
    MySQLStageProtocolError,
    lock_current_pair,
)


def _assert_mysql(session: Session) -> None:
    if session.get_bind().dialect.name != "mysql":
        raise MySQLStageProtocolError(
            "MySQL shared-read scope only"
        )


def require_locked_target(
    session: Session,
    context: CurrentCoupleContext,
    requested_couple_id: UUID,
) -> CurrentCoupleContext:
    """Check an exact target while the shared lock is still held."""
    if not isinstance(requested_couple_id, UUID):
        raise TypeError("Target couple ID must be UUID")

    if not isinstance(context, CurrentCoupleContext):
        raise TypeError("CurrentCoupleContext required")

    txn = session.get_transaction()
    claim = session.info.get("_p8f6i_mysql_claim")

    if (
        txn is None
        or not txn.is_active
        or not isinstance(claim, tuple)
        or len(claim) != 3
        or claim[0] is not txn
        or claim[1] != "shared"
        or claim[2] != context.couple_id
    ):
        raise MySQLStageProtocolError(
            "Active shared MySQL lock claim required"
        )

    if requested_couple_id != context.couple_id:
        raise G01RelationshipUnavailable(
            "共享资源不存在"
        )

    return context


@contextmanager
def mysql_current_read_scope(
    session: Session,
    actor: UUID,
    *,
    requested_couple_id: UUID | None = None,
    allow_paused: bool = False,
):
    """Hold MySQL shared locks throughout a private GET operation.

    For case_id routes:
      1. Enter this scope BEFORE fetching the case.
      2. Fetch Decision inside the scope.
      3. Call require_locked_target with Decision.couple_id.
      4. Build the complete response DTO inside the scope.

    For couple_id routes, pass the requested couple ID directly.

    This function owns the read transaction, not authentication.
    """
    if not isinstance(session, Session):
        raise TypeError("SQLAlchemy Session required")

    if not isinstance(actor, UUID):
        raise TypeError("Authenticated actor UUID required")

    if (
        requested_couple_id is not None
        and not isinstance(requested_couple_id, UUID)
    ):
        raise TypeError("Requested couple ID must be UUID")

    if type(allow_paused) is not bool:
        raise TypeError("allow_paused must be bool")

    if (
        session.get_transaction() is not None
        or session.in_nested_transaction()
    ):
        raise MySQLStageProtocolError(
            "Fresh outer read transaction required"
        )

    if (
        session.new
        or session.dirty
        or session.deleted
        or session.identity_map
    ):
        raise MySQLStageProtocolError(
            "Read scope requires a fresh ORM state"
        )

    _assert_mysql(session)

    with session.begin():
        current = lock_current_pair(
            session,
            actor,
            exclusive=False,
        )

        if current.status != "active" and not (
            allow_paused and current.status == "paused"
        ):
            raise G01RelationshipUnavailable(
                "共享资源不存在"
            )

        if requested_couple_id is not None:
            require_locked_target(
                session,
                current,
                requested_couple_id,
            )

        # Lock remains held while caller reads and builds its DTO.
        yield current
