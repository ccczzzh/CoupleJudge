"""Outcome recording: one irreversible report per decision (MVP).

A report is submitted by a verified partner. It is NOT a joint confirmation.
No compromise records or "love bank" statistics are created here.
Transaction/commit is managed by the caller.

Safety-support cases must not enter the normal A/B outcome workflow, even if
an authenticated client bypasses the recommendation page or calls the API
before generating a recommendation.
"""
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import Couple, Decision
from app.schemas.outcomes import OutcomeInput
from app.services.decision_recommendations import safety_signal


def report_outcome(db: Session, *, case_id: UUID, actor: UUID, data: OutcomeInput) -> Decision:
    decision = db.get(Decision, case_id)
    if decision is None:
        raise LookupError("决策不存在")
    couple = db.get(Couple, decision.couple_id)
    if couple is None or actor not in (couple.partner_a_id, couple.partner_b_id):
        raise LookupError("决策不存在")
    if couple.status == "unlinked":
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

    # Step 6.80.21: server-side safety guard, independent of the client UI.
    # 1. Honour the saved safety route, including previously generated results.
    # 2. Recheck current case text so an API caller cannot skip recommendation
    #    generation and submit a normal outcome for a risky case.
    # No database fields are changed when this validation fails.
    if (
        decision.recommendation_strategy == "safety_support"
        or safety_signal(decision)
    ):
        raise ValueError(
            "当前决策可能涉及人身安全、威胁或胁迫风险，不适合通过共同决策流程提交最终结果；请优先考虑自身安全。"
        )

    choice = data.final_choice
    details = {
        "option_a": decision.option_a,
        "option_b": decision.option_b,
        "other": data.other_detail,
        "undecided": None,
    }
    # Step 6.80.45: enforce single-winner outcome submission in the DB.
    # Checking the ORM object above is not sufficient under concurrency.
    claim = db.execute(
        update(Decision)
        .where(
            Decision.case_id == case_id,
            Decision.outcome_submitted.is_(False),
            Decision.status.in_(("created", "recommended", "awaiting_outcome")),
        )
        .values(
            final_choice=choice,
            final_decision=details[choice],
            outcome_reported_by=actor,
            outcome_submitted=True,
            satisfaction_score=data.satisfaction_score,
            would_repeat=data.would_repeat,
            resolved=data.resolved,
            completed_at=datetime.now(timezone.utc).replace(tzinfo=None),
            status="completed",
        )
        .execution_options(synchronize_session=False)
    )
    if claim.rowcount != 1:
        raise ValueError("本次决策结果已提交，不允许重复覆盖")
    db.refresh(decision)
    return decision
