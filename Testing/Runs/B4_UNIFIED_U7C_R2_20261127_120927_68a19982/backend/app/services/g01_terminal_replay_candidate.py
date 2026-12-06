"""Stage-only MySQL historical terminal-unlink replay.

Not routed, not deployable. The authenticated actor may receive only a
minimal receipt for their own completed mutual accept or safety exit.
All bind/unlink writers must follow V2 user-row locking for race safety.
"""

from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import (
    Couple,
    CoupleLifecycleEvent,
    CoupleOperationIdempotency,
    CoupleUnlinkRequest,
    CurrentCoupleMembership,
    User,
)
from app.services import g01_recent_auth as recent
from app.services.couple_access import (
    G01MembershipConflict,
    G01RelationshipUnavailable,
)
from app.services.couple_unlink import (
    G01Conflict,
    UnlinkServiceResult,
    _key_digest,
    _payload_digest,
)


def replay_terminal_unlink_operation(
    session: Session,
    *,
    actor: UUID,
    operation: str,
    idempotency_key: str,
    confirm: bool,
    request_id: UUID | None = None,
    bearer_token: str,
    proof: recent.G01WechatProof,
) -> UnlinkServiceResult:
    """Return only an authenticated historical terminal-operation receipt."""

    if not isinstance(session, Session):
        raise TypeError("SQLAlchemy Session required")

    if not isinstance(actor, UUID):
        raise TypeError("Server-authenticated actor UUID required")

    if type(confirm) is not bool or confirm is not True:
        raise ValueError("Explicit confirmation required")

    if type(operation) is not str or operation not in (
        "respond", "safety_exit"
    ):
        raise ValueError("Only terminal unlink replay is supported")

    if operation == "respond":
        if not isinstance(request_id, UUID):
            raise TypeError("Original request UUID required")

        payload = _payload_digest(
            "respond",
            f"{request_id}:accept:confirmed=True",
        )

        method = "mutual"
        event_type = "unlink_accepted"

    else:
        if request_id is not None:
            raise ValueError("Safety exit cannot specify a request ID")

        payload = _payload_digest(
            "safety_exit", "confirm=true"
        )

        method = "safety"
        event_type = "safety_exit"

    digest = _key_digest(idempotency_key)

    dialect = session.get_bind().dialect.name
    if dialect not in ("sqlite", "mysql"):
        raise RuntimeError("STOP: unsupported replay dialect")

    if (
        session.get_transaction() is not None
        or session.in_nested_transaction()
        or session.new
        or session.dirty
        or session.deleted
        or session.identity_map
        or "_p8f6i_mysql_claim" in session.info
        or "_p8f6i_mysql_unlink_scope_v1" in session.info
    ):
        raise RuntimeError(
            "STOP: fresh empty Session transaction required"
        )

    with session.begin():

        if dialect == "sqlite":
            from app.services.couple_access import lock_g01_sqlite_transaction
            lock_g01_sqlite_transaction(session)
        elif session.connection().get_isolation_level().upper() != "READ COMMITTED":
            raise RuntimeError("STOP: READ COMMITTED required")

        # Acquire actor's authoritative row before checking memberships
        # or discovering historical operation records.
        user = session.scalar(
            select(User)
            .where(User.user_id == actor)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        if user is None:
            raise G01RelationshipUnavailable(
                "No eligible terminal receipt"
            )

        # Stage-only: revalidate session and one-use WeChat proof
        # inside the actor-row-locked terminal replay transaction.
        # Authentication is enforced by this service itself.
        # No caller-supplied callback can bypass this check.
        recent.require_g01_terminal_replay_auth(
            session,
            actor=actor,
            bearer_token=bearer_token,
            proof=proof,
            operation=(
                "unlink_safety_exit"
                if operation == "safety_exit"
                else "unlink_request_accept"
            ),
            locked_user=user,
        )
        current = session.scalar(
            select(CurrentCoupleMembership.user_id)
            .where(CurrentCoupleMembership.user_id == actor)
        )

        if current is not None or user.is_couple_linked is not False:
            raise G01RelationshipUnavailable(
                "No eligible terminal receipt"
            )

        # Reject legacy inconsistencies and a rebind whose membership
        # mapping is missing or corrupt.
        active = session.scalar(
            select(Couple.couple_id)
            .where(
                Couple.status.in_(("active", "paused")),
                or_(
                    Couple.partner_a_id == actor,
                    Couple.partner_b_id == actor,
                ),
            )
            .limit(1)
        )

        if active is not None:
            raise G01MembershipConflict(
                "Current relationship state inconsistent"
            )

        # Ledger uniqueness is scoped by couple_id. Search ALL old pairs
        # and reject ambiguity rather than choosing one matching row.
        rows = session.scalars(
            select(CoupleOperationIdempotency)
            .where(
                CoupleOperationIdempotency.actor_user_id == actor,
                CoupleOperationIdempotency.operation == operation,
                CoupleOperationIdempotency.key_digest == digest,
            )
            .execution_options(populate_existing=True)
        ).all()

        if not rows:
            raise G01RelationshipUnavailable(
                "No eligible terminal receipt"
            )

        if len(rows) != 1:
            raise G01Conflict(
                "Ambiguous historical idempotency key"
            )

        row = rows[0]

        if (
            row.payload_digest != payload
            or row.result_status != "unlinked"
        ):
            raise G01Conflict(
                "Historical operation receipt mismatch"
            )

        couple = session.scalar(
            select(Couple)
            .where(Couple.couple_id == row.couple_id)
            .with_for_update(read=True)
            .execution_options(populate_existing=True)
        )

        if (
            couple is None
            or couple.status != "unlinked"
            or couple.unlink_method != method
            or couple.unlinked_at is None
            or actor not in (
                couple.partner_a_id,
                couple.partner_b_id,
            )
        ):
            raise G01MembershipConflict(
                "Historical receipt ownership mismatch"
            )

        if operation == "respond":

            if row.result_request_id != request_id:
                raise G01Conflict(
                    "Historical request identifier mismatch"
                )

            request = session.scalar(
                select(CoupleUnlinkRequest)
                .where(
                    CoupleUnlinkRequest.request_id == request_id
                )
                .with_for_update(read=True)
                .execution_options(populate_existing=True)
            )

            if (
                request is None
                or request.couple_id != row.couple_id
                or request.responder_user_id != actor
                or request.status != "accepted"
                or request.pending_slot is not None
            ):
                raise G01MembershipConflict(
                    "Historical acceptance receipt inconsistent"
                )

        elif row.result_request_id is not None:
            raise G01MembershipConflict(
                "Historical safety receipt inconsistent"
            )

        event = session.scalar(
            select(CoupleLifecycleEvent.event_id)
            .where(
                CoupleLifecycleEvent.couple_id == row.couple_id,
                CoupleLifecycleEvent.actor_user_id == actor,
                CoupleLifecycleEvent.event_type == event_type,
            )
            .limit(1)
        )

        if event is None:
            raise G01MembershipConflict(
                "Historical terminal event missing"
            )

        if session.new or session.dirty or session.deleted:
            raise RuntimeError(
                "STOP: terminal replay must be read-only"
            )

        receipt = UnlinkServiceResult(
            status="unlinked",
            couple_id=row.couple_id,
            request_id=request_id,
            unlinked_at=couple.unlinked_at,
            method=method,
            replayed=True,
        )

    return receipt