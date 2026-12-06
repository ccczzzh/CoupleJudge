"""G01 sensitive HTTP actions DRAFT — intentionally NOT registered in app.main.

Supports reply (accept/reject), cancel and one-person safety exit.  The WeChat
step-up exchange occurs before the SQLite writer transaction; the current Bearer
session, actor and exchanged identity are rechecked while holding its lock.
No direct user/couple IDs, WeChat session key, or historical shared data are
accepted or returned.  Do not route until 0009 migration and release gates pass.
"""
import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, SecretStr
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user_id, require_bearer_token
from app.models import Couple
from app.schemas.couple_unlink import UnlinkRespondInput, UnlinkSafetyExitInput
from app.services.couple_access import (
    G01MembershipConflict, G01RelationshipUnavailable,
    lock_g01_sqlite_transaction,
)
from app.services.couple_unlink import (
    G01Conflict, UnlinkServiceResult,
    cancel_unlink_request, respond_unlink_request, safety_exit,
)
from app.services.g01_recent_auth import (
    exchange_g01_wechat_proof, require_g01_recent_auth,
)

# This router MUST remain excluded from app.main and every deployed router.
actions_draft_router = APIRouter(prefix="/couples", tags=["g01-unlink-actions-draft"])
_KEY = re.compile(r"\A[A-Za-z0-9_-]{16,128}\Z")


class RespondWithWechat(UnlinkRespondInput):
    wechat_code: SecretStr


class CancelWithWechat(BaseModel):
    model_config = ConfigDict(extra="forbid")
    wechat_code: SecretStr


class SafetyExitWithWechat(UnlinkSafetyExitInput):
    wechat_code: SecretStr


class G01ActionResult(BaseModel):
    """Minimal terminal operation result; never grant shared-history access."""
    status: Literal["unlinked", "rejected", "cancelled"]
    request_id: UUID | None = None
    method: Literal["mutual", "safety"] | None = None
    unlinked_at: datetime | None = None
    replayed: bool = False


def _valid_key(key: str | None) -> str:
    if not isinstance(key, str) or _KEY.fullmatch(key) is None:
        raise HTTPException(status_code=400, detail="幂等键无效")
    return key


def _response(db: Session, result: UnlinkServiceResult, expected: str) -> G01ActionResult:
    """Serialize BEFORE commit; accept replay can return minimal end timestamp."""
    if result.status != expected:
        raise RuntimeError("STOP: unexpected G01 action result")
    if expected == "unlinked":
        couple = db.get(Couple, result.couple_id)
        if couple is None or couple.status != "unlinked" or couple.unlink_method != result.method:
            raise RuntimeError("STOP: inconsistent G01 terminal state")
        timestamp = result.unlinked_at or couple.unlinked_at
        if timestamp is None:
            raise RuntimeError("STOP: missing G01 terminal timestamp")
        return G01ActionResult(
            status="unlinked", request_id=result.request_id,
            method=result.method, unlinked_at=timestamp, replayed=result.replayed,
        )
    return G01ActionResult(
        status=expected, request_id=result.request_id, replayed=result.replayed,
    )


@actions_draft_router.post(
    "/unlink/requests/{request_id}/respond", response_model=G01ActionResult,
)
def respond_unlink_http_draft(
    request_id: UUID,
    payload: RespondWithWechat,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: UUID = Depends(get_current_user_id),
    bearer_token: str = Depends(require_bearer_token),
    db: Session = Depends(get_db),
) -> G01ActionResult:
    key = _valid_key(idempotency_key)
    op = "unlink_request_accept" if payload.action == "accept" else "unlink_request_reject"
    proof = exchange_g01_wechat_proof(code=payload.wechat_code.get_secret_value(), operation=op)
    try:
        with db.begin():
            lock_g01_sqlite_transaction(db)
            require_g01_recent_auth(db, actor=actor, bearer_token=bearer_token, proof=proof, operation=op)
            result = respond_unlink_request(
                db, actor=actor, request_id=request_id, action=payload.action,
                confirm=payload.confirm, idempotency_key=key,
            )
            response = _response(db, result, "unlinked" if payload.action == "accept" else "rejected")
    except G01RelationshipUnavailable as exc:
        raise HTTPException(status_code=404, detail="解绑申请不存在") from exc
    except (G01Conflict, G01MembershipConflict) as exc:
        raise HTTPException(status_code=409, detail="解绑申请状态冲突") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="解绑申请参数无效") from exc
    return response


@actions_draft_router.post(
    "/unlink/requests/{request_id}/cancel", response_model=G01ActionResult,
)
def cancel_unlink_http_draft(
    request_id: UUID,
    payload: CancelWithWechat,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: UUID = Depends(get_current_user_id),
    bearer_token: str = Depends(require_bearer_token),
    db: Session = Depends(get_db),
) -> G01ActionResult:
    key = _valid_key(idempotency_key)
    op = "unlink_request_cancel"
    proof = exchange_g01_wechat_proof(code=payload.wechat_code.get_secret_value(), operation=op)
    try:
        with db.begin():
            lock_g01_sqlite_transaction(db)
            require_g01_recent_auth(db, actor=actor, bearer_token=bearer_token, proof=proof, operation=op)
            result = cancel_unlink_request(db, actor=actor, request_id=request_id, idempotency_key=key)
            response = _response(db, result, "cancelled")
    except G01RelationshipUnavailable as exc:
        raise HTTPException(status_code=404, detail="解绑申请不存在") from exc
    except (G01Conflict, G01MembershipConflict) as exc:
        raise HTTPException(status_code=409, detail="解绑申请状态冲突") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="解绑申请参数无效") from exc
    return response


@actions_draft_router.post(
    "/unlink/safety-exit", response_model=G01ActionResult,
)
def safety_exit_http_draft(
    payload: SafetyExitWithWechat,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: UUID = Depends(get_current_user_id),
    bearer_token: str = Depends(require_bearer_token),
    db: Session = Depends(get_db),
) -> G01ActionResult:
    key = _valid_key(idempotency_key)
    op = "unlink_safety_exit"
    proof = exchange_g01_wechat_proof(code=payload.wechat_code.get_secret_value(), operation=op)
    try:
        with db.begin():
            lock_g01_sqlite_transaction(db)
            require_g01_recent_auth(db, actor=actor, bearer_token=bearer_token, proof=proof, operation=op)
            result = safety_exit(db, actor=actor, idempotency_key=key, confirm=payload.confirm)
            response = _response(db, result, "unlinked")
    except G01RelationshipUnavailable as exc:
        raise HTTPException(status_code=404, detail="当前情侣关系不存在") from exc
    except (G01Conflict, G01MembershipConflict) as exc:
        raise HTTPException(status_code=409, detail="解绑状态冲突") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="解绑参数无效") from exc
    return response
