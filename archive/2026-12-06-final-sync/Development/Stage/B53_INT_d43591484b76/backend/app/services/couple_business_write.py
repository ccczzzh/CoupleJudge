"""Candidate business writes share the unlink exclusive transaction protocol."""
from contextlib import contextmanager
from contextvars import ContextVar

response_capture = ContextVar("g01_write_response_capture", default=None)
write_abort_check = ContextVar("g01_write_abort_check", default=None)
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Decision
from app.services.couple_access import (
    CurrentCoupleContext,
    G01MembershipConflict,
    G01RelationshipUnavailable,
)

from app.services.couple_access import lock_g01_sqlite_transaction
from app.services.g01_mysql_unlink_scope_stage_v1 import (
    current_couple_for_unlink_write as current_couple_for_write,
    mysql_unlink_write_scope,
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
    A missing transaction lock is a programming error and fails closed.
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


@contextmanager
def business_write_scope(db: Session, actor: UUID, **target):
    """Fresh transaction, lock, verify target, execute, commit or rollback."""
    try:
        dialect = db.get_bind().dialect.name
        if dialect == "mysql":
            with mysql_unlink_write_scope(db, actor):
                current = require_g01_business_write(db, actor, **target)
                capture = response_capture.get()
                if capture is not None: capture(db, actor, current)
                yield current
                check = write_abort_check.get()
                if check is not None: check()
        elif dialect == "sqlite":
            with db.begin():
                lock_g01_sqlite_transaction(db)
                current = require_g01_business_write(db, actor, **target)
                capture = response_capture.get()
                if capture is not None: capture(db, actor, current)
                yield current
                check = write_abort_check.get()
                if check is not None: check()
        else:
            raise RuntimeError("STOP: unsupported business write dialect")
    except G01RelationshipUnavailable as exc:
        raise HTTPException(status_code=404, detail="当前情侣关系不存在") from exc
    except G01MembershipConflict as exc:
        raise HTTPException(status_code=409, detail="当前情侣关系数据异常") from exc
