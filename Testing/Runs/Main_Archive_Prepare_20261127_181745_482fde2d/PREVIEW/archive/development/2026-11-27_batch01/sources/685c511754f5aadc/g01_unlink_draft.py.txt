"""G01 HTTP *draft*; deliberately NOT imported or registered by app.main.

Scope: authenticated creation of a mutual unlink request only. Does not expose
accept/reject/cancel, direct safety exit, or change deployment migrations.

The API layer performs a fresh WeChat exchange outside the database transaction
and binds its result to the actor and current Bearer session *under* the same
SQLite G01 writer lock used by the unlink state machine. No user-selected actor
or couple ID is accepted from the request body.

This module MUST remain unregistered until 0009 migration, security and UX
reviews, live dual-account verification and production DB work are approved.
"""
import re
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import SecretStr
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user_id, require_bearer_token
from app.schemas.couple_unlink import UnlinkRequestCreate, UnlinkRequestResult
from app.services.couple_access import (
    G01MembershipConflict, G01RelationshipUnavailable,
    lock_g01_sqlite_transaction,
)
from app.services.couple_unlink import (
    G01Conflict, create_unlink_request, read_pending_unlink_request,
)
from app.services.g01_recent_auth import (
    exchange_g01_wechat_proof, require_g01_recent_auth,
)

# Unregistered by design. The production app must NOT include this router yet.
draft_router = APIRouter(prefix="/couples", tags=["g01-unlink-draft"])
_KEY_PATTERN = re.compile(r"\A[A-Za-z0-9_-]{16,128}\Z")
_OPERATION = "unlink_request_create"


class CreateUnlinkWithWechat(UnlinkRequestCreate):
    """One-request step-up proof; never serialize the secret into a response."""
    wechat_code: SecretStr


@draft_router.post(
    "/unlink/requests", response_model=UnlinkRequestResult, status_code=201,
)
def create_unlink_request_http_draft(
    payload: CreateUnlinkWithWechat,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: UUID = Depends(get_current_user_id),
    bearer_token: str = Depends(require_bearer_token),
    db: Session = Depends(get_db),
) -> UnlinkRequestResult:
    """Draft ONLY. A first request does not itself unlink the couple."""
    if idempotency_key is None or _KEY_PATTERN.fullmatch(idempotency_key) is None:
        raise HTTPException(status_code=400, detail="幂等键无效")

    # Network exchange must happen BEFORE acquiring the database writer lock.
    # wx.login code is exchanged once per actual HTTP call (not a reusable ticket).
    proof = exchange_g01_wechat_proof(
        code=payload.wechat_code.get_secret_value(), operation=_OPERATION,
    )
    try:
        with db.begin():
            lock_g01_sqlite_transaction(db)
            require_g01_recent_auth(
                db, actor=actor, bearer_token=bearer_token,
                proof=proof, operation=_OPERATION,
            )
            result = create_unlink_request(
                db, actor=actor,
                idempotency_key=idempotency_key, confirm=payload.confirm,
            )
            # Validate response BEFORE transaction commit. Failed serialisation
            # must not accidentally commit a half-finished request.
            if result.status != "pending" or result.request_id is None or result.expires_at is None:
                raise RuntimeError("STOP: unexpected unlink create service result")
            response = UnlinkRequestResult(
                request_id=result.request_id,
                status="pending",
                expires_at=result.expires_at,
                requester_is_me=True,
                can_respond=False,
            )
    except G01RelationshipUnavailable as exc:
        raise HTTPException(status_code=404, detail="当前情侣关系不存在") from exc
    except (G01Conflict, G01MembershipConflict) as exc:
        raise HTTPException(status_code=409, detail="解绑申请状态冲突") from exc
    except ValueError as exc:
        # Service validation errors are not permitted to echo an auth secret.
        raise HTTPException(status_code=400, detail="解绑申请参数无效") from exc
    return response


@draft_router.get(
    "/unlink/requests/pending", response_model=UnlinkRequestResult | None,
)
def get_pending_unlink_request_http_draft(
    actor: UUID = Depends(get_current_user_id),
    _bearer: str = Depends(require_bearer_token),
    db: Session = Depends(get_db),
) -> UnlinkRequestResult | None:
    """Current couple's pending request only. Still NOT registered in app.main.

    The authenticated Bearer resolves actor server-side. No client-supplied
    couple/request ID or fresh WeChat code is needed for this read. The current
    SQLite service contract requires a writer lock even for this lookup;
    replace only after independently reviewing a read-only concurrency model.

    A missing/expired request returns 200/null; an unlinked or inconsistent
    membership returns 404 without revealing historical request identifiers.
    """
    try:
        with db.begin():
            lock_g01_sqlite_transaction(db)
            pending = read_pending_unlink_request(db, actor=actor)
            if pending is None:
                return None
            if (pending.status != "pending" or pending.request_id is None
                    or pending.expires_at is None
                    or type(pending.requester_is_me) is not bool):
                raise RuntimeError("STOP: invalid G01 pending-read service result")
            return UnlinkRequestResult(
                request_id=pending.request_id,
                status="pending",
                expires_at=pending.expires_at,
                requester_is_me=pending.requester_is_me,
                can_respond=not pending.requester_is_me,
            )
    except (G01RelationshipUnavailable, G01MembershipConflict) as exc:
        raise HTTPException(status_code=404, detail="当前情侣关系不存在") from exc
