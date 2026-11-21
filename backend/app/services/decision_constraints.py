"""Read and write verified-actor-owned structured decision conditions.

No compromise history, relationship scoring or private feedback is accessed.
"""
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Couple, Decision, DecisionConstraint
from app.services.couple_access import require_g01_shared_read
from app.schemas.decision_constraints import ConstraintInput


def require_case(db: Session, *, case_id: UUID, actor: UUID) -> tuple[Decision, str]:
    decision = db.get(Decision, case_id)
    if decision is None:
        raise LookupError("决策不存在")
    couple = db.get(Couple, decision.couple_id)
    if couple is None or actor not in (couple.partner_a_id, couple.partner_b_id):
        raise LookupError("决策不存在")
    if couple.status == "unlinked":
        raise LookupError("决策不存在")
    if couple.status != "active":
        raise ValueError("情侣关系不是活跃状态")
    require_g01_shared_read(db, actor, decision.couple_id)
    return decision, "A" if actor == couple.partner_a_id else "B"


def rows_for_case(db: Session, case_id: UUID) -> dict[str, DecisionConstraint]:
    rows = db.scalars(select(DecisionConstraint).where(DecisionConstraint.case_id == case_id)).all()
    return {row.side: row for row in rows}


def submit_constraints(db: Session, *, case_id: UUID, actor: UUID,
                       payload: ConstraintInput) -> DecisionConstraint:
    decision, side = require_case(db, case_id=case_id, actor=actor)
    if decision.invitation_status in ("pending", "declined"):
        raise ValueError("另一半尚未接受邀请，不能提交条件")
    if decision.status != "created" or decision.outcome_submitted or decision.recommendation is not None:
        raise ValueError("仅允许在生成建议之前修改自己的条件")
    my_option, my_reason = ((decision.option_a, decision.reason_a) if side == "A"
                            else (decision.option_b, decision.reason_b))
    if not my_option or not my_option.strip() or not my_reason or not my_reason.strip():
        raise ValueError("请先填写自己完整的方案与理由")

    row = rows_for_case(db, case_id).get(side)
    if row is None:
        row = DecisionConstraint(case_id=case_id, side=side, submitted_by=actor)
        db.add(row)
    else:
        if row.submitted_by != actor:
            raise PermissionError("不可修改他人的条件")
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.flush()
    return row
