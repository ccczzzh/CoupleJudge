"""Verified opaque bearer sessions. Never trust client-supplied user IDs."""
from datetime import datetime, timezone
from hashlib import sha256
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select

from app.database import _session_factory
from app import maintenance_admission as admission
from app.models import AuthSession, User


def require_bearer_token(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="请先登录",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = authorization[7:]
    # tokens are URL-safe random strings of a fixed length, issued by this backend
    if len(token) != 43 or not all(c.isalnum() or c in "-_" for c in token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录凭证无效",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return token


def get_current_user_id(token: str = Depends(require_bearer_token)) -> UUID:
    """Resolve session in an independent, short-lived DB session.

    Keeping this separate from endpoint get_db prevents SQLAlchemy's SELECT
    implicit transaction from conflicting with existing `with db.begin()` APIs.
    Tests can still override this dependency with a synthetic principal.
    """
    digest = sha256(token.encode("ascii")).hexdigest()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    # Auth has a distinct admission/Drain lifecycle from business get_db.
    # Until a real coordinator exists, even valid-looking tokens cannot
    # trigger authentication DB access.
    with admission.admitted_session("auth"):
        factory = _session_factory()
        with factory() as db:
            session = db.scalar(select(AuthSession).where(AuthSession.token_hash == digest))
            if (session is not None and session.revoked_at is None and session.expires_at > now
                    and db.get(User, session.user_id) is not None):
                return session.user_id
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="登录已失效，请重新登录",
        headers={"WWW-Authenticate": "Bearer"},
    )
