"""Authenticated correction endpoint, available only after partner dispute."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.services.couple_business_write import require_g01_business_write
from app.services.couple_access import lock_g01_sqlite_transaction
from app.database import get_db
from app.dependencies import get_current_user_id
from app.api.outcomes import _result
from app.schemas.outcomes import OutcomeResult
from app.schemas.outcome_revisions import RevisionInput
from app.services.outcome_revisions import revise_disputed_outcome

router = APIRouter(prefix="/decisions", tags=["outcome-revisions"])


@router.post("/{case_id}/outcome/revision", response_model=OutcomeResult)
def revise_outcome(
    case_id: UUID, payload: RevisionInput,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        with db.begin():
            lock_g01_sqlite_transaction(db)
            require_g01_business_write(db, actor, case_id=case_id)
            decision = revise_disputed_outcome(db, case_id=case_id, actor=actor, data=payload)
            response = _result(decision, db, actor=actor)
        return response
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
