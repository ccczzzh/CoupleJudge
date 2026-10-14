"""Do not infer consent from a partner's silence or from the reporter's identity."""
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import Couple, Decision, OutcomeReview
from app.schemas.outcome_reviews import ConfirmationInput, FeedbackInput, MyFeedback, ReviewSummary


def _utc_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _get_user_review(db: Session, case_id: UUID, actor: UUID) -> OutcomeReview:
    row = db.get(OutcomeReview, (case_id, actor))
    if row is None:
        row = OutcomeReview(case_id=case_id, user_id=actor)
        db.add(row)
    return row


def _require_active_outcome(db: Session, case_id: UUID, actor: UUID):
    decision = db.get(Decision, case_id)
    if decision is None:
        raise LookupError("决策不存在")
    couple = db.get(Couple, decision.couple_id)
    if couple is None or actor not in (couple.partner_a_id, couple.partner_b_id):
        raise LookupError("决策不存在")
    if couple.status != "active":
        raise ValueError("情侣关系未处于活跃状态")
    if not decision.outcome_submitted or not decision.final_choice:
        raise ValueError("尚无可供双方确认的结果")
    return decision, couple


def submit_confirmation(db: Session, *, case_id: UUID, actor: UUID, payload: ConfirmationInput):
    _require_active_outcome(db, case_id, actor)
    row = _get_user_review(db, case_id, actor)
    if row.confirmation is not None:
        raise ValueError("你已提交过结果确认，暂不允许重复修改")
    row.confirmation = payload.confirmation
    row.confirmation_at = _utc_naive()
    db.flush()
    if payload.confirmation == "confirmed":
        from app.services.love_bank import record_if_mutually_confirmed
        decision, couple = _require_active_outcome(db, case_id, actor)
        record_if_mutually_confirmed(db, decision=decision, couple=couple)


def submit_feedback(db: Session, *, case_id: UUID, actor: UUID, payload: FeedbackInput):
    _require_active_outcome(db, case_id, actor)
    row = _get_user_review(db, case_id, actor)
    if row.feedback_at is not None:
        raise ValueError("你已提交过个人反馈，暂不允许重复修改")
    row.satisfaction_score = payload.satisfaction_score
    row.would_repeat = payload.would_repeat
    row.resolved = payload.resolved
    row.feedback_at = _utc_naive()
    db.flush()


def summary(db: Session, *, decision: Decision, couple: Couple, actor: UUID) -> ReviewSummary:
    rows = db.query(OutcomeReview).filter(OutcomeReview.case_id == decision.case_id).all()
    # Ownership is enforced before calling; count only active couple members.
    allowed = {couple.partner_a_id, couple.partner_b_id}
    valid = {r.user_id: r for r in rows if r.user_id in allowed}
    mine = valid.get(actor)
    n_confirmed = sum(r.confirmation == "confirmed" for r in valid.values())
    n_disputed = sum(r.confirmation == "disputed" for r in valid.values())
    n_feedback = sum(r.feedback_at is not None for r in valid.values())
    my_feedback = None
    if mine is not None and mine.feedback_at is not None:
        my_feedback = MyFeedback(
            satisfaction_score=mine.satisfaction_score,
            would_repeat=mine.would_repeat,
            resolved=mine.resolved,
            submitted_at=mine.feedback_at,
        )
    return ReviewSummary(
        outcome_revision=decision.outcome_revision,
        case_id=decision.case_id, final_choice=decision.final_choice,
        reported_by=decision.outcome_reported_by,
        my_confirmation=mine.confirmation if mine else None,
        my_feedback=my_feedback,
        confirmation_count=n_confirmed,
        disputed_count=n_disputed,
        feedback_count=n_feedback,
        mutually_confirmed=(n_confirmed == 2 and n_disputed == 0),
    )
