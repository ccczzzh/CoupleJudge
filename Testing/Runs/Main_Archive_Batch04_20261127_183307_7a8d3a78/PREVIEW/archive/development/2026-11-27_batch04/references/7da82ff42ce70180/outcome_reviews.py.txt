"""Explicit per-partner responses to an existing reported outcome."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.services.couple_business_write import require_g01_business_write
from app.services.couple_access import lock_g01_sqlite_transaction

from app.database import get_db
from app.dependencies import get_current_user_id
from app.models import Couple
from app.api.outcomes import _visible_decision
from app.schemas.outcome_reviews import ConfirmationInput, FeedbackInput, ReviewSummary
from app.services.outcome_reviews import submit_confirmation, submit_feedback, summary

router = APIRouter(prefix="/decisions", tags=["outcome-reviews"])


def _read_summary(db: Session, case_id: UUID, actor: UUID) -> ReviewSummary:
    decision = _visible_decision(db, case_id, actor)
    if not decision.outcome_submitted or not decision.final_choice:
        raise HTTPException(status_code=404, detail="尚未提交结果")
    couple = db.get(Couple, decision.couple_id)
    return summary(db, decision=decision, couple=couple, actor=actor)


@router.get("/{case_id}/outcome/reviews", response_model=ReviewSummary)
def get_review_summary(
    case_id: UUID,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    return _read_summary(db, case_id, actor)


@router.post("/{case_id}/outcome/confirmation", response_model=ReviewSummary, status_code=201)
def confirm_reported_outcome(
    case_id: UUID, payload: ConfirmationInput,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        with db.begin():
            lock_g01_sqlite_transaction(db)
            require_g01_business_write(db, actor, case_id=case_id)
            submit_confirmation(db, case_id=case_id, actor=actor, payload=payload)
            result = _read_summary(db, case_id, actor)
        return result
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{case_id}/outcome/feedback", response_model=ReviewSummary, status_code=201)
def submit_personal_feedback(
    case_id: UUID, payload: FeedbackInput,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        with db.begin():
            lock_g01_sqlite_transaction(db)
            require_g01_business_write(db, actor, case_id=case_id)
            submit_feedback(db, case_id=case_id, actor=actor, payload=payload)
            result = _read_summary(db, case_id, actor)
        return result
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
