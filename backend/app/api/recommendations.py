"""Protected rule-template recommendations for CoupleJudge step 17."""
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session
from app.services.couple_business_write import require_g01_business_write
from app.services.couple_access import lock_g01_sqlite_transaction

from app.database import get_db
from app.dependencies import get_current_user_id
from app.schemas.recommendations import RecommendationResult
from app.services.decision_visibility import proposals_revealed
from app.services.decision_recommendations import (
    detect_category, safety_signal, generate_recommendation,
    require_recommendable_decision,
)

router = APIRouter(prefix="/decisions", tags=["recommendations"])


def _result(decision, draft) -> RecommendationResult:
    return RecommendationResult(
        case_id=decision.case_id, status=decision.status,
        category=draft.category, strategy=draft.strategy,
        recommendation=decision.recommendation,
        recommendation_reason=decision.recommendation_reason,
        rule_version=draft.rule_version,
    )


@router.post("/{case_id}/recommendation", response_model=RecommendationResult, status_code=201)
def create_recommendation(
    case_id: UUID,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    payload: None = Body(default=None),  # Client must not supply actor or rule parameters.
):
    try:
        with db.begin():
            lock_g01_sqlite_transaction(db)
            require_g01_business_write(db, actor, case_id=case_id)
            draft = generate_recommendation(db, case_id=case_id, actor=actor)
            decision = require_recommendable_decision(db, case_id=case_id, actor=actor)
            result = _result(decision, draft)
        return result
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/{case_id}/recommendation", response_model=RecommendationResult)
def get_recommendation(
    case_id: UUID,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        decision = require_recommendable_decision(db, case_id=case_id, actor=actor)
        # Defense in depth for inconsistent legacy rows: never serve a saved
        # suggestion derived from incomplete/undisclosed partner proposals.
        if not proposals_revealed(decision):
            raise HTTPException(status_code=409, detail="双方须先提交完整方案和理由")
        if decision.recommendation is None or decision.recommendation_reason is None:
            raise HTTPException(status_code=404, detail="尚未生成建议")
        # Persisted V2/V1 metadata must be replayed verbatim. Legacy V1 has no
        # metadata, so only for legacy fallback do we infer display-only labels.
        category = decision.recommendation_category or detect_category(decision.decision_type, decision.title)
        if decision.recommendation_strategy:
            strategy = decision.recommendation_strategy
        elif safety_signal(decision):
            strategy = "safety_support"
        elif (decision.option_a and decision.option_b and
              " ".join(decision.option_a.split()).casefold() ==
              " ".join(decision.option_b.split()).casefold()):
            strategy = "shared_choice"
        else:
            strategy = "guided_compromise"
        return RecommendationResult(
            case_id=decision.case_id, status=decision.status,
            category=category, strategy=strategy,
            recommendation=decision.recommendation,
            recommendation_reason=decision.recommendation_reason,
            rule_version=decision.recommendation_rule_version or "rules-v1",
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
