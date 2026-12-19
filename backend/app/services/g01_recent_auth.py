"""G01 operation-local WeChat reauthentication guard; NOT ROUTED.

The future sensitive G01 HTTP handler must:
  1. Require a currently authenticated bearer actor and a one-time wx.login code.
  2. Call exchange_g01_wechat_proof(code=..., operation=...) before opening a DB
     transaction. This revalidates the code with WeChat for *this* request.
  3. Inside a fresh ``with db.begin():`` transaction, FIRST acquire
     lock_g01_sqlite_transaction(db), then call require_g01_recent_auth(...) with
     the same actor, raw bearer token and operation, then G01 state-machine work.

Proof is ephemeral server-side data, not a client-issued reusable token. Never
log, persist or cache a WeChat code, proof, raw bearer or OpenID. A rejected
exchange never authorizes an operation. WeChat controls code validity and reuse;
no independent short-lived ticket or server-side replay store is introduced.

IMPORTANT: This helper does not expose an API, enable the disabled 0009
migration, implement MySQL locking, or mark G01 release-ready.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
from hmac import compare_digest
from time import monotonic
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuthSession, User
from app.services.couple_access import require_g01_sqlite_lock
from app.services.wechat_auth import exchange_wechat_code

# Provisional sandbox-only UX/security choice. Requires formal G01 approval.
# This time bounds exchange-success -> locked operation authorization.
_G01_PROOF_MAX_AGE_SECONDS = 120


def _proof_monotonic_now() -> float:
    """Elapsed-time source independent of system clock corrections."""
    return monotonic()


_OPERATIONS = frozenset({
    "unlink_request_create",
    "unlink_request_accept",
    "unlink_request_reject",
    "unlink_request_cancel",
    "unlink_safety_exit",
    "account_closure_target",
    "account_close",
})


@dataclass(frozen=True, slots=True)
class G01WechatProof:
    """Ephemeral internal value, produced by a fresh WeChat code exchange."""
    operation: str
    openid: str
    # Backwards-compatible default supports existing synthetic draft fixtures.
    # Real HTTP endpoints receive a fresh proof from exchange_g01_wechat_proof.
    issued_monotonic: float = field(default_factory=lambda: _proof_monotonic_now())


def _require_operation(operation: str) -> None:
    if not isinstance(operation, str) or operation not in _OPERATIONS:
        raise RuntimeError("STOP: unsupported G01 reauthentication operation")


def exchange_g01_wechat_proof(*, code: str, operation: str) -> G01WechatProof:
    """Perform fresh WeChat identity verification outside a DB transaction."""
    _require_operation(operation)
    if (type(code) is not str or not (1 <= len(code) <= 128)
            or any(character.isspace() for character in code)):
        raise HTTPException(status_code=422, detail="微信身份确认凭证格式无效")
    openid = exchange_wechat_code(code)
    if not isinstance(openid, str) or not openid:
        raise HTTPException(status_code=401, detail="微信身份确认失败")
    return G01WechatProof(operation=operation, openid=openid)


def require_g01_recent_auth(
    session: Session, *, actor: UUID, bearer_token: str,
    proof: G01WechatProof, operation: str,
) -> None:
    """Bind the new proof to the current, unrevoked actor session under lock.

    Must run inside the same G01 write transaction as the final mutation.
    Neither an old bearer nor an old/weaker wx.login exchange is sufficient.
    No additional DB writes are performed by this function.
    """
    _require_operation(operation)
    # Stage MySQL adapter: authorization must belong to the actor
    # holding this exact exclusive transaction, not merely either partner.
    dialect = session.get_bind().dialect.name

    if dialect == "sqlite":
        require_g01_sqlite_lock(session)

    elif dialect == "mysql":
        from app.services.g01_mysql_unlink_scope_stage_v1 import (
            current_couple_for_unlink_write,
        )
        from app.services.couple_access import G01RelationshipUnavailable

        try:
            current_couple_for_unlink_write(session, actor)
        except G01RelationshipUnavailable as exc:
            raise HTTPException(
                status_code=401,
                detail="登录身份无效",
            ) from exc

    else:
        raise RuntimeError(
            "STOP: unsupported G01 recent-auth database dialect"
        )

    if not isinstance(proof, G01WechatProof) or proof.operation != operation:
        raise HTTPException(status_code=403, detail="身份确认不适用于此操作")
    # Fail closed when a successful code exchange is no longer fresh at the
    # point of the locked mutation.  The proof is never client supplied.
    if type(proof.issued_monotonic) not in (int, float):
        raise HTTPException(status_code=401, detail="近期身份确认无效，请重新验证")
    age_seconds = _proof_monotonic_now() - proof.issued_monotonic
    if not (0 <= age_seconds <= _G01_PROOF_MAX_AGE_SECONDS):
        raise HTTPException(status_code=401, detail="近期身份确认已过期，请重新验证")
    if not isinstance(actor, UUID):
        raise HTTPException(status_code=401, detail="登录身份无效")
    if (type(bearer_token) is not str or len(bearer_token) != 43
            or any(not (c.isalnum() and c.isascii() or c in "-_") for c in bearer_token)):
        raise HTTPException(status_code=401, detail="登录凭证无效")

    digest = sha256(bearer_token.encode("ascii")).hexdigest()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    active = session.scalar(select(AuthSession.session_id).where(
        AuthSession.token_hash == digest,
        AuthSession.user_id == actor,
        AuthSession.revoked_at.is_(None),
        AuthSession.expires_at > now,
    ).with_for_update().limit(1))
    user = session.scalar(select(User).where(
        User.user_id == actor,
    ).execution_options(populate_existing=True))

    if (active is None or user is None or not user.wechat_openid
            or not compare_digest(user.wechat_openid.encode("utf-8"),
                                  proof.openid.encode("utf-8"))):
        raise HTTPException(status_code=401, detail="近期身份核验未通过")


def require_g01_terminal_replay_auth(
    session: Session, *, actor: UUID, bearer_token: str,
    proof: G01WechatProof, operation: str, locked_user: User,
) -> None:
    """Stage-only terminal proof; call under replay's locked actor row."""
    if (
        session.get_bind().dialect.name not in ("mysql", "sqlite")
        or not session.in_transaction()
        or not isinstance(actor, UUID)
        or not isinstance(locked_user, User)
        or locked_user.user_id != actor
    ):
        raise RuntimeError("STOP: locked terminal actor required")

    if session.get_bind().dialect.name == "sqlite":
        require_g01_sqlite_lock(session)

    if operation not in ("unlink_safety_exit", "unlink_request_accept"):
        raise RuntimeError("STOP: unsupported terminal proof operation")

    if not isinstance(proof, G01WechatProof) or proof.operation != operation:
        raise HTTPException(status_code=403, detail="身份确认不适用于此操作")

    if type(proof.issued_monotonic) not in (int, float):
        raise HTTPException(status_code=401, detail="近期身份确认无效")

    age = _proof_monotonic_now() - proof.issued_monotonic
    if not (0 <= age <= _G01_PROOF_MAX_AGE_SECONDS):
        raise HTTPException(status_code=401, detail="近期身份确认已过期")

    if (
        type(bearer_token) is not str
        or len(bearer_token) != 43
        or not bearer_token.isascii()
        or any(not (c.isalnum() or c in "-_") for c in bearer_token)
    ):
        raise HTTPException(status_code=401, detail="登录凭证无效")

    digest = sha256(bearer_token.encode("ascii")).hexdigest()
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    active = session.scalar(
        select(AuthSession.session_id).where(
            AuthSession.token_hash == digest,
            AuthSession.user_id == actor,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > now,
        ).with_for_update().limit(1)
    )

    if (
        active is None
        or not isinstance(locked_user.wechat_openid, str)
        or not isinstance(proof.openid, str)
        or not locked_user.wechat_openid
        or not compare_digest(
            locked_user.wechat_openid.encode("utf-8"),
            proof.openid.encode("utf-8"),
        )
    ):
        raise HTTPException(status_code=401, detail="近期身份核验未通过")