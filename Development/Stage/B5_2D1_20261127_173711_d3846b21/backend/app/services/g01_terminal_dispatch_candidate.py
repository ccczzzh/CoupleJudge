"""Stage-only unified G01 first-write / terminal-retry dispatcher.

NOT registered in app.main. NOT deployable.
One-time WeChat exchange must happen before calling this helper.
The HTTP route must resolve actor and Bearer server-side.
"""

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Couple

from contextlib import contextmanager
from datetime import datetime
from typing import Literal
from pydantic import BaseModel
from app.services.couple_access import lock_g01_sqlite_transaction
from app.services.g01_mysql_unlink_scope_stage_v1 import current_couple_for_unlink_write
from app.services.couple_unlink import _key_digest

class G01ActionResult(BaseModel):
    status: Literal["unlinked"]
    request_id: UUID | None = None
    method: Literal["mutual", "safety"]
    unlinked_at: datetime
    replayed: bool

@contextmanager
def sqlite_scope(session, actor):
    with session.begin():
        lock_g01_sqlite_transaction(session)
        current_couple_for_unlink_write(session, actor)
        yield

from app.services import g01_recent_auth as recent
from app.services.couple_access import G01RelationshipUnavailable
from app.services.couple_unlink import (
    respond_unlink_request,
    safety_exit,
)
from app.services.g01_terminal_replay_candidate import (
    replay_terminal_unlink_operation,
)
from app.services.g01_mysql_unlink_scope_stage_v1 import (
    mysql_unlink_write_scope,
)


def dispatch_unlink_first_or_retry(
    session: Session,
    *,
    actor: UUID,
    bearer_token: str,
    proof: recent.G01WechatProof,
    action: str,
    idempotency_key: str,
    confirm: bool,
    request_id: UUID | None = None,
) -> G01ActionResult:
    """Perform first terminal write or return an authorized retry receipt.

    No transaction-external lookup chooses the path.

    First write: V2 exclusive current-couple scope, with fresh authentication.

    Historical retry: only if active scope was never entered, using a
    NEW Session. The replay service locks the actor's User row and
    revalidates Bearer + WeChat proof before reading historical records.
    """
    if not isinstance(session, Session):
        raise TypeError("SQLAlchemy Session required")

    dialect = session.get_bind().dialect.name
    if dialect not in ("sqlite", "mysql"):
        raise RuntimeError("STOP: unsupported terminal dialect")

    if not isinstance(actor, UUID):
        raise TypeError("Server-authenticated actor UUID required")

    if type(action) is not str or action not in ("safety_exit", "accept"):
        raise ValueError("Unsupported terminal G01 action")

    if type(confirm) is not bool or confirm is not True:
        raise HTTPException(
            status_code=400,
            detail="需要明确确认解绑",
        )

    if action == "accept" and not isinstance(request_id, UUID):
        raise ValueError("Original request UUID required")

    if action == "safety_exit" and request_id is not None:
        raise ValueError("Safety exit must not contain a request ID")

    _key_digest(idempotency_key)
    key = idempotency_key

    proof_operation = (
        "unlink_safety_exit"
        if action == "safety_exit"
        else "unlink_request_accept"
    )

    if (
        not isinstance(proof, recent.G01WechatProof)
        or proof.operation != proof_operation
    ):
        raise HTTPException(
            status_code=403,
            detail="身份确认不适用于此操作",
        )

    active_scope_entered = False

    try:
        with (sqlite_scope(session, actor) if dialect == "sqlite" else mysql_unlink_write_scope(session, actor)):
            active_scope_entered = True

            recent.require_g01_recent_auth(
                session,
                actor=actor,
                bearer_token=bearer_token,
                proof=proof,
                operation=proof_operation,
            )

            if action == "safety_exit":
                result = safety_exit(
                    session,
                    actor=actor,
                    idempotency_key=key,
                    confirm=True,
                )
            else:
                result = respond_unlink_request(
                    session,
                    actor=actor,
                    request_id=request_id,
                    action="accept",
                    confirm=True,
                    idempotency_key=key,
                )

            # Read the actual persisted MySQL timestamp before commit.
            # DATETIME(0) may discard fractional seconds from result.
            session.flush()

            persisted_unlinked_at = session.scalar(
                select(Couple.unlinked_at).where(
                    Couple.couple_id == result.couple_id
                )
            )

            if persisted_unlinked_at is None:
                raise RuntimeError(
                    "STOP: missing persisted unlink timestamp"
                )

            couple = session.get(Couple, result.couple_id)
            expected_method = "safety" if action == "safety_exit" else "mutual"
            if (result.status != "unlinked" or result.method != expected_method
                or couple is None or couple.status != "unlinked" or couple.unlink_method != expected_method
                or result.replayed):
                raise RuntimeError("STOP: inconsistent first terminal result")
            response = G01ActionResult(status="unlinked", request_id=result.request_id,
                method=expected_method, unlinked_at=persisted_unlinked_at, replayed=False)

        return response

    except G01RelationshipUnavailable:
        if active_scope_entered:
            # An active mutation encountered a relationship error.
            # Never reinterpret that error as a historical replay.
            raise

    # The missing-current-couple case starts a separate fresh Session.
    # Its own actor-row lock decides whether a replay is still allowed.
    # The failed active attempt must have rolled back before this point.
    with Session(bind=session.get_bind()) as historical_session:

        historical_result = replay_terminal_unlink_operation(
            historical_session,
            actor=actor,
            operation=(
                "safety_exit"
                if action == "safety_exit"
                else "respond"
            ),
            idempotency_key=key,
            confirm=True,
            request_id=request_id,
            bearer_token=bearer_token,
            proof=proof,
        )

    if (
        historical_result.status != "unlinked"
        or historical_result.method
        != ("safety" if action == "safety_exit" else "mutual")
        or historical_result.replayed is not True
        or historical_result.unlinked_at is None
    ):
        raise RuntimeError(
            "STOP: invalid historical terminal receipt"
        )

    return G01ActionResult(
        status="unlinked",
        request_id=historical_result.request_id,
        method=historical_result.method,
        unlinked_at=historical_result.unlinked_at,
        replayed=True,
    )