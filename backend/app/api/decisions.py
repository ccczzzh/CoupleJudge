"""Authenticated decision endpoints. Partner A owns option A; B owns B."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user_id
from app.models import Couple, Decision
from app.schemas.decisions import (
    DecisionCreate, DecisionResult, ProposalInput, ProposalResult,
)
from app.services.decision_proposals import submit_partner_proposal

router = APIRouter(prefix="/decisions", tags=["decisions"])


def _get_authorised_decision(db: Session, case_id: UUID, actor: UUID) -> Decision:
    decision = db.get(Decision, case_id)
    if decision is None:
        raise HTTPException(status_code=404, detail="决策不存在")
    couple = db.get(Couple, decision.couple_id)
    if couple is None or actor not in (couple.partner_a_id, couple.partner_b_id):
        # Don't disclose existence of other couples' private records.
        raise HTTPException(status_code=404, detail="决策不存在")
    return decision


def _result(decision: Decision) -> DecisionResult:
    return DecisionResult(
        case_id=decision.case_id, couple_id=decision.couple_id,
        created_by=decision.created_by, title=decision.title,
        description=decision.description, status=decision.status,
        invitation_status=decision.invitation_status,
        option_a=decision.option_a, reason_a=decision.reason_a,
        option_b=decision.option_b, reason_b=decision.reason_b,
    )


@router.post("", response_model=DecisionResult, status_code=201)
def create_decision(
    payload: DecisionCreate,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    with db.begin():
        couple = db.get(Couple, payload.couple_id)
        if couple is None or actor not in (couple.partner_a_id, couple.partner_b_id):
            raise HTTPException(status_code=404, detail="情侣关系不存在")
        if couple.status != "active":
            raise HTTPException(status_code=409, detail="情侣关系不是活跃状态")
        title = payload.title.strip()
        if not title:
            raise HTTPException(status_code=422, detail="标题不能为空")
        decision = Decision(
            couple_id=couple.couple_id, created_by=actor, title=title,
            description=payload.description, decision_type=payload.decision_type,
            status="created", invitation_status="pending",
        )
        db.add(decision)
        db.flush()
        result = _result(decision)
    return result


@router.get("/{case_id}", response_model=DecisionResult)
def read_decision(
    case_id: UUID,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    return _result(_get_authorised_decision(db, case_id, actor))


@router.patch("/{case_id}/proposal", response_model=ProposalResult)
def submit_proposal(
    case_id: UUID,
    payload: ProposalInput,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        with db.begin():
            _get_authorised_decision(db, case_id, actor)
            side = submit_partner_proposal(
                db, case_id=case_id, actor_user_id=actor,
                option=payload.option, reason=payload.reason,
            )
            result = _result(db.get(Decision, case_id))
        return ProposalResult(side=side, decision=result)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
