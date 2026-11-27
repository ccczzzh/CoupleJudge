"""Step 8: minimal server-side couple invitation and binding service.

Roles are assigned once, when accepting an invitation:
- Opposite-sex (explicitly male/female) pair: male => Partner A, female => Partner B.
- Same/undisclosed/unrecognized sex values: inviter => Partner A, invitee => Partner B.
This follows the previously supplied UI mockup, page 2. It should be
confirmed with the product owner before public launch.

Never accept an actor_user_id from a client request body. API authentication
must resolve it from a verified server-side session (not implemented here).
The caller commits successful transactions and rolls back failed ones.
"""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import secrets
from uuid import UUID

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.models.couple import Couple
from app.models.current_couple_membership import CurrentCoupleMembership
from app.models.couple_invite import CoupleInvite
from app.models.user import User
from app.services.g01_mysql_f02_stage_v1 import (
    require_f02_mysql_lock,
    require_f02_operation,
    require_f02_invite_pair,
)

# Exclude easily confused O/0 and I/1. 32 symbols, 12 characters = 60 bits.
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_CODE_LENGTH = 12
_MALE = {"male", "m", "男", "男生", "男性"}
_FEMALE = {"female", "f", "女", "女生", "女性"}


def _utc_now(now: datetime | None) -> datetime:
    """Use naive UTC consistently; do not mix with local time."""
    if now is None:
        return datetime.now(timezone.utc).replace(tzinfo=None)
    if not isinstance(now, datetime):
        raise TypeError("now must be a datetime")
    if now.tzinfo is not None:
        return now.astimezone(timezone.utc).replace(tzinfo=None)
    return now


def _digest(code: str) -> str:
    return sha256(code.encode("ascii")).hexdigest()


def _claim_f02_sqlite_write_lock(session: Session) -> None:
    """Serialize F02 link/invite mutations against G01 SQLite unlink.

    An UPDATE matching zero rows promotes even an already-open SQLite
    transaction to a *writer* before any membership/status reads. Existing
    direct-service callers may have an outer transaction; unlike a second
    BEGIN IMMEDIATE, this also works in that case. It changes no user rows.
    A failed lock promotion must fail closed and the caller must roll back.
    Non-SQLite concurrency is unverified and deliberately unsupported.
    """
    if not isinstance(session, Session):
        raise TypeError("F02 requires a SQLAlchemy Session")
    if session.get_bind().dialect.name == "mysql":
        return require_f02_mysql_lock(session)
    if session.get_bind().dialect.name != "sqlite":
        raise RuntimeError("STOP: F02 non-SQLite lock protocol unverified")
    if session.in_nested_transaction():
        raise RuntimeError("F02 write lock must precede nested transactions")
    if session.new or session.dirty or session.deleted:
        raise RuntimeError("F02 write lock must precede ORM changes")
    session.connection().exec_driver_sql(
        "UPDATE users SET is_couple_linked=is_couple_linked WHERE 0"
    )
    # No stale pre-lock user or current membership may influence decisions.
    session.expire_all()


def _active_couple_exists(session: Session, user_id: UUID) -> bool:
    return session.scalar(select(Couple.couple_id).where(
        Couple.status.in_(("active", "paused")),
        or_(Couple.partner_a_id == user_id, Couple.partner_b_id == user_id),
    ).limit(1)) is not None


def _eligible(session: Session, user_id: UUID) -> User:
    user = session.get(User, user_id)
    if user is None:
        raise ValueError("用户不存在")
    current = session.get(CurrentCoupleMembership, user_id)
    if (user.is_couple_linked or current is not None
            or _active_couple_exists(session, user_id)):
        raise ValueError("该用户已绑定情侣")
    return user


def _partner_roles(inviter: User, invitee: User) -> tuple[UUID, UUID]:
    sex1 = (inviter.sex or "").strip().lower()
    sex2 = (invitee.sex or "").strip().lower()
    if sex1 in _MALE and sex2 in _FEMALE:
        return inviter.user_id, invitee.user_id
    if sex1 in _FEMALE and sex2 in _MALE:
        return invitee.user_id, inviter.user_id
    return inviter.user_id, invitee.user_id


def create_couple_invite(
    session: Session, *, inviter_user_id: UUID,
    ttl_minutes: int = 30, now: datetime | None = None,
) -> str:
    """Return a new *one-time* code, valid after caller commits transaction.

    Rotates (revokes) this user's pending codes, keeping the valid code single.
    To avoid races under load, the future production API should apply a
    per-user lock when issuing multiple invitations simultaneously.
    """
    if type(ttl_minutes) is not int or not (5 <= ttl_minutes <= 1440):
        raise ValueError("邀请码有效期应为 5–1440 分钟")
    current = _utc_now(now)
    _claim_f02_sqlite_write_lock(session)
    if session.get_bind().dialect.name == "mysql":
        require_f02_operation(session, "create", inviter_user_id)
    _eligible(session, inviter_user_id)

    session.execute(update(CoupleInvite).where(
        CoupleInvite.inviter_user_id == inviter_user_id,
        CoupleInvite.status == "pending",
    ).values(status="revoked"))

    for _ in range(5):
        code = "".join(secrets.choice(_ALPHABET) for _ in range(_CODE_LENGTH))
        digest = _digest(code)
        if session.scalar(select(CoupleInvite.invite_id).where(CoupleInvite.code_hash == digest)) is None:
            break
    else:
        raise RuntimeError("未能生成唯一邀请码，请重试")

    session.add(CoupleInvite(
        inviter_user_id=inviter_user_id, code_hash=digest,
        created_at=current, expires_at=current + timedelta(minutes=ttl_minutes),
        status="pending",
    ))
    session.flush()
    return code


def accept_couple_invite(
    session: Session, *, code: str, acceptor_user_id: UUID,
    now: datetime | None = None,
) -> Couple:
    """Use one invitation once; atomically claim both users in the transaction.

    A nested transaction protects the session against partially changed flags
    if acceptance fails. Under PostgreSQL, conditional UPDATEs also protect
    linked users against concurrent acceptance races.
    """
    current = _utc_now(now)
    if not isinstance(code, str) or len(code.strip()) != _CODE_LENGTH:
        raise ValueError("邀请码无效或不可使用")
    normalized = code.strip().upper()
    if any(c not in _ALPHABET for c in normalized):
        raise ValueError("邀请码无效或不可使用")

    _claim_f02_sqlite_write_lock(session)
    if session.get_bind().dialect.name == "mysql":
        require_f02_operation(session, "accept", acceptor_user_id)
    with session.begin_nested():
        invitation = session.scalar(select(CoupleInvite).where(
            CoupleInvite.code_hash == _digest(normalized)
        ))
        if (invitation is None or invitation.status != "pending"
                or invitation.expires_at <= current):
            raise ValueError("邀请码无效或已过期")
        if invitation.inviter_user_id == acceptor_user_id:
            raise ValueError("不能邀请自己成为情侣")
        if session.get_bind().dialect.name == "mysql":
            require_f02_invite_pair(
                session,
                invitation.inviter_user_id,
                acceptor_user_id,
            )

        inviter = _eligible(session, invitation.inviter_user_id)
        invitee = _eligible(session, acceptor_user_id)
        a_id, b_id = _partner_roles(inviter, invitee)

        # Only one winner for a given invitation, including concurrent calls.
        claimed_invite = session.execute(update(CoupleInvite).where(
            CoupleInvite.invite_id == invitation.invite_id,
            CoupleInvite.status == "pending",
            CoupleInvite.expires_at > current,
        ).values(
            status="accepted", accepted_by_user_id=acceptor_user_id, used_at=current,
        ))
        if claimed_invite.rowcount != 1:
            raise ValueError("邀请码已被使用或已过期")

        # Atomic claims prevent one user being in two active couples even
        # if two different codes are redeemed concurrently in PostgreSQL.
        for user_id in (a_id, b_id):
            changed = session.execute(update(User).where(
                User.user_id == user_id,
                User.is_couple_linked == False,  # noqa: E712
            ).values(is_couple_linked=True))
            if changed.rowcount != 1:
                raise ValueError("用户已经绑定情侣")

        couple = Couple(
            partner_a_id=a_id, partner_b_id=b_id,
            status="active", linked_date=current,
        )
        session.add(couple)
        session.flush()
        # F02 must provision both authoritative current-membership rows in
        # the SAME transaction as the invite CAS and both legacy flags.
        session.add_all((
            CurrentCoupleMembership(
                user_id=a_id, couple_id=couple.couple_id, side="A",
                created_at=current,
            ),
            CurrentCoupleMembership(
                user_id=b_id, couple_id=couple.couple_id, side="B",
                created_at=current,
            ),
        ))
        session.flush()
        # Close any other one-time invitations issued by EITHER new partner.
        # In particular, a previously unused invite must not become valid
        # again after this relationship ends. This is the same transaction.
        session.execute(update(CoupleInvite).where(
            CoupleInvite.inviter_user_id.in_((a_id, b_id)),
            CoupleInvite.status == "pending",
        ).values(status="revoked"))
    return couple


def revoke_couple_invite(
    session: Session, *, code: str, actor_user_id: UUID
) -> None:
    """Cancel a pending invitation; only its creator may cancel it."""
    if not isinstance(code, str):
        raise ValueError("邀请码格式错误")
    code = code.strip().upper()
    if len(code) != _CODE_LENGTH or any(c not in _ALPHABET for c in code):
        raise ValueError("邀请码格式错误")
    _claim_f02_sqlite_write_lock(session)
    if session.get_bind().dialect.name == "mysql":
        require_f02_operation(session, "revoke", actor_user_id)
    invitation = session.scalar(select(CoupleInvite).where(
        CoupleInvite.code_hash == _digest(code)
    ))
    if invitation is None:
        raise ValueError("邀请码不存在")
    if invitation.inviter_user_id != actor_user_id:
        raise PermissionError("仅邀请人可以撤销邀请码")
    if invitation.status != "pending":
        raise ValueError("该邀请码已经结束")
    invitation.status = "revoked"
    session.flush()
