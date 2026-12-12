"""Dispute -> reporter correction -> both partners reconfirm a new outcome version.

All state changes share one transaction with the endpoint. Old outcome and old
private reviews are archived before replacing the current values. No love-bank
entries are created and the AI recommendation is not modified.
"""
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Session
from app.models import Couple, Decision, OutcomeReview, OutcomeReviewArchive, OutcomeRevision
from app.schemas.outcome_revisions import RevisionInput
from app.services.decision_proposals import proposals_revealed


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def revise_disputed_outcome(db: Session, *, case_id: UUID, actor: UUID, data: RevisionInput) -> Decision:
    decision = db.get(Decision, case_id)
    if decision is None:
        raise LookupError("决策不存在")
    couple = db.get(Couple, decision.couple_id)
    if couple is None or actor not in (couple.partner_a_id, couple.partner_b_id):
        raise LookupError("决策不存在")
    if couple.status != "active":
        raise ValueError("情侣关系未处于活跃状态")
    if not decision.outcome_submitted or not decision.final_choice:
        raise ValueError("尚无可修订的结果")
    if decision.outcome_reported_by != actor:
        raise ValueError("当前仅允许原结果上报人提交更正")
    if data.expected_revision != decision.outcome_revision:
        raise ValueError("结果版本已变化，请刷新后重试")

    active_ids = {couple.partner_a_id, couple.partner_b_id}
    other_id = couple.partner_b_id if actor == couple.partner_a_id else couple.partner_a_id
    # Preserve old shared outcomes, but do not create a new snapshot of hidden text.
    if data.final_choice in ("option_a", "option_b") and not proposals_revealed(decision):
        raise ValueError("双方必须先分别提交完整的方案和理由")
    new_decision = {"option_a": decision.option_a, "option_b": decision.option_b,
                    "other": data.other_detail, "undecided": None}[data.final_choice]
    if (decision.final_choice, decision.final_decision) == (data.final_choice, new_decision):
        raise ValueError("更正后的结果必须与原结果不同")

    old_revision = decision.outcome_revision
    now = utc_now()
    # Acquire the revision with an atomic compare-and-swap before archiving.
    claim = db.execute(
        update(Decision)
        .where(
            Decision.case_id == case_id,
            Decision.outcome_revision == old_revision,
            Decision.outcome_submitted.is_(True),
            Decision.outcome_reported_by == actor,
        )
        .values(outcome_revision=old_revision + 1)
        .execution_options(synchronize_session=False)
    )
    if claim.rowcount != 1:
        raise ValueError("结果版本已变化，请刷新后重试")
    db.refresh(decision)
    reviews = db.query(OutcomeReview).filter(OutcomeReview.case_id == case_id).all()
    if not any(row.user_id == other_id and row.confirmation == "disputed" for row in reviews):
        raise ValueError("只有另一位伴侣提出异议后，原上报人才能更正结果")

    db.add(OutcomeRevision(
        case_id=case_id, revision=old_revision + 1,
        old_choice=decision.final_choice, old_decision=decision.final_decision,
        old_reported_by=decision.outcome_reported_by, old_completed_at=decision.completed_at,
        old_reporter_score=decision.satisfaction_score,
        old_reporter_repeat=decision.would_repeat,
        old_reporter_resolved=decision.resolved,
        new_choice=data.final_choice, new_decision=new_decision,
        revised_by=actor, reason=data.reason, revised_at=now,
    ))
    # Archive old personal reviews, including any feedback, before clearing them.
    for review in reviews:
        if review.user_id not in active_ids:
            raise ValueError("发现不属于当前情侣的结果评价，拒绝自动处理")
        db.add(OutcomeReviewArchive(
            case_id=case_id, revision=old_revision, user_id=review.user_id,
            confirmation=review.confirmation, confirmation_at=review.confirmation_at,
            satisfaction_score=review.satisfaction_score, would_repeat=review.would_repeat,
            resolved=review.resolved, feedback_at=review.feedback_at,
        ))
        review.confirmation = None
        review.confirmation_at = None
        review.satisfaction_score = None
        review.would_repeat = None
        review.resolved = None
        review.feedback_at = None

    decision.final_choice = data.final_choice
    decision.final_decision = new_decision
    decision.outcome_revision = old_revision + 1
    decision.completed_at = now
    # Superseded reporter legacy feedback must not be mistaken for current feedback.
    decision.satisfaction_score = None
    decision.would_repeat = None
    decision.resolved = None
    db.flush()
    return decision
