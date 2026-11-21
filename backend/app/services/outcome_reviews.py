"""Do not infer consent from a partner's silence or from the reporter's identity."""
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import exists, select, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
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
    if couple.status == "unlinked":
        raise LookupError("决策不存在")
    if couple.status != "active":
        raise ValueError("情侣关系未处于活跃状态")
    if not decision.outcome_submitted or not decision.final_choice:
        raise ValueError("尚无可供双方确认的结果")
    return decision, couple


def submit_confirmation(db: Session, *, case_id: UUID, actor: UUID, payload: ConfirmationInput):
    decision, _ = _require_active_outcome(db, case_id, actor)
    # V1 legacy calls without a version remain supported. A V2+ submission
    # must explicitly bind the caller to the revision it actually viewed.
    if payload.expected_revision is None and decision.outcome_revision > 1:
        raise ValueError("结果版本已变化，请刷新后重试")
    if (
        payload.expected_revision is not None
        and payload.expected_revision != decision.outcome_revision
    ):
        raise ValueError("\u7ed3\u679c\u7248\u672c\u5df2\u53d8\u5316\uff0c\u8bf7\u5237\u65b0\u540e\u91cd\u8bd5")
    expected_revision = decision.outcome_revision

    if db.get_bind().dialect.name != "sqlite":
        raise RuntimeError("Atomic confirmation currently supports SQLite only")

    # Timestamp is obtained before the database write.
    # Also serves as the regression test synchronization point.
    timestamp = _utc_naive()

    # Safely create the review row if it does not exist.
    insert_stmt = (
        sqlite_insert(OutcomeReview)
        .values(case_id=case_id, user_id=actor)
        .on_conflict_do_nothing(
            index_elements=["case_id", "user_id"]
        )
    )
    db.execute(insert_stmt)

    # Check the outcome revision in the same SQL statement
    # that claims the confirmation or private feedback.
    revision_current = exists(
        select(Decision.case_id).where(
            Decision.case_id == case_id,
            Decision.outcome_revision == expected_revision,
            Decision.outcome_submitted.is_(True),
        )
    )

    # Only the first concurrent confirmation can claim this row.
    claim = db.execute(
        update(OutcomeReview)
        .where(
            OutcomeReview.case_id == case_id,
            OutcomeReview.user_id == actor,
            revision_current,
            OutcomeReview.confirmation.is_(None),
        )
        .values(
            confirmation=payload.confirmation,
            confirmation_at=timestamp,
        )
    )

    if claim.rowcount != 1:
        current_revision = db.scalar(
            select(Decision.outcome_revision).where(
                Decision.case_id == case_id
            )
        )
        if current_revision != expected_revision:
            raise ValueError("\u7ed3\u679c\u7248\u672c\u5df2\u53d8\u5316\uff0c\u8bf7\u5237\u65b0\u540e\u91cd\u8bd5")
        raise ValueError("你已提交过结果确认，暂不允许重复修改")

    db.flush()

    if payload.confirmation == "confirmed":
        from app.services.love_bank import record_if_mutually_confirmed
        decision, couple = _require_active_outcome(db, case_id, actor)
        record_if_mutually_confirmed(db, decision=decision, couple=couple)

def submit_feedback(db: Session, *, case_id: UUID, actor: UUID, payload: FeedbackInput):
    decision, _ = _require_active_outcome(db, case_id, actor)
    # V1 legacy calls without a version remain supported. A V2+ submission
    # must explicitly bind the caller to the revision it actually viewed.
    if payload.expected_revision is None and decision.outcome_revision > 1:
        raise ValueError("结果版本已变化，请刷新后重试")
    if (
        payload.expected_revision is not None
        and payload.expected_revision != decision.outcome_revision
    ):
        raise ValueError("\u7ed3\u679c\u7248\u672c\u5df2\u53d8\u5316\uff0c\u8bf7\u5237\u65b0\u540e\u91cd\u8bd5")
    expected_revision = decision.outcome_revision

    if db.get_bind().dialect.name != "sqlite":
        raise RuntimeError("Atomic feedback currently supports SQLite only")

    # Obtain timestamp before writing. This also supports the
    # synchronized concurrency regression test.
    timestamp = _utc_naive()

    # Create the per-user review row only when missing.
    insert_stmt = (
        sqlite_insert(OutcomeReview)
        .values(case_id=case_id, user_id=actor)
        .on_conflict_do_nothing(
            index_elements=["case_id", "user_id"]
        )
    )
    db.execute(insert_stmt)

    # Check the outcome revision in the same SQL statement
    # that claims the confirmation or private feedback.
    revision_current = exists(
        select(Decision.case_id).where(
            Decision.case_id == case_id,
            Decision.outcome_revision == expected_revision,
            Decision.outcome_submitted.is_(True),
        )
    )

    # Atomic claim: only the first submitted feedback wins.
    claim = db.execute(
        update(OutcomeReview)
        .where(
            OutcomeReview.case_id == case_id,
            OutcomeReview.user_id == actor,
            revision_current,
            OutcomeReview.feedback_at.is_(None),
        )
        .values(
            satisfaction_score=payload.satisfaction_score,
            would_repeat=payload.would_repeat,
            resolved=payload.resolved,
            feedback_at=timestamp,
        )
    )

    if claim.rowcount != 1:
        current_revision = db.scalar(
            select(Decision.outcome_revision).where(
                Decision.case_id == case_id
            )
        )
        if current_revision != expected_revision:
            raise ValueError("\u7ed3\u679c\u7248\u672c\u5df2\u53d8\u5316\uff0c\u8bf7\u5237\u65b0\u540e\u91cd\u8bd5")
        raise ValueError("你已提交过个人反馈，暂不允许重复修改")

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
