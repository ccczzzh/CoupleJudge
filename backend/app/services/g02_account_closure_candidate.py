"""G02 account closure candidate. Requires reviewed schema and runtime gates.

Fresh provider proof identifies the owner without a normal login or age
declaration. No personal content, bearer, raw proof or partner data is returned.
Closing an account revokes access; G04/G05 separately govern data erasure.
"""
from datetime import datetime, timezone
from hmac import compare_digest
from secrets import token_urlsafe

from fastapi import HTTPException
from sqlalchemy import or_, select, update

from app.models import AuthSession, Couple, CoupleInvite, CurrentCoupleMembership, User
from app.schemas.auth import AccountClosureResult, AccountClosureTarget
from app.services import g01_recent_auth as recent
from app.services.couple_access import G01RelationshipUnavailable, lock_g01_sqlite_transaction
from app.services.couple_unlink import safety_exit
from app.services.g01_mysql_unlink_scope_stage_v1 import mysql_unlink_write_scope


def _unavailable():
    return HTTPException(status_code=404, detail="账户不可用")


def _fresh_proof(proof, operation):
    if (not isinstance(proof, recent.G01WechatProof)
            or proof.operation != operation
            or type(proof.issued_monotonic) not in (int, float)
            or not 0 <= recent._proof_monotonic_now() - proof.issued_monotonic
                       <= recent._G01_PROOF_MAX_AGE_SECONDS):
        raise HTTPException(status_code=401, detail="身份确认无效")


def require_account_identity(user, proof, operation):
    """Reusable owner-only proof check, not a normal business session."""
    _fresh_proof(proof, operation)
    if user is None:
        raise _unavailable()
    if user.closed_wechat_openid is not None:
        if user.closed_at is None or user.wechat_openid is not None:
            raise HTTPException(status_code=409, detail="账户状态异常")
        identity = user.closed_wechat_openid
    else:
        identity = user.wechat_openid
    if (not isinstance(identity, str) or not identity
            or not isinstance(proof.openid, str)
            or not compare_digest(identity.encode("utf-8"), proof.openid.encode("utf-8"))):
        raise _unavailable()


def closure_target(payload, db):
    proof = recent.exchange_g01_wechat_proof(
        code=payload.code, operation="account_closure_target")
    with db.begin():
        user = db.scalar(select(User).where(User.wechat_openid == proof.openid))
        require_account_identity(user, proof, "account_closure_target")
        result = AccountClosureTarget(user_id=user.user_id,
            status="closed" if user.closed_at is not None else "active")
    return result


def _close_locked(db, target, proof, paired, *, receipt_only=False):
    user = db.scalar(select(User).where(User.user_id == target)
                     .with_for_update().execution_options(populate_existing=True))
    require_account_identity(user, proof, "account_close")
    membership = db.get(CurrentCoupleMembership, target)
    if (membership is not None) != paired:
        raise HTTPException(status_code=409, detail="关系状态已变化，请重新核验")
    if not paired:
        conflicting = db.scalar(select(Couple.couple_id).where(
            Couple.status.in_(("active", "paused")),
            or_(Couple.partner_a_id == target, Couple.partner_b_id == target)).limit(1))
        if user.is_couple_linked is not False or conflicting is not None:
            raise HTTPException(status_code=409, detail="账户关系状态异常")
    if user.closed_at is not None:
        # The target UUID binds a retry to the old account even after a new
        # registration. Do not touch a replacement account or issue a session.
        if paired:
            raise HTTPException(status_code=409, detail="账户状态异常")
        if db.scalar(select(AuthSession.session_id).where(
                AuthSession.user_id == target, AuthSession.revoked_at.is_(None)).limit(1)) is not None:
            raise HTTPException(status_code=409, detail="账户会话状态异常")
        return AccountClosureResult(user_id=target)
    if receipt_only:
        raise HTTPException(status_code=409, detail="关系状态已变化，请重新核验")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if paired:
        # Same transaction: reuse existing unilateral unlink, including pending
        # request supersession, audit event and current-membership revocation.
        # A fresh internal key is sufficient: closed_at is the G02 replay gate.
        result = safety_exit(db, actor=target, idempotency_key=token_urlsafe(32),
                             confirm=True, now=now)
        if result.status != "unlinked" or result.replayed:
            raise RuntimeError("STOP: inconsistent closure unlink result")
    db.execute(update(CoupleInvite).where(
        CoupleInvite.inviter_user_id == target, CoupleInvite.status == "pending"
    ).values(status="revoked"))
    db.execute(update(AuthSession).where(
        AuthSession.user_id == target, AuthSession.revoked_at.is_(None)
    ).values(revoked_at=now))
    user.closed_at = now
    db.flush()
    return AccountClosureResult(user_id=target)


def close_account(payload, db):
    """Verified, explicit target; no age assertion and no normal session."""
    if payload.confirm is not True:
        raise HTTPException(status_code=422, detail="需要确认注销")
    target = payload.target_user_id
    proof = recent.exchange_g01_wechat_proof(code=payload.code, operation="account_close")
    dialect = db.get_bind().dialect.name
    if dialect == "sqlite":
        with db.begin():
            lock_g01_sqlite_transaction(db)
            paired = db.get(CurrentCoupleMembership, target) is not None
            return _close_locked(db, target, proof, paired)
    if dialect != "mysql":
        raise HTTPException(status_code=503, detail="账户操作暂不可用")

    # Discovery is only a hint. Do not lock an unrelated account on the basis
    # of a client UUID, and revalidate proof/ownership inside the final lock.
    with db.begin():
        user = db.get(User, target)
        require_account_identity(user, proof, "account_close")
        paired = db.scalar(select(CurrentCoupleMembership.user_id).where(
            CurrentCoupleMembership.user_id == target)) is not None
    db.expunge_all()
    if paired:
        # Same sorted user/pair lock order as existing relationship writes.
        entered = False
        try:
            with mysql_unlink_write_scope(db, target):
                entered = True
                return _close_locked(db, target, proof, True)
        except G01RelationshipUnavailable:
            if entered:
                raise
            # Scope entry rolled back. Re-lock only the original target in a
            # fresh transaction; never close an active account on this path.
            db.expunge_all()
    with db.begin():
        if db.connection().get_isolation_level().upper() != "READ COMMITTED":
            raise HTTPException(status_code=503, detail="账户操作暂不可用")
        return _close_locked(db, target, proof, False, receipt_only=paired)
