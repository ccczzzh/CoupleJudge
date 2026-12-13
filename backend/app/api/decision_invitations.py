"""Protected per-decision invitations; unrelated to 12-char couple linking codes."""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.services.couple_business_write import business_write_scope
from app.database import get_db
from app.dependencies import get_current_user_id
from app.models import Couple, Decision
from app.schemas.decisions import InvitationRespond, InvitationResponse, PendingInvitations
from app.api.decisions import _result

router = APIRouter(prefix="/decisions", tags=["decision-invitations"])


def get_pending_invitations(actor: UUID = Depends(get_current_user_id),
                            db: Session = Depends(get_db), *, locked_couple_id: UUID):
    rows = db.scalars(
        select(Decision).join(Couple, Decision.couple_id == Couple.couple_id)
        .where(Couple.status == "active", Couple.couple_id == locked_couple_id)
        .where((Couple.partner_a_id == actor) | (Couple.partner_b_id == actor))
        .where(Decision.created_by != actor)
        .where(Decision.invitation_status == "pending")
        .order_by(Decision.created_at.desc(), Decision.case_id.desc())
    ).all()
    return PendingInvitations(invitations=[_result(item, actor=actor, db=db) for item in rows])


def respond_to_invitation(case_id: UUID, payload: InvitationRespond,
                          actor: UUID = Depends(get_current_user_id),
                          db: Session = Depends(get_db)):
    with business_write_scope(db, actor, case_id=case_id):
        decision = db.get(Decision, case_id)
        if decision is None:
            raise HTTPException(status_code=404, detail="决策邀请不存在")
        couple = db.get(Couple, decision.couple_id)
        if couple is None or actor not in (couple.partner_a_id, couple.partner_b_id):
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
