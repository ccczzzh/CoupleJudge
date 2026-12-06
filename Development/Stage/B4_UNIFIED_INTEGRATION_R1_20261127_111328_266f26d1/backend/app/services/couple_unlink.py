"""G01 unlink state machine — SQLite-only, NOT YET ROUTED OR DEPLOYABLE.

All public functions require a caller-owned explicit ``Session.begin()`` and
must be followed by commit/rollback of that transaction. The first statement
in every caller transaction must be ``lock_g01_sqlite_transaction(session)``.
The verified actor ID must be resolved from an authenticated server session.
Sensitive actions additionally require future verified recent-auth at the API
boundary; this module must NEVER be exposed as an unauthenticated endpoint.

DO NOT activate until 0009 migration, F02 binding and ALL decision writes use
compatible locking, HTTP security/IDOR tests pass, and MySQL has its own plan.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import re
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models import (
    Couple, CoupleInvite, CoupleLifecycleEvent, CoupleOperationIdempotency,
    CoupleUnlinkRequest, CurrentCoupleMembership, User,
)
from app.services.couple_access import (
    G01MembershipConflict, G01RelationshipUnavailable,
)
from app.services.g01_mysql_unlink_scope_stage_v1 import (
    current_couple_for_unlink_write as current_couple_for_write,
    require_g01_unlink_write_lock as require_g01_sqlite_lock,
)

TTL = timedelta(hours=72)
_KEY_PATTERN = re.compile(r"\A[A-Za-z0-9_-]{16,128}\Z")


class G01Conflict(ValueError):
    """G01 request conflict, invalid state or idempotency-key reuse."""


@dataclass(frozen=True)
class UnlinkServiceResult:
    status: str
    couple_id: UUID
    request_id: UUID | None = None
    expires_at: datetime | None = None
    unlinked_at: datetime | None = None
    method: str | None = None
    replayed: bool = False
    requester_is_me: bool | None = None  # Populated only by the authenticated pending reader.


def _utc(now: datetime | None) -> datetime:
    if now is None:
        return datetime.now(timezone.utc).replace(tzinfo=None)
    if not isinstance(now, datetime):
        raise TypeError("now must be a datetime")
    if now.tzinfo is not None:
        return now.astimezone(timezone.utc).replace(tzinfo=None)
    return now


def _require_uuid(value: UUID, label: str) -> UUID:
    if not isinstance(value, UUID):
        raise TypeError(f"{label} must be server-validated UUID")
    return value


def _key_digest(key: str) -> str:
    if not isinstance(key, str) or _KEY_PATTERN.fullmatch(key) is None:
        raise ValueError("幂等键必须是16–128位随机URL安全字符")
    return sha256(key.encode("ascii")).hexdigest()


def _payload_digest(operation: str, payload: str) -> str:
    return sha256(f"G01/v1:{operation}:{payload}".encode("utf-8")).hexdigest()


def _authenticated_replay(
    session: Session, *, actor: UUID, operation: str,
    key_digest: str, payload_digest: str, current_couple_id: UUID | None,
) -> CoupleOperationIdempotency | None:
    """Find replay without granting former shared-data access.

    Exact same key scoped to a new couple is a conflict, not a second action.
    Searching own ledger needs the SQLite writer lock and only returns its
    minimal recorded operation result after verifying historical membership.
    """
    require_g01_sqlite_lock(session)
    rows = session.scalars(select(CoupleOperationIdempotency).where(
        CoupleOperationIdempotency.actor_user_id == actor,
        CoupleOperationIdempotency.operation == operation,
        CoupleOperationIdempotency.key_digest == key_digest,
    )).all()
    if not rows:
        return None
    if len(rows) != 1:
        raise G01Conflict("幂等键对应多条历史操作")
    row = rows[0]
    couple = session.get(Couple, row.couple_id)
    if (couple is None or actor not in (couple.partner_a_id, couple.partner_b_id)):
        raise G01MembershipConflict("历史幂等记录归属不一致")
    if current_couple_id is not None and row.couple_id != current_couple_id:
        raise G01Conflict("不能在另一段关系中复用历史幂等键")
    if current_couple_id is None and couple.status != "unlinked":
        raise G01MembershipConflict("历史幂等记录与关系状态不一致")
    if row.payload_digest != payload_digest:
        raise G01Conflict("相同幂等键对应不同请求")
    return row


def _record_operation(
    session: Session, *, couple_id: UUID, actor: UUID,
    operation: str, key_digest: str, payload_digest: str,
    result_status: str, request_id: UUID | None, now: datetime,
) -> None:
    session.add(CoupleOperationIdempotency(
        couple_id=couple_id, actor_user_id=actor, operation=operation,
        key_digest=key_digest, payload_digest=payload_digest,
        result_status=result_status, result_request_id=request_id,
        created_at=now,
    ))
    session.flush()


def _event(
    session: Session, *, couple_id: UUID, actor: UUID,
    event_type: str, at: datetime, request_id: UUID | None = None,
) -> None:
    session.add(CoupleLifecycleEvent(
        couple_id=couple_id, actor_user_id=actor, event_type=event_type,
        occurred_at=at, request_id=request_id,
    ))
    session.flush()


def _current_or_absent(session: Session, actor: UUID):
    """Read current membership, but never look up unrelated relationships."""
    require_g01_sqlite_lock(session)
    row = session.get(CurrentCoupleMembership, actor)
    if row is None:
        return None
    return current_couple_for_write(session, actor)


def _pending(session: Session, couple_id: UUID) -> CoupleUnlinkRequest | None:
    return session.scalar(select(CoupleUnlinkRequest).where(
        CoupleUnlinkRequest.couple_id == couple_id,
        CoupleUnlinkRequest.status == "pending",
    ))


def _verify_pending_members(session: Session, *, ctx, row: CoupleUnlinkRequest) -> None:
    if {row.requester_user_id, row.responder_user_id} != {
        ctx.partner_a_id, ctx.partner_b_id,
    }:
        raise G01MembershipConflict("解绑申请成员归属错误")


def _expire_pending(session: Session, *, ctx, actor: UUID,
                    now: datetime) -> None:
    row = _pending(session, ctx.couple_id)
    if row is None:
        return
    _verify_pending_members(session, ctx=ctx, row=row)
    if now < row.expires_at:
        return
    changed = session.execute(update(CoupleUnlinkRequest).where(
        CoupleUnlinkRequest.request_id == row.request_id,
        CoupleUnlinkRequest.status == "pending",
        CoupleUnlinkRequest.version == row.version,
    ).values(status="expired", pending_slot=None,
             responded_at=now, version=row.version + 1))
    if changed.rowcount != 1:
        raise G01Conflict("过期申请状态发生变化")
    _event(session, couple_id=ctx.couple_id, actor=actor,
           event_type="unlink_expired", at=now, request_id=row.request_id)


def create_unlink_request(session: Session, *, actor: UUID,
                          idempotency_key: str, confirm: bool,
                          now: datetime | None = None) -> UnlinkServiceResult:
    require_g01_sqlite_lock(session)
    _require_uuid(actor, "actor")
    if confirm is not True:
        raise ValueError("需要明确确认正常解绑申请")
    at = _utc(now)
    key = _key_digest(idempotency_key)
    payload = _payload_digest("create_request", "confirm=true")
    ctx = _current_or_absent(session, actor)
    replay = _authenticated_replay(session, actor=actor, operation="create_request",
        key_digest=key, payload_digest=payload,
        current_couple_id=ctx.couple_id if ctx else None)
    if replay is not None:
        request = session.get(CoupleUnlinkRequest, replay.result_request_id)
        if request is None or request.couple_id != replay.couple_id:
            raise G01MembershipConflict("幂等申请记录损坏")
        return UnlinkServiceResult(status=replay.result_status,
            couple_id=replay.couple_id, request_id=request.request_id,
            expires_at=request.expires_at, replayed=True)
    if ctx is None:
        raise G01RelationshipUnavailable("没有当前情侣关系")
    _expire_pending(session, ctx=ctx, actor=actor, now=at)
    if _pending(session, ctx.couple_id) is not None:
        raise G01Conflict("已有待确认的解绑申请")
    responder = ctx.partner_b_id if actor == ctx.partner_a_id else ctx.partner_a_id
    request = CoupleUnlinkRequest(
        couple_id=ctx.couple_id, requester_user_id=actor,
        responder_user_id=responder, status="pending", pending_slot=1,
        created_at=at, expires_at=at + TTL, version=0,
    )
    session.add(request)
    session.flush()
    _event(session, couple_id=ctx.couple_id, actor=actor,
           event_type="unlink_requested", at=at, request_id=request.request_id)
    _record_operation(session, couple_id=ctx.couple_id, actor=actor,
        operation="create_request", key_digest=key, payload_digest=payload,
        result_status="pending", request_id=request.request_id, now=at)
    return UnlinkServiceResult(status="pending", couple_id=ctx.couple_id,
        request_id=request.request_id, expires_at=request.expires_at)


def read_pending_unlink_request(session: Session, *, actor: UUID,
                               now: datetime | None = None) -> UnlinkServiceResult | None:
    require_g01_sqlite_lock(session)
    _require_uuid(actor, "actor")
    at = _utc(now)
    ctx = current_couple_for_write(session, actor)
    row = _pending(session, ctx.couple_id)
    if row is None or row.expires_at <= at:
        return None
    _verify_pending_members(session, ctx=ctx, row=row)
    return UnlinkServiceResult(status="pending", couple_id=ctx.couple_id,
        request_id=row.request_id, expires_at=row.expires_at,
        requester_is_me=(row.requester_user_id == actor))


def _finish_request(session: Session, *, row: CoupleUnlinkRequest,
                    status: str, at: datetime) -> None:
    changed = session.execute(update(CoupleUnlinkRequest).where(
        CoupleUnlinkRequest.request_id == row.request_id,
        CoupleUnlinkRequest.status == "pending",
        CoupleUnlinkRequest.version == row.version,
    ).values(status=status, pending_slot=None, responded_at=at,
             version=row.version + 1))
    if changed.rowcount != 1:
        raise G01Conflict("解绑申请状态已变化")


def _finalize_unlink(session: Session, *, ctx, actor: UUID,
                     method: str, at: datetime) -> None:
    """All changes are atomic within caller's already-locked transaction."""
    require_g01_sqlite_lock(session)
    changed = session.execute(update(Couple).where(
        Couple.couple_id == ctx.couple_id,
        Couple.status == ctx.status,
        Couple.version == ctx.version,
        Couple.status.in_(("active", "paused")),
    ).values(status="unlinked", unlinked_at=at,
             unlink_method=method, version=ctx.version + 1))
    if changed.rowcount != 1:
        raise G01Conflict("情侣关系版本已变化")
    removed = session.execute(delete(CurrentCoupleMembership).where(
        CurrentCoupleMembership.couple_id == ctx.couple_id,
        CurrentCoupleMembership.user_id.in_((ctx.partner_a_id, ctx.partner_b_id)),
    ))
    if removed.rowcount != 2:
        raise G01MembershipConflict("解除当前成员归属失败")
    cleared = session.execute(update(User).where(
        User.user_id.in_((ctx.partner_a_id, ctx.partner_b_id)),
        User.is_couple_linked.is_(True),
    ).values(is_couple_linked=False))
    if cleared.rowcount != 2:
        raise G01MembershipConflict("解除旧绑定标志失败")
    # Revoke pre-existing pending invite codes, including legacy codes issued
    # before a binding that predated this safeguard. Keep it atomic with unlink.
    session.execute(update(CoupleInvite).where(
        CoupleInvite.inviter_user_id.in_((ctx.partner_a_id, ctx.partner_b_id)),
        CoupleInvite.status == "pending",
    ).values(status="revoked"))
    _event(session, couple_id=ctx.couple_id, actor=actor,
           event_type="unlink_accepted" if method == "mutual" else "safety_exit", at=at)


def respond_unlink_request(session: Session, *, actor: UUID, request_id: UUID,
                           action: str, confirm: bool | None,
                           idempotency_key: str,
                           now: datetime | None = None) -> UnlinkServiceResult:
    require_g01_sqlite_lock(session)
    _require_uuid(actor, "actor")
    _require_uuid(request_id, "request_id")
    if action not in ("accept", "reject") or type(action) is not str:
        raise ValueError("无效的解绑回应")
    if action == "accept" and confirm is not True:
        raise ValueError("接受解绑必须二次确认")
    at = _utc(now)
    key = _key_digest(idempotency_key)
    payload = _payload_digest("respond", f"{request_id}:{action}:confirmed={confirm is True}")
    ctx = _current_or_absent(session, actor)
    replay = _authenticated_replay(session, actor=actor, operation="respond",
        key_digest=key, payload_digest=payload,
        current_couple_id=ctx.couple_id if ctx else None)
    if replay is not None:
        if replay.result_request_id != request_id:
            raise G01Conflict("幂等请求ID冲突")
        return UnlinkServiceResult(status=replay.result_status,
            couple_id=replay.couple_id, request_id=request_id, replayed=True,
            method="mutual" if replay.result_status == "unlinked" else None)
    if ctx is None:
        raise G01RelationshipUnavailable("没有当前情侣关系")
    request = session.get(CoupleUnlinkRequest, request_id)
    if request is None or request.couple_id != ctx.couple_id:
        raise G01RelationshipUnavailable("解绑申请不存在")
    _verify_pending_members(session, ctx=ctx, row=request)
    if request.responder_user_id != actor:
        raise G01RelationshipUnavailable("解绑申请不存在")
    if request.status != "pending":
        raise G01Conflict("解绑申请已结束")
    if at >= request.expires_at:
        raise G01Conflict("解绑申请已过期")
    status = "accepted" if action == "accept" else "rejected"
    _finish_request(session, row=request, status=status, at=at)
    if action == "accept":
        _finalize_unlink(session, ctx=ctx, actor=actor, method="mutual", at=at)
    else:
        _event(session, couple_id=ctx.couple_id, actor=actor,
               event_type="unlink_rejected", at=at, request_id=request_id)
    result_status = "unlinked" if action == "accept" else "rejected"
    _record_operation(session, couple_id=ctx.couple_id, actor=actor,
        operation="respond", key_digest=key, payload_digest=payload,
        result_status=result_status, request_id=request_id, now=at)
    return UnlinkServiceResult(status=result_status, couple_id=ctx.couple_id,
        request_id=request_id, unlinked_at=at if action == "accept" else None,
        method="mutual" if action == "accept" else None)


def cancel_unlink_request(session: Session, *, actor: UUID, request_id: UUID,
                          idempotency_key: str,
                          now: datetime | None = None) -> UnlinkServiceResult:
    require_g01_sqlite_lock(session)
    _require_uuid(actor, "actor")
    _require_uuid(request_id, "request_id")
    at = _utc(now)
    key = _key_digest(idempotency_key)
    payload = _payload_digest("cancel", str(request_id))
    ctx = _current_or_absent(session, actor)
    replay = _authenticated_replay(session, actor=actor, operation="cancel",
        key_digest=key, payload_digest=payload,
        current_couple_id=ctx.couple_id if ctx else None)
    if replay is not None:
        if replay.result_request_id != request_id:
            raise G01Conflict("幂等请求ID冲突")
        return UnlinkServiceResult(status=replay.result_status,
            couple_id=replay.couple_id, request_id=request_id, replayed=True)
    if ctx is None:
        raise G01RelationshipUnavailable("没有当前情侣关系")
    request = session.get(CoupleUnlinkRequest, request_id)
    if request is None or request.couple_id != ctx.couple_id:
        raise G01RelationshipUnavailable("解绑申请不存在")
    _verify_pending_members(session, ctx=ctx, row=request)
    if request.requester_user_id != actor:
        raise G01RelationshipUnavailable("解绑申请不存在")
    if request.status != "pending":
        raise G01Conflict("解绑申请已结束")
    if at >= request.expires_at:
        raise G01Conflict("解绑申请已过期")
    _finish_request(session, row=request, status="cancelled", at=at)
    _event(session, couple_id=ctx.couple_id, actor=actor,
           event_type="unlink_cancelled", at=at, request_id=request_id)
    _record_operation(session, couple_id=ctx.couple_id, actor=actor,
        operation="cancel", key_digest=key, payload_digest=payload,
        result_status="cancelled", request_id=request_id, now=at)
    return UnlinkServiceResult(status="cancelled", couple_id=ctx.couple_id,
        request_id=request_id)


def safety_exit(session: Session, *, actor: UUID, idempotency_key: str,
                confirm: bool, now: datetime | None = None) -> UnlinkServiceResult:
    require_g01_sqlite_lock(session)
    _require_uuid(actor, "actor")
    if confirm is not True:
        raise ValueError("安全退出必须二次确认")
    at = _utc(now)
    key = _key_digest(idempotency_key)
    payload = _payload_digest("safety_exit", "confirm=true")
    ctx = _current_or_absent(session, actor)
    replay = _authenticated_replay(session, actor=actor, operation="safety_exit",
        key_digest=key, payload_digest=payload,
        current_couple_id=ctx.couple_id if ctx else None)
    if replay is not None:
        couple = session.get(Couple, replay.couple_id)
        if couple is None or couple.status != "unlinked":
            raise G01MembershipConflict("安全退出幂等记录与终态不一致")
        return UnlinkServiceResult(status=replay.result_status,
            couple_id=replay.couple_id, unlinked_at=couple.unlinked_at,
            method="safety", replayed=True)
    if ctx is None:
        raise G01RelationshipUnavailable("没有当前情侣关系")
    request = _pending(session, ctx.couple_id)
    if request is not None:
        _verify_pending_members(session, ctx=ctx, row=request)
        _finish_request(session, row=request, status="superseded", at=at)
        _event(session, couple_id=ctx.couple_id, actor=actor,
               event_type="unlink_superseded", at=at, request_id=request.request_id)
    _finalize_unlink(session, ctx=ctx, actor=actor, method="safety", at=at)
    _record_operation(session, couple_id=ctx.couple_id, actor=actor,
        operation="safety_exit", key_digest=key, payload_digest=payload,
        result_status="unlinked", request_id=None, now=at)
    return UnlinkServiceResult(status="unlinked", couple_id=ctx.couple_id,
        unlinked_at=at, method="safety")
