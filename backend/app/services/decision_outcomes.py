"""Outcome recording: one irreversible report per decision (MVP).

A report is submitted by a verified partner. It is NOT a joint confirmation.
No compromise records or "love bank" statistics are created here.
Transaction/commit is managed by the caller.
"""
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import Couple, Decision
from app.schemas.outcomes import OutcomeInput


def report_outcome(db: Session, *, case_id: UUID, actor: UUID, data: OutcomeInput) -> Decision:
    decision = db.get(Decision, case_id)
    if decision is None:
        raise LookupError("决策不存在")
    couple = db.get(Couple, decision.couple_id)
    if couple is None or actor not in (couple.partner_a_id, couple.partner_b_id):
        raise LookupError("决策不存在")
    if couple.status != "active":
        raise ValueError("当前情侣关系不可提交决策结果")
    if decision.invitation_status in ("pending", "declined"):
        raise ValueError("另一半尚未接受邀请，不能提交决策结果")
    if decision.outcome_submitted or decision.status == "completed":
        raise ValueError("本次决策结果已提交，不允许重复覆盖")
    if not (decision.option_a and decision.option_a.strip() and decision.option_b and decision.option_b.strip()):
        raise ValueError("双方必须先分别提交 Option A 与 Option B")
    if decision.status not in {"created", "recommended", "awaiting_outcome"}:
        raise ValueError("当前决策状态不能提交结果")

    choice = data.final_choice
    details = {
        "option_a": decision.option_a,
        "option_b": decision.option_b,
        "other": data.other_detail,
        "undecided": None,
    }
    decision.final_choice = choice
    decision.final_decision = details[choice]
    decision.outcome_reported_by = actor
    decision.outcome_submitted = True
    decision.satisfaction_score = data.satisfaction_score
    decision.would_repeat = data.would_repeat
    decision.resolved = data.resolved
    decision.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    decision.status = "completed"
    db.flush()
    return decision
