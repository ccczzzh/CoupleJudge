"""Couple-only structured constraints; partner-owned PATCH endpoints."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.services.couple_business_write import business_write_scope
from app.database import get_db
from app.dependencies import get_current_user_id
from app.models import Couple
from app.schemas.decision_constraints import ConstraintInput, ConstraintResult, ConstraintsOverview
from app.services.decision_constraints import require_case, rows_for_case, submit_constraints
from app.services.decision_proposals import proposals_revealed

router = APIRouter(prefix="/decisions", tags=["decision-constraints"])


def _result(row) -> ConstraintResult:
    return ConstraintResult.model_validate({
        "case_id": row.case_id, "submitted_by": row.submitted_by, "side": row.side,
        "budget_max_minor": row.budget_max_minor, "available_minutes": row.available_minutes,
        "required_features": row.required_features, "option_cost_minor": row.option_cost_minor,
        "option_minutes": row.option_minutes, "offered_features": row.offered_features,
        "currency": row.currency,
    })


def update_own_constraints(case_id: UUID, payload: ConstraintInput,
                           actor: UUID = Depends(get_current_user_id), db: Session = Depends(get_db)):
    try:
        with business_write_scope(db, actor, case_id=case_id):
            row = submit_constraints(db, case_id=case_id, actor=actor, payload=payload)
            response = _result(row)
        return response
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


def get_constraints(case_id: UUID, actor: UUID = Depends(get_current_user_id),
                    db: Session = Depends(get_db)):
    try:
        decision, side = require_case(db, case_id=case_id, actor=actor)
        rows = rows_for_case(db, case_id)
        couple = db.get(Couple, decision.couple_id)
        owners = {"A": couple.partner_a_id, "B": couple.partner_b_id}
        if any(row.submitted_by != owners.get(key) for key, row in rows.items()):
            raise ValueError("条件归属异常")
        # Proposal completion alone does not reveal the first saved condition row.
        reveal = proposals_revealed(decision) and "A" in rows and "B" in rows
        return ConstraintsOverview(
            case_id=case_id,
            partner_a_saved="A" in rows,
            partner_b_saved="B" in rows,
            partner_a=_result(rows["A"]) if "A" in rows and (side == "A" or reveal) else None,
            partner_b=_result(rows["B"]) if "B" in rows and (side == "B" or reveal) else None,
            editable=(decision.invitation_status not in ("pending", "declined")
                      and decision.status == "created" and not decision.outcome_submitted
                      and decision.recommendation is None),
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
