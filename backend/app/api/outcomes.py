"""Authenticated outcome endpoints. No ID spoofing and no public access."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.services.couple_business_write import require_g01_business_write
from app.services.couple_access import lock_g01_sqlite_transaction, require_g01_shared_read

from app.database import get_db
from app.dependencies import get_current_user_id
from app.models import Couple, Decision
from app.services.outcome_reviews import summary
from app.schemas.outcomes import OutcomeInput, OutcomeResult
from app.services.decision_outcomes import report_outcome

router = APIRouter(prefix="/decisions", tags=["outcomes"])


def _visible_decision(db: Session, case_id: UUID, actor: UUID) -> Decision:
    decision = db.get(Decision, case_id)
    if decision is None:
        raise HTTPException(status_code=404, detail="决策不存在")
    couple = db.get(Couple, decision.couple_id)
    if couple is None or actor not in (couple.partner_a_id, couple.partner_b_id):
        raise HTTPException(status_code=404, detail="决策不存在")
    if couple.status not in ("active", "paused"):
        raise HTTPException(status_code=404, detail="决策不存在")
    try:
        require_g01_shared_read(db, actor, decision.couple_id, allow_paused=True)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="决策不存在") from exc
    return decision


def _result(decision: Decision, db: Session, *, actor: UUID) -> OutcomeResult:
    # Legacy feedback belongs to the reporter, not to the shared outcome.
    owns_feedback = actor == decision.outcome_reported_by
    return OutcomeResult(
        outcome_revision=decision.outcome_revision,
        case_id=decision.case_id,
        final_choice=decision.final_choice,
        final_decision=decision.final_decision,
        reported_by=decision.outcome_reported_by,
        completed_at=decision.completed_at,
        satisfaction_score=decision.satisfaction_score if owns_feedback else None,
        would_repeat=decision.would_repeat if owns_feedback else None,
        resolved=decision.resolved if owns_feedback else None,
        mutually_confirmed=summary(db, decision=decision, couple=db.get(Couple, decision.couple_id), actor=decision.outcome_reported_by).mutually_confirmed,
    )


@router.post("/{case_id}/outcome", response_model=OutcomeResult, status_code=201)
def submit_outcome(
    case_id: UUID,
    payload: OutcomeInput,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        with db.begin():
            lock_g01_sqlite_transaction(db)
            require_g01_business_write(db, actor, case_id=case_id)
            _visible_decision(db, case_id, actor)
            result = _result(report_outcome(db, case_id=case_id, actor=actor, data=payload), db, actor=actor)
        return result
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/{case_id}/outcome", response_model=OutcomeResult)
def read_outcome(
    case_id: UUID,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    decision = _visible_decision(db, case_id, actor)
    if not decision.outcome_submitted or not decision.final_choice:
        raise HTTPException(status_code=404, detail="尚未提交结果")
    return _result(decision, db, actor=actor)
