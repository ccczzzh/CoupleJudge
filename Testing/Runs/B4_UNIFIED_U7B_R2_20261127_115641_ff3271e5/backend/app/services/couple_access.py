"""G01 foundational lock and *current-membership* guards (SQLite only).

NOT an unlink implementation. No API imports this module at this stage.

Every G01 mutation must begin with ``with session.begin():`` and call
``lock_g01_sqlite_transaction(session)`` as its FIRST database operation.
``BEGIN IMMEDIATE`` serializes SQLite writers before membership/status reads.
A MySQL write-lock implementation has NOT been reviewed; fail closed.

This helper does not by itself serialize existing decision/feedback writes.
Those entrypoints must adopt the same protocol before G01 can be released.
"""
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Couple, CurrentCoupleMembership, User


class G01MembershipConflict(RuntimeError):
    """A legacy flag, two-person relationship or membership is inconsistent."""


class G01RelationshipUnavailable(LookupError):
    """No authorized, currently active/paused couple for this actor."""


@dataclass(frozen=True)
class CurrentCoupleContext:
    couple_id: UUID
    partner_a_id: UUID
    partner_b_id: UUID
    status: str
    version: int


def lock_g01_sqlite_transaction(session: Session) -> None:
    """Claim the SQLite writer lock before reading membership or relation.

    The caller owns begin/commit/rollback; no connection URL is constructed
    here. Only supports a new explicit outer transaction with no ORM changes.
    A failed operation must be rolled back by the owning transaction context.
    """
    if not isinstance(session, Session):
        raise TypeError("G01 requires a SQLAlchemy Session")
    txn = session.get_transaction()
    if txn is None or not txn.is_active or session.in_nested_transaction():
        raise RuntimeError("G01 requires an explicit outer transaction")
    if session.new or session.dirty or session.deleted:
        raise RuntimeError("G01 lock must precede ORM writes")
    if session.get_bind().dialect.name != "sqlite":
        raise RuntimeError("STOP: G01 non-SQLite concurrency is unverified")
    if session.info.get("_g01_locked_txn") is txn:
        raise RuntimeError("G01 writer lock already acquired for transaction")

    # With a new transaction, SQLAlchemy's connection acquisition emits no
    # SELECT. An unexpected already-open SQLite transaction fails closed.
    connection = session.connection()
    connection.exec_driver_sql("BEGIN IMMEDIATE")
    session.info["_g01_locked_txn"] = txn
    # A reused Session may already have cached identity-map objects. Reading
    # after the lock must never rely on pre-lock cached couple/membership.
    session.expire_all()


def require_g01_sqlite_lock(session: Session) -> None:
    """Reject accidental use of the membership reader without write lock."""
    txn = session.get_transaction()
    if txn is None or session.info.get("_g01_locked_txn") is not txn:
        raise RuntimeError("G01 membership check requires writer lock")


def current_couple_for_write(session: Session, actor_user_id: UUID) -> CurrentCoupleContext:
    """Fail closed on missing, malformed or contradictory current membership.

    No fallback to the legacy ``is_couple_linked`` flag. All queries happen
    after obtaining BEGIN IMMEDIATE. This is the basis for G01 service logic,
    not a substitute for the later API's authenticated actor resolution.
    """
    require_g01_sqlite_lock(session)
    if not isinstance(actor_user_id, UUID):
        raise TypeError("Actor must be server-authenticated UUID")

    actor_membership = session.scalar(
        select(CurrentCoupleMembership)
        .where(CurrentCoupleMembership.user_id == actor_user_id)
        .execution_options(populate_existing=True)
    )
    if actor_membership is None:
        raise G01RelationshipUnavailable("当前没有已绑定的情侣关系")

    couple = session.scalar(
        select(Couple)
        .where(Couple.couple_id == actor_membership.couple_id)
        .execution_options(populate_existing=True)
    )
    if couple is None or couple.status not in ("active", "paused"):
        raise G01MembershipConflict("当前情侣归属与关系状态不一致")
    if couple.partner_a_id == couple.partner_b_id:
        raise G01MembershipConflict("情侣关系的两个成员不能相同")

    expected = {
        couple.partner_a_id: "A",
        couple.partner_b_id: "B",
    }
    members = session.scalars(
        select(CurrentCoupleMembership)
        .where(CurrentCoupleMembership.couple_id == couple.couple_id)
        .execution_options(populate_existing=True)
    ).all()
    if (len(members) != 2 or
            {member.user_id: member.side for member in members} != expected):
        raise G01MembershipConflict("当前成员归属不完整或角色冲突")
    if actor_user_id not in expected:
        raise G01MembershipConflict("会话成员不属于当前关系")

    user_rows = session.scalars(
        select(User)
        .where(User.user_id.in_(tuple(expected)))
        .execution_options(populate_existing=True)
    ).all()
    if (len(user_rows) != 2 or
            any(user.is_couple_linked is not True for user in user_rows)):
        raise G01MembershipConflict("旧绑定标志与当前关系不一致")

    # Detect relationships omitted by a corrupt/incomplete migration. A user
    # may only belong to one active/paused Couple, even when mapping is stale.
    competing = session.scalar(
        select(Couple.couple_id).where(
            Couple.couple_id != couple.couple_id,
            Couple.status.in_(("active", "paused")),
            or_(Couple.partner_a_id.in_(tuple(expected)),
                Couple.partner_b_id.in_(tuple(expected))),
        ).limit(1)
    )
    if competing is not None:
        raise G01MembershipConflict("存在重复的当前情侣关系")

    if couple.version is None or couple.version < 0:
        raise G01MembershipConflict("情侣关系版本无效")
    if couple.unlinked_at is not None or couple.unlink_method is not None:
        raise G01MembershipConflict("未解绑关系存在异常终态字段")

    return CurrentCoupleContext(
        couple_id=couple.couple_id,
        partner_a_id=couple.partner_a_id,
        partner_b_id=couple.partner_b_id,
        status=couple.status,
        version=couple.version,
    )

def current_couple_for_read(session: Session, actor_user_id: UUID) -> CurrentCoupleContext:
    """Check authoritative two-person membership for a shared read, fail closed.

    No legacy-flag fallback and no writes. This is only a provisional G01
    SQLite read guard; migration/other-dialect and concurrency acceptance
    remain separate release blockers. Never call with a client-supplied actor.
    """
    if not isinstance(actor_user_id, UUID):
        raise TypeError("Actor must be server-authenticated UUID")
    if session.get_bind().dialect.name != "sqlite":
        raise RuntimeError("STOP: G01 non-SQLite shared reads are unverified")
    membership = session.scalar(
        select(CurrentCoupleMembership)
        .where(CurrentCoupleMembership.user_id == actor_user_id)
        .execution_options(populate_existing=True)
    )
    if membership is None:
        raise G01RelationshipUnavailable("没有当前情侣关系")
    couple = session.scalar(
        select(Couple)
        .where(Couple.couple_id == membership.couple_id)
        .execution_options(populate_existing=True)
    )
    if couple is None or couple.status not in ("active", "paused"):
        raise G01MembershipConflict("当前情侣关系无效")
    if couple.partner_a_id == couple.partner_b_id:
        raise G01MembershipConflict("当前情侣成员不完整")
    expected = {couple.partner_a_id: "A", couple.partner_b_id: "B"}
    if actor_user_id not in expected:
        raise G01MembershipConflict("当前成员与关系不符")
    members = session.scalars(
        select(CurrentCoupleMembership)
        .where(CurrentCoupleMembership.couple_id == couple.couple_id)
        .execution_options(populate_existing=True)
    ).all()
    if len(members) != 2 or {m.user_id: m.side for m in members} != expected:
        raise G01MembershipConflict("当前情侣双人映射不完整")
    users = session.scalars(
        select(User)
        .where(User.user_id.in_(tuple(expected)))
        .execution_options(populate_existing=True)
    ).all()
    if len(users) != 2 or any(u.is_couple_linked is not True for u in users):
        raise G01MembershipConflict("成员旧标记不一致")
    duplicate = session.scalar(
        select(Couple.couple_id).where(
            Couple.couple_id != couple.couple_id,
            Couple.status.in_(("active", "paused")),
            or_(Couple.partner_a_id.in_(tuple(expected)),
                Couple.partner_b_id.in_(tuple(expected))),
        ).limit(1)
    )
    if duplicate is not None:
        raise G01MembershipConflict("当前情侣关系重复")
    if couple.version is None or couple.version < 0:
        raise G01MembershipConflict("情侣版本无效")
    if couple.unlinked_at is not None or couple.unlink_method is not None:
        raise G01MembershipConflict("活跃关系存在终止字段")
    return CurrentCoupleContext(
        couple_id=couple.couple_id,
        partner_a_id=couple.partner_a_id,
        partner_b_id=couple.partner_b_id,
        status=couple.status,
        version=couple.version,
    )


def require_g01_shared_read(
    session: Session, actor_user_id: UUID, couple_id: UUID, *, allow_paused: bool = False,
) -> CurrentCoupleContext:
    """Validate actor, the exact requested pair, and allowed shared-read state.

    Malformed and missing membership both appear as unavailable externally;
    an old case_id / couple_id cannot revive an unlinked relationship.
    """
    try:
        current = current_couple_for_read(session, actor_user_id)
    except (G01MembershipConflict, G01RelationshipUnavailable) as exc:
        raise G01RelationshipUnavailable("共享资源不存在") from exc
    if current.couple_id != couple_id:
        raise G01RelationshipUnavailable("共享资源不存在")
    if current.status != "active" and not (allow_paused and current.status == "paused"):
        raise G01RelationshipUnavailable("共享资源不存在")
    return current
