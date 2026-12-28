"""WeChat mini-program login and current-session logout."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user_id, require_bearer_token
from app.models import AuthSession, CurrentCoupleMembership, User
from app.schemas.auth import WechatLoginInput, WechatLoginResult
from app.services.wechat_auth import exchange_wechat_code
from app.services.couple_access import lock_g01_sqlite_transaction

router = APIRouter(prefix="/auth", tags=["auth"])
SESSION_TTL_SECONDS = 24 * 60 * 60


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def wechat_login(payload: WechatLoginInput, db: Session = Depends(get_db)):
    # Exchange outside the database transaction; never treat code as an openid.
    openid = exchange_wechat_code(payload.code)
    now = _utc_now()
    token = secrets.token_urlsafe(32)
    digest = sha256(token.encode("ascii")).hexdigest()
    with db.begin():
        # Serialize session issuance with account closure and re-registration.
        dialect = db.get_bind().dialect.name
        if dialect == "sqlite":
            lock_g01_sqlite_transaction(db)
        elif dialect != "mysql" or db.connection().get_isolation_level().upper() != "READ COMMITTED":
            raise HTTPException(status_code=503, detail="登录暂不可用")
        query = select(User).where(User.wechat_openid == openid).with_for_update()
        user = db.scalar(query)
        if user is None:
            # Simultaneous logins are resolved by the DB unique OpenID constraint.
            try:
                with db.begin_nested():
                    user = User(user_name="微信用户", wechat_openid=openid,
                                created_at=now, last_login_at=now)
                    db.add(user)
                    db.flush()
            except IntegrityError:
                user = db.scalar(query)
                if user is None:
                    raise HTTPException(status_code=503, detail="登录繁忙，请稍后再试")
        if user.closed_at is not None:
            if payload.register_new is not True:
                raise HTTPException(status_code=409, detail="账户已注销")
            if (user.closed_wechat_openid is not None or user.is_couple_linked is not False
                    or db.get(CurrentCoupleMembership, user.user_id) is not None
                    or db.scalar(select(AuthSession.session_id).where(
                        AuthSession.user_id == user.user_id,
                        AuthSession.revoked_at.is_(None)).limit(1)) is not None):
                raise HTTPException(status_code=409, detail="账户状态异常")
            # The old UUID, relationships and records remain historical. Only
            # move the existing identity, then create a distinct user atomically.
            user.closed_wechat_openid = user.wechat_openid
            user.wechat_openid = None
            db.flush()
            user = User(user_name="微信用户", wechat_openid=openid,
                        created_at=now, last_login_at=now)
            db.add(user)
            db.flush()
        elif user.closed_wechat_openid is not None:
            raise HTTPException(status_code=409, detail="账户状态异常")
        user.last_login_at = now
        db.add(AuthSession(user_id=user.user_id, token_hash=digest,
                           created_at=now, expires_at=now + timedelta(seconds=SESSION_TTL_SECONDS)))
        db.flush()
        uid = user.user_id
    return WechatLoginResult(access_token=token, expires_in=SESSION_TTL_SECONDS, user_id=uid)


def logout(
    token: str = Depends(require_bearer_token),
    actor=Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    digest = sha256(token.encode("ascii")).hexdigest()
    with db.begin():
        db.execute(update(AuthSession).where(
            AuthSession.token_hash == digest, AuthSession.user_id == actor,
            AuthSession.revoked_at.is_(None),
        ).values(revoked_at=_utc_now()))
    return None
