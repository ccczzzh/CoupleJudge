"""P8-F6I.3C: experimental MySQL lock candidate.

STAGE ONLY.

Not wired into API routes or production services.

Requires a fresh SQLAlchemy Session transaction configured with
READ COMMITTED.

Caller owns commit/rollback.

All relevant writers must eventually adopt the same lock order.

This module alone does NOT close G02-S2/F5C2.
"""

from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import (
    Couple,
    CurrentCoupleMembership,
    User,
)

from app.services.couple_access import (
    CurrentCoupleContext,
    G01MembershipConflict,
    G01RelationshipUnavailable,
)


class MySQLStageProtocolError(RuntimeError):
    """Candidate protocol precondition or integration failure."""


def _preflight(session: Session):
    """Validate that the SQLAlchemy session is safe to use.

    This helper is for the experimental MySQL candidate only.

    It does not start or commit a transaction.
    """

    if not isinstance(session, Session):
        raise TypeError("SQLAlchemy Session required")

    txn = session.get_transaction()

    if (
        txn is None
        or not txn.is_active
        or session.in_nested_transaction()
    ):
        raise MySQLStageProtocolError(
            "Explicit outer transaction required"
        )

    if session.get_bind().dialect.name != "mysql":
        raise MySQLStageProtocolError(
            "MySQL-only candidate"
        )

    if session.new or session.dirty or session.deleted:
        raise MySQLStageProtocolError(
            "Pending ORM changes before lock"
        )

    if session.identity_map:
        raise MySQLStageProtocolError(
            "Session must have a fresh identity map"
        )

    if "_p8f6i_mysql_claim" in session.info:
        previous_claim = session.info["_p8f6i_mysql_claim"]

        if (
            not isinstance(previous_claim, tuple)
            or len(previous_claim) != 3
        ):
            raise MySQLStageProtocolError(
                "Invalid Session claim metadata"
            )

        previous_txn = previous_claim[0]

        if (
            getattr(previous_txn, "session", None) is not session
            or not hasattr(previous_txn, "is_active")
        ):
            raise MySQLStageProtocolError(
                "Invalid prior Session transaction"
            )

        if previous_txn is txn:
            raise MySQLStageProtocolError(
                "Session lock claim already used"
            )

        if previous_txn.is_active:
            raise MySQLStageProtocolError(
                "Prior Session claim transaction still active"
            )

        # Previous transaction has finished.
        # Discard its claim before establishing a fresh claim.
        # Do not reuse it as authorization.
        session.info.pop("_p8f6i_mysql_claim", None)

    connection = session.connection()

    level = str(connection.get_isolation_level())

    level = (
        level
        .replace("_", " ")
        .replace("-", " ")
        .upper()
        .strip()
    )

    if level != "READ COMMITTED":
        raise MySQLStageProtocolError(
            "READ COMMITTED must be configured before transaction"
        )

    return txn


def _sorted_ids(user_ids):
    """Return UUIDs in deterministic order."""

    ids = tuple(user_ids)

    if not ids or any(
        not isinstance(uid, UUID)
        for uid in ids
    ):
        raise TypeError(
            "User IDs must be UUIDs"
        )

    if len(set(ids)) != len(ids):
        raise G01MembershipConflict(
            "Duplicate users"
        )

    return tuple(
        sorted(
            ids,
            key=lambda uid: uid.bytes,
        )
    )


def _lock_users(
    session: Session,
    ids,
    *,
    exclusive: bool,
):
    """Lock user rows in deterministic UUID order.

    Shared mode:
        SELECT ... FOR SHARE

    Exclusive mode:
        SELECT ... FOR UPDATE

    Actual behavior must be verified with MySQL InnoDB.
    """

    rows = {}

    for uid in _sorted_ids(ids):

        statement = (
            select(User)
            .where(User.user_id == uid)
            .with_for_update(
                read=not exclusive
            )
            .execution_options(
                populate_existing=True
            )
        )

        row = session.scalar(statement)

        if row is None:
            raise G01RelationshipUnavailable(
                "User not available"
            )

        rows[uid] = row

    return rows


def lock_current_pair(
    session: Session,
    actor: UUID,
    *,
    exclusive: bool = False,
) -> CurrentCoupleContext:
    """Experimental current-couple locking protocol.

    Steps:

    1. Validate the caller-owned transaction.
    2. Discover a candidate relationship.
    3. Lock both users in deterministic order.
    4. Lock the couple row.
    5. Lock both membership rows.
    6. Revalidate current ownership and relationship state.

    Discovery queries are hints only.

    Authorization must be determined from data checked
    after acquiring the required locks.

    This is not yet an approved production authorization guard.
    """

    if not isinstance(actor, UUID):
        raise TypeError(
            "Authenticated actor UUID required"
        )

    if type(exclusive) is not bool:
        raise TypeError(
            "exclusive must be bool"
        )

    txn = _preflight(session)

    # --------------------------------------------------------
    # Discover candidate relationship.
    #
    # Do not authorize based on this initial result.
    # --------------------------------------------------------

    hint = session.scalar(
        select(CurrentCoupleMembership.couple_id)
        .where(
            CurrentCoupleMembership.user_id == actor
        )
    )

    if hint is None:
        raise G01RelationshipUnavailable(
            "No current relationship"
        )

    pair = session.execute(
        select(
            Couple.partner_a_id,
            Couple.partner_b_id,
        )
        .where(
            Couple.couple_id == hint
        )
    ).first()

    if pair is None:
        raise G01RelationshipUnavailable(
            "Relationship not found"
        )

    a_id, b_id = pair

    ids = _sorted_ids(
        (a_id, b_id)
    )

    if actor not in ids:
        raise G01RelationshipUnavailable(
            "Actor not in pair"
        )

    # --------------------------------------------------------
    # Lock authoritative user rows.
    # --------------------------------------------------------

    users = _lock_users(
        session,
        ids,
        exclusive=exclusive,
    )

    # --------------------------------------------------------
    # Lock relationship row.
    # --------------------------------------------------------

    couple = session.scalar(
        select(Couple)
        .where(
            Couple.couple_id == hint
        )
        .with_for_update(
            read=not exclusive
        )
        .execution_options(
            populate_existing=True
        )
    )

    if couple is None:
        raise G01RelationshipUnavailable(
            "Relationship disappeared"
        )

    if (
        couple.partner_a_id,
        couple.partner_b_id,
    ) != (
        a_id,
        b_id,
    ):
        raise G01MembershipConflict(
            "Relationship members changed"
        )

    if couple.status not in (
        "active",
        "paused",
    ):
        raise G01RelationshipUnavailable(
            "Relationship is not current"
        )

    # --------------------------------------------------------
    # Lock and verify both membership rows.
    # --------------------------------------------------------

    expected = {
        a_id: "A",
        b_id: "B",
    }

    memberships = {}

    for uid in ids:

        row = session.scalar(
            select(CurrentCoupleMembership)
            .where(
                CurrentCoupleMembership.user_id == uid
            )
            .with_for_update(
                read=not exclusive
            )
            .execution_options(
                populate_existing=True
            )
        )

        if row is None:
            raise G01RelationshipUnavailable(
                "Membership disappeared"
            )

        memberships[uid] = row

    for uid in ids:

        row = memberships[uid]

        if (
            row.couple_id != hint
            or row.side != expected[uid]
        ):
            raise G01MembershipConflict(
                "Current membership mismatch"
            )

        if users[uid].is_couple_linked is not True:
            raise G01MembershipConflict(
                "Legacy link flag mismatch"
            )

    # --------------------------------------------------------
    # Check exact membership count.
    # --------------------------------------------------------

    all_members = session.scalars(
        select(CurrentCoupleMembership.user_id)
        .where(
            CurrentCoupleMembership.couple_id == hint
        )
    ).all()

    if (
        len(all_members) != 2
        or set(all_members) != set(ids)
    ):
        raise G01MembershipConflict(
            "Unexpected membership count"
        )

    # --------------------------------------------------------
    # Detect a conflicting current relationship.
    # --------------------------------------------------------

    competing = session.scalar(
        select(Couple.couple_id)
        .where(
            Couple.couple_id != hint,
            Couple.status.in_(
                ("active", "paused")
            ),
            or_(
                Couple.partner_a_id.in_(ids),
                Couple.partner_b_id.in_(ids),
            ),
        )
        .limit(1)
    )

    if competing is not None:
        raise G01MembershipConflict(
            "Competing active relationship"
        )

    # --------------------------------------------------------
    # Validate lifecycle fields.
    # --------------------------------------------------------

    if (
        couple.version is None
        or couple.version < 0
    ):
        raise G01MembershipConflict(
            "Invalid relationship version"
        )

    if (
        couple.unlinked_at is not None
        or couple.unlink_method is not None
    ):
        raise G01MembershipConflict(
            "Unexpected terminal fields"
        )

    # --------------------------------------------------------
    # Record the candidate claim in the Session.
    #
    # This does not replace database row locks.
    # --------------------------------------------------------

    session.info["_p8f6i_mysql_claim"] = (
        txn,
        "exclusive" if exclusive else "shared",
        hint,
    )

    return CurrentCoupleContext(
        couple_id=couple.couple_id,
        partner_a_id=a_id,
        partner_b_id=b_id,
        status=couple.status,
        version=couple.version,
    )


def lock_binding_users(
    session: Session,
    inviter: UUID,
    invitee: UUID,
):
    """Experimental first step for binding two users.

    Lock both user rows in deterministic order.

    The caller must still revalidate:

    - Invitation ownership
    - Invitation status
    - Invitation expiry
    - User identities
    - Current membership absence
    - Existing active relationships
    - Compare-and-swap conditions

    The same transaction must own the eventual mutations.
    """

    ids = _sorted_ids(
        (inviter, invitee)
    )

    txn = _preflight(session)

    users = _lock_users(
        session,
        ids,
        exclusive=True,
    )

    for uid in ids:

        if users[uid].is_couple_linked is True:
            raise G01MembershipConflict(
                "User already linked"
            )

        membership = session.scalar(
            select(
                CurrentCoupleMembership.user_id
            )
            .where(
                CurrentCoupleMembership.user_id == uid
            )
        )

        if membership is not None:
            raise G01MembershipConflict(
                "User has current membership"
            )

        existing = session.scalar(
            select(Couple.couple_id)
            .where(
                Couple.status.in_(
                    ("active", "paused")
                ),
                or_(
                    Couple.partner_a_id == uid,
                    Couple.partner_b_id == uid,
                ),
            )
            .limit(1)
        )

        if existing is not None:
            raise G01MembershipConflict(
                "Active relationship exists"
            )

    session.info["_p8f6i_mysql_claim"] = (
        txn,
        "binding",
        ids,
    )

    return (
        users[inviter],
        users[invitee],
    )
