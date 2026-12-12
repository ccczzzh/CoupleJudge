"""Authenticated decision endpoints. Partner A owns option A; B owns B."""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import literal_column, or_, select
from sqlalchemy.orm import Session

from app.services.couple_business_write import business_write_scope
from app.database import get_db
from app.dependencies import get_current_user_id
from app.models import Couple, Decision
from app.schemas.decisions import (
    DecisionCreate, DecisionResult, ProposalInput, ProposalResult,
)
from app.services.decision_proposals import (
    proposal_is_complete, proposals_revealed, submit_partner_proposal,
)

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


def _result(decision: Decision, *, actor: UUID, db: Session) -> DecisionResult:
    couple = db.get(Couple, decision.couple_id)
    if couple is None or actor not in (couple.partner_a_id, couple.partner_b_id):
        raise HTTPException(status_code=404, detail="决策不存在")
    is_a = actor == couple.partner_a_id
    reveal = proposals_revealed(decision)
    a_submitted = proposal_is_complete(decision.option_a, decision.reason_a)
    b_submitted = proposal_is_complete(decision.option_b, decision.reason_b)
    return DecisionResult(
        case_id=decision.case_id, couple_id=decision.couple_id,
        created_by=decision.created_by, title=decision.title,
        description=decision.description, status=decision.status,
        invitation_status=decision.invitation_status,
        option_a=decision.option_a if is_a or reveal else None,
        reason_a=decision.reason_a if is_a or reveal else None,
        option_b=decision.option_b if not is_a or reveal else None,
        reason_b=decision.reason_b if not is_a or reveal else None,
        my_proposal_submitted=a_submitted if is_a else b_submitted,
        partner_proposal_submitted=b_submitted if is_a else a_submitted,
    )


def create_decision(
    payload: DecisionCreate,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    with business_write_scope(db, actor, couple_id=payload.couple_id):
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
            # Existing DateTime column is timezone-naive; persist UTC consistently.
            # Never infer or backfill timestamps for historical decisions.
            created_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.add(decision)
        db.flush()
        result = _result(decision, actor=actor, db=db)
    return result


# The list endpoint returns submission flags, never private proposal text.
class DecisionListItem(BaseModel):
    case_id: UUID
    title: str
    created_at: datetime | None
    status: str
    invitation_status: str | None
    created_by_me: bool
    my_proposal_submitted: bool
    partner_proposal_submitted: bool


class DecisionListResult(BaseModel):
    decisions: list[DecisionListItem]
    has_more: bool
    next_offset: int | None


def list_my_decisions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    *, locked_couple_id: UUID,
):
    # Always use the authenticated user ID; never trust a client-supplied couple ID.
    # New decisions have a real UTC created_at; all historical rows on this
    # development SQLite database have NULL timestamps. Their SQLite rowid is
    # the verified insertion order, whereas UUIDs are random and not sortable
    # by creation date. Apply ordering BEFORE offset/limit for stable pages.
    order_columns = [Decision.created_at.desc()]
    if db.get_bind().dialect.name == "sqlite":
        order_columns.append(literal_column("decisions.rowid").desc())
    # Other databases have no SQLite rowid; UUID is only a deterministic
    # pagination tie-breaker, NOT a substitute for a real timestamp.
    else:
        order_columns.append(Decision.case_id.desc())

    query = (
        select(Decision, Couple)
        .join(Couple, Decision.couple_id == Couple.couple_id)
        .where(
            Couple.status == "active",
            Couple.couple_id == locked_couple_id,
            or_(Couple.partner_a_id == actor, Couple.partner_b_id == actor),
        )
        .order_by(*order_columns)
        .offset(offset)
        .limit(limit + 1)
    )
    rows = db.execute(query).all()
    has_more = len(rows) > limit
    items = []
    for decision, couple in rows[:limit]:
        mine_is_a = couple.partner_a_id == actor
        items.append(
            DecisionListItem(
                case_id=decision.case_id,
                title=decision.title,
                created_at=decision.created_at,
                status=decision.status,
                invitation_status=decision.invitation_status,
                created_by_me=decision.created_by == actor,
                my_proposal_submitted=proposal_is_complete(
                    decision.option_a if mine_is_a else decision.option_b,
                    decision.reason_a if mine_is_a else decision.reason_b,
                ),
                partner_proposal_submitted=proposal_is_complete(
                    decision.option_b if mine_is_a else decision.option_a,
                    decision.reason_b if mine_is_a else decision.reason_a,
                ),
            )
        )
    return DecisionListResult(
        decisions=items,
        has_more=has_more,
        next_offset=offset + len(items) if has_more else None,
    )


def read_decision(
    case_id: UUID,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    return _result(_get_authorised_decision(db, case_id, actor), actor=actor, db=db)


def submit_proposal(
    case_id: UUID,
    payload: ProposalInput,
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        with business_write_scope(db, actor, case_id=case_id):
            _get_authorised_decision(db, case_id, actor)
            side = submit_partner_proposal(
                db, case_id=case_id, actor_user_id=actor,
                option=payload.option, reason=payload.reason,
            )
            result = _result(db.get(Decision, case_id), actor=actor, db=db)
        return ProposalResult(side=side, decision=result)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
