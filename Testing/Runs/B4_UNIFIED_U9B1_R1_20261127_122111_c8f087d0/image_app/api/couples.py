"""Authenticated couple endpoints (auth provider implemented next step)."""
from uuid import UUID
from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import sha256

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user_id
from app.models import Couple, CoupleInvite
from app.schemas.couples import CoupleResult, InviteCode, InviteCreate, InviteResult
from app.services.couple_access import G01MembershipConflict, G01RelationshipUnavailable
from app.services.g01_mysql_f02_stage_v1 import (
    mysql_f02_single_user_scope, mysql_f02_accept_scope,
)
from app.services.couple_linking import (
    accept_couple_invite, create_couple_invite, revoke_couple_invite,
)

router = APIRouter(prefix="/couples", tags=["couples"])
invite_auth_check = ContextVar("invite_auth_check", default=None)
def _check_invite_actor(db,actor):
    check=invite_auth_check.get()
    if check is None:raise RuntimeError("Missing guarded invite authorization")
    check(db,actor)


@contextmanager
def _invite_scope(db, actor, mode, code=None):
    dialect = db.get_bind().dialect.name
    if dialect == "sqlite":
        with db.begin():
            yield
        return
    if dialect != "mysql":
        raise RuntimeError("STOP: unsupported F02 dialect")
    if mode != "accept":
        with mysql_f02_single_user_scope(db, actor, mode):
            yield
        return
    # Discovery is only a hint, never authorization. The scalar lookup
    # has no ORM identity-map objects and completes before pair locking.
    normalized = code.strip().upper()
    if len(normalized) != 12 or any(c not in "ABCDEFGHJKLMNPQRSTUVWXYZ23456789" for c in normalized):
        raise ValueError("邀请码无效或不可使用")
    with db.begin():
        inviter = db.scalar(select(CoupleInvite.inviter_user_id).where(
            CoupleInvite.code_hash == sha256(normalized.encode("ascii")).hexdigest()))
    if inviter is None:
        raise ValueError("邀请码无效或已过期")
    with mysql_f02_accept_scope(db, inviter, actor):
        yield



def _result(couple: Couple) -> CoupleResult:
    return CoupleResult(
        couple_id=couple.couple_id, partner_a_id=couple.partner_a_id,
        partner_b_id=couple.partner_b_id, status=couple.status,
    )


def create_invite(
    payload: InviteCreate,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        with _invite_scope(db, actor, "create"):
            _check_invite_actor(db,actor)
            code = create_couple_invite(db, inviter_user_id=actor, ttl_minutes=payload.ttl_minutes)
        return InviteResult(code=code, expires_in_minutes=payload.ttl_minutes)
    except (G01MembershipConflict, G01RelationshipUnavailable) as exc:
        raise HTTPException(status_code=400, detail="邀请码或情侣状态不可用") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def accept_invite(
    payload: InviteCode,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        with _invite_scope(db, actor, "accept", payload.code):
            _check_invite_actor(db,actor)
            couple = accept_couple_invite(db, code=payload.code, acceptor_user_id=actor)
            result = _result(couple)
        return result
    except (G01MembershipConflict, G01RelationshipUnavailable) as exc:
        raise HTTPException(status_code=400, detail="邀请码或情侣状态不可用") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def revoke_invite(
    payload: InviteCode,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        with _invite_scope(db, actor, "revoke"):
            _check_invite_actor(db,actor)
            revoke_couple_invite(db, code=payload.code, actor_user_id=actor)
        return None
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except (G01MembershipConflict, G01RelationshipUnavailable) as exc:
        raise HTTPException(status_code=400, detail="邀请码或情侣状态不可用") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

