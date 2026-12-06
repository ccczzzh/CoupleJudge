"""Love Bank: verified shared support, time-window insights and private history.

Partner A owns Option A; Partner B owns Option B. Historical counts do not
influence recommendations or measure relationship quality. Read-only insight
endpoints never reveal either partner's private satisfaction feedback.
"""
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import CompromiseRecord, Couple, Decision, OutcomeReview
from app.services.couple_access import require_g01_shared_read
from app.schemas.love_bank import (
    LoveBankHistory, LoveBankHistoryItem, LoveBankInsights, LoveBankSummary,
)


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _require_couple(db: Session, couple_id: UUID, actor: UUID) -> Couple:
    couple = db.get(Couple, couple_id)
    if couple is None or actor not in (couple.partner_a_id, couple.partner_b_id):
        raise LookupError("情侣关系不存在")
    if couple.status == "unlinked":
        raise LookupError("情侣关系不存在")
    if couple.status != "active":
        raise ValueError("情侣关系当前不允许查看爱情银行")
    require_g01_shared_read(db, actor, couple_id)
    return couple


def record_if_mutually_confirmed(db: Session, *, decision: Decision, couple: Couple) -> bool:
    """Called within transaction of partner's second confirmation.

    Legacy entries without a verified revision are never automatically endorsed.
    """
    if couple.status != "active" or not decision.outcome_submitted:
        return False
    if decision.final_choice not in ("option_a", "option_b"):
        return False
    if db.query(CompromiseRecord).filter(CompromiseRecord.case_id == decision.case_id).first():
        return False
    reviews = db.query(OutcomeReview).filter(OutcomeReview.case_id == decision.case_id).all()
    confirmed = {r.user_id for r in reviews if r.confirmation == "confirmed"}
    if confirmed != {couple.partner_a_id, couple.partner_b_id} or len(reviews) != 2:
        return False
    supporter, supported = (
        (couple.partner_b_id, couple.partner_a_id)
        if decision.final_choice == "option_a"
        else (couple.partner_a_id, couple.partner_b_id)
    )
    db.add(CompromiseRecord(
        case_id=decision.case_id,
        compromising_user_id=supporter,
        supported_user_id=supported,
        confirmed_revision=decision.outcome_revision,
        created_at=_now(),
    ))
    db.flush()
    return True


def _verified_events(db: Session, couple: Couple) -> list[CompromiseRecord]:
    """Only events matching the present outcome revision and BOTH approvals.

    Query is scoped to the specified couple before any per-case review checks.
    Sort newest first with a deterministic tie-break for identical timestamps.
    """
    events = (
        db.query(CompromiseRecord, Decision)
        .join(Decision, Decision.case_id == CompromiseRecord.case_id)
        .filter(
            Decision.couple_id == couple.couple_id,
            CompromiseRecord.confirmed_revision.is_not(None),
            CompromiseRecord.confirmed_revision == Decision.outcome_revision,
        )
        .order_by(CompromiseRecord.created_at.desc(), CompromiseRecord.compromise_id.desc())
        .all()
    )
    valid = []
    members = {couple.partner_a_id, couple.partner_b_id}
    for record, decision in events:
        expected_pair = (
            (couple.partner_b_id, couple.partner_a_id) if decision.final_choice == "option_a"
            else (couple.partner_a_id, couple.partner_b_id) if decision.final_choice == "option_b"
            else None
        )
        if expected_pair is None or (record.compromising_user_id, record.supported_user_id) != expected_pair:
            continue
        reviews = db.query(OutcomeReview).filter(OutcomeReview.case_id == decision.case_id).all()
        if len(reviews) != 2 or {r.user_id for r in reviews if r.confirmation == "confirmed"} != members:
            continue
        valid.append(record)
    return valid


def _streak(events: list[CompromiseRecord]):
    latest = events[0].compromising_user_id if events else None
    count = 0
    for record in events:
        if record.compromising_user_id != latest:
            break
        count += 1
    return latest, count


def read_love_bank(db: Session, *, couple_id: UUID, actor: UUID) -> LoveBankSummary:
    couple = _require_couple(db, couple_id, actor)
    valid = _verified_events(db, couple)
    latest, streak = _streak(valid)
    return LoveBankSummary(
        couple_id=couple.couple_id,
        verified_decisions=len(valid),
        partner_a_supported_b=sum(r.compromising_user_id == couple.partner_a_id for r in valid),
        partner_b_supported_a=sum(r.compromising_user_id == couple.partner_b_id for r in valid),
        latest_supporter=("A" if latest == couple.partner_a_id else "B" if latest else None),
        latest_consecutive_support_count=streak,
    )


def read_love_bank_insights(
    db: Session, *, couple_id: UUID, actor: UUID, days: int = 30,
    include_message: bool = True, now: datetime | None = None,
) -> LoveBankInsights:
    if not 7 <= days <= 90:
        raise ValueError("统计窗口仅支持 7 至 90 天")
    couple = _require_couple(db, couple_id, actor)
    current_time = now or _now()
    if current_time.tzinfo is not None:
        current_time = current_time.astimezone(timezone.utc).replace(tzinfo=None)
    cutoff = current_time - timedelta(days=days)
    valid = _verified_events(db, couple)
    recent = [r for r in valid if r.created_at is not None and cutoff <= r.created_at <= current_time]
    latest, streak = _streak(recent)

    # Based on confirmed support records (not consecutive calendar days or all decisions).
    level, message = None, None
    if include_message and streak >= 5 and latest is not None:
        level = "continued" if streak >= 8 else "gentle"
        if latest == actor:
            message = (
                f"最近 {days} 天内连续 {streak} 次有明确支持方向的决策中，你支持了对方提出的方案。"
                "你自己的想法也值得被认真听见，可以找个轻松的时刻互相聊聊。"
            )
        else:
            message = (
                f"最近 {days} 天内连续 {streak} 次有明确支持方向的决策中，对方支持了你提出的方案。"
                "不妨关心一下对方的想法与感受。"
            )
    return LoveBankInsights(
        couple_id=couple_id,
        window_days=days,
        window_verified_decisions=len(recent),
        window_partner_a_supported_b=sum(r.compromising_user_id == couple.partner_a_id for r in recent),
        window_partner_b_supported_a=sum(r.compromising_user_id == couple.partner_b_id for r in recent),
        latest_supporter=("A" if latest == couple.partner_a_id else "B" if latest else None),
        latest_consecutive_support_count=streak,
        insight_level=level,
        insight_text=message,
    )


def read_love_bank_history(db: Session, *, couple_id: UUID, actor: UUID, limit: int = 10) -> LoveBankHistory:
    if not 1 <= limit <= 20:
        raise ValueError("历史记录数量仅支持 1 至 20")
    couple = _require_couple(db, couple_id, actor)
    events = _verified_events(db, couple)
    items = [
        LoveBankHistoryItem(
            case_id=record.case_id,
            supporter="A" if record.compromising_user_id == couple.partner_a_id else "B",
            supported_partner="B" if record.compromising_user_id == couple.partner_a_id else "A",
            recorded_at=record.created_at,
            confirmed_revision=record.confirmed_revision,
        ) for record in events[:limit]
    ]
    return LoveBankHistory(couple_id=couple_id, total_verified=len(events), items=items)
