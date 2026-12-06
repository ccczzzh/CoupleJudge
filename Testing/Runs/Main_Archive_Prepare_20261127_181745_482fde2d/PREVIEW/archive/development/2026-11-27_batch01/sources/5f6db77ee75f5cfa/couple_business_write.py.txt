"""G01 fail-closed scope guard for existing *business* write routes.

This guard must be called only after lock_g01_sqlite_transaction(db) as the
first operation inside a new outer transaction. No API endpoint imports it
until the separate B7.1B.2 review completes. SQLite only, no migration.

This helper deliberately does not authorize read operations or alter legacy
service behaviour outside the nine controlled write endpoints.
"""
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Decision
from app.services.couple_access import (
    CurrentCoupleContext,
    G01MembershipConflict,
    G01RelationshipUnavailable,
    current_couple_for_write,
)


def require_g01_business_write(
    db: Session,
    actor: UUID,
    *,
    couple_id: UUID | None = None,
    case_id: UUID | None = None,
) -> CurrentCoupleContext:
    """Enforce *current* active membership, never historical couple ownership.

    Exactly one server-side target is required. ``actor`` comes from verified
    auth, not the client body. For an existing decision, its historical couple
    ID must equal the actor's presently active couple ID.

    404: no current relationship, foreign/old case or couple.
    409: paused relationship or contradictory legacy/membership state.
    A missing SQLite transaction lock is a programming error and fails closed.
    """
    if not isinstance(actor, UUID):
        raise TypeError("G01 business actor must be a server-authenticated UUID")
    if (couple_id is None) == (case_id is None):
        raise TypeError("Exactly one of couple_id and case_id must be provided")
    if couple_id is not None and not isinstance(couple_id, UUID):
        raise TypeError("couple_id must be a UUID")
    if case_id is not None and not isinstance(case_id, UUID):
        raise TypeError("case_id must be a UUID")

    try:
        context = current_couple_for_write(db, actor)
    except G01RelationshipUnavailable as exc:
        raise HTTPException(status_code=404, detail="当前情侣关系不存在") from exc
    except G01MembershipConflict as exc:
        raise HTTPException(status_code=409, detail="当前情侣关系数据异常") from exc

    if context.status != "active":
        raise HTTPException(status_code=409, detail="情侣关系不是活跃状态")

    if couple_id is not None:
        if couple_id != context.couple_id:
            raise HTTPException(status_code=404, detail="情侣关系不存在")
    else:
        decision = db.get(Decision, case_id)
        if decision is None or decision.couple_id != context.couple_id:
            raise HTTPException(status_code=404, detail="决策不存在")

    return context
