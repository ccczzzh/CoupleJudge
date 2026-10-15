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
from app.models import AuthSession, User
from app.schemas.auth import WechatLoginInput, WechatLoginResult
from app.services.wechat_auth import exchange_wechat_code

router = APIRouter(prefix="/auth", tags=["auth"])
SESSION_TTL_SECONDS = 24 * 60 * 60


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


@router.post("/wechat/login", response_model=WechatLoginResult)
def wechat_login(payload: WechatLoginInput, db: Session = Depends(get_db)):
    # Exchange outside the database transaction; never treat code as an openid.
    openid = exchange_wechat_code(payload.code)
    now = _utc_now()
    token = secrets.token_urlsafe(32)
    digest = sha256(token.encode("ascii")).hexdigest()
    with db.begin():
        user = db.scalar(select(User).where(User.wechat_openid == openid))
        if user is None:
            # Simultaneous logins are resolved by the DB unique OpenID constraint.
            try:
                with db.begin_nested():
                    user = User(user_name="微信用户", wechat_openid=openid,
                                created_at=now, last_login_at=now)
                    db.add(user)
                    db.flush()
            except IntegrityError:
                user = db.scalar(select(User).where(User.wechat_openid == openid))
                if user is None:
                    raise HTTPException(status_code=503, detail="登录繁忙，请稍后再试")
        user.last_login_at = now
        db.add(AuthSession(user_id=user.user_id, token_hash=digest,
                           created_at=now, expires_at=now + timedelta(seconds=SESSION_TTL_SECONDS)))
        db.flush()
        uid = user.user_id
    return WechatLoginResult(access_token=token, expires_in=SESSION_TTL_SECONDS, user_id=uid)


@router.post("/logout", status_code=204)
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
