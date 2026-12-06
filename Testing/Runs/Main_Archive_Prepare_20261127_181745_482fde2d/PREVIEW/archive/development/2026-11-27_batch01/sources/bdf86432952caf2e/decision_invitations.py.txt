"""Protected per-decision invitations; unrelated to 12-char couple linking codes."""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from app.services.couple_business_write import require_g01_business_write
from app.services.couple_access import (
    G01MembershipConflict, G01RelationshipUnavailable,
    current_couple_for_read, lock_g01_sqlite_transaction,
)

from app.database import get_db
from app.dependencies import get_current_user_id
from app.models import Couple, Decision
from app.schemas.decisions import InvitationRespond, InvitationResponse, PendingInvitations
from app.api.decisions import _result

router = APIRouter(prefix="/decisions", tags=["decision-invitations"])


@router.get("/invitations/pending", response_model=PendingInvitations)
def get_pending_invitations(actor: UUID = Depends(get_current_user_id),
                            db: Session = Depends(get_db)):
    try:
        current = current_couple_for_read(db, actor)
    except (G01MembershipConflict, G01RelationshipUnavailable):
        return PendingInvitations(invitations=[])
    if current.status != "active":
        return PendingInvitations(invitations=[])
    rows = db.scalars(
        select(Decision).join(Couple, Decision.couple_id == Couple.couple_id)
        .where(Couple.status == "active")
        .where(Couple.couple_id == current.couple_id)
        .where((Couple.partner_a_id == actor) | (Couple.partner_b_id == actor))
        .where(Decision.created_by != actor)
        .where(Decision.invitation_status == "pending")
        .order_by(Decision.created_at.desc(), Decision.case_id.desc())
    ).all()
    return PendingInvitations(invitations=[_result(item, actor=actor, db=db) for item in rows])


@router.post("/{case_id}/invitation/respond", response_model=InvitationResponse)
def respond_to_invitation(case_id: UUID, payload: InvitationRespond,
                          actor: UUID = Depends(get_current_user_id),
                          db: Session = Depends(get_db)):
    with db.begin():
        lock_g01_sqlite_transaction(db)
        require_g01_business_write(db, actor, case_id=case_id)
        decision = db.get(Decision, case_id)
        if decision is None:
            raise HTTPException(status_code=404, detail="决策邀请不存在")
        couple = db.get(Couple, decision.couple_id)
        if couple is None or actor not in (couple.partner_a_id, couple.partner_b_id):
            raise HTTPException(status_code=404, detail="决策邀请不存在")
        if couple.status == "unlinked":
            raise HTTPException(status_code=404, detail="决策邀请不存在")
        if couple.status != "active":
            raise HTTPException(status_code=409, detail="情侣关系不是活跃状态")
        if actor == decision.created_by:
            raise HTTPException(status_code=403, detail="不能回应自己发起的邀请")
        if decision.invitation_status != "pending" or decision.status != "created":
            raise HTTPException(status_code=409, detail="邀请已处理或不是待回应状态")
        next_status = "accepted" if payload.action == "accept" else "declined"
        # Compare-and-swap prevents two concurrent responses overriding one another.
        affected = db.execute(update(Decision)
            .where(Decision.case_id == case_id)
            .where(Decision.invitation_status == "pending")
            .where(Decision.status == "created")
            .values(invitation_status=next_status,
                    invitation_responded_at=datetime.now(timezone.utc).replace(tzinfo=None)))
        if affected.rowcount != 1:
            raise HTTPException(status_code=409, detail="邀请已被其他请求处理")
        return InvitationResponse(case_id=case_id, invitation_status=next_status)
