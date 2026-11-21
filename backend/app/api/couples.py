"""Authenticated couple endpoints (auth provider implemented next step)."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user_id
from app.models import Couple
from app.schemas.couples import CoupleResult, InviteCode, InviteCreate, InviteResult
from app.services.couple_access import (
    G01MembershipConflict, G01RelationshipUnavailable,
    current_couple_for_read, lock_g01_sqlite_transaction,
)
from app.services.couple_linking import (
    accept_couple_invite, create_couple_invite, revoke_couple_invite,
)

router = APIRouter(prefix="/couples", tags=["couples"])


def _result(couple: Couple) -> CoupleResult:
    return CoupleResult(
        couple_id=couple.couple_id, partner_a_id=couple.partner_a_id,
        partner_b_id=couple.partner_b_id, status=couple.status,
    )


@router.post("/invites", response_model=InviteResult, status_code=201)
def create_invite(
    payload: InviteCreate,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        with db.begin():
            lock_g01_sqlite_transaction(db)
            code = create_couple_invite(db, inviter_user_id=actor, ttl_minutes=payload.ttl_minutes)
        return InviteResult(code=code, expires_in_minutes=payload.ttl_minutes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/invites/accept", response_model=CoupleResult)
def accept_invite(
    payload: InviteCode,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        with db.begin():
            lock_g01_sqlite_transaction(db)
            couple = accept_couple_invite(db, code=payload.code, acceptor_user_id=actor)
            result = _result(couple)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/invites/revoke", status_code=204)
def revoke_invite(
    payload: InviteCode,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        with db.begin():
            lock_g01_sqlite_transaction(db)
            revoke_couple_invite(db, code=payload.code, actor_user_id=actor)
        return None
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/me", response_model=CoupleResult)
def my_couple(
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        current = current_couple_for_read(db, actor)
    except (G01MembershipConflict, G01RelationshipUnavailable) as exc:
        raise HTTPException(status_code=404, detail="没有已绑定的情侣关系") from exc
    if current.status != "active":
        raise HTTPException(status_code=404, detail="没有已绑定的情侣关系")
    couple = db.get(Couple, current.couple_id)
    if couple is None:
        raise HTTPException(status_code=404, detail="没有已绑定的情侣关系")
    return _result(couple)
