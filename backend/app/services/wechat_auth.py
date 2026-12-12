"""One-time WeChat code exchange; secrets are read ONLY from server environment."""
import logging
import os

import httpx
from fastapi import HTTPException

WX_CODE_SESSION_URL = "https://api.weixin.qq.com/sns/jscode2session"


def _exclude_code_exchange(record: logging.LogRecord) -> bool:
    # HTTPX logs the full request URL at INFO before raise_for_status().
    # Drop the record itself so structured handlers never receive its URL args.
    return WX_CODE_SESSION_URL not in record.getMessage()


# Install once, without toggling global log levels during concurrent requests.
logging.getLogger("httpx").addFilter(_exclude_code_exchange)


def exchange_wechat_code(code: str) -> str:
    """Return trusted mini-program openid; never return or persist session_key."""
    app_id = os.environ.get("COUPLEJUDGE_WECHAT_APP_ID", "").strip()
    app_secret = os.environ.get("COUPLEJUDGE_WECHAT_APP_SECRET", "").strip()
    if not app_id or not app_secret:
        raise HTTPException(status_code=503, detail="微信登录服务尚未完成配置")
    try:
        response = httpx.get(
            WX_CODE_SESSION_URL,
            params={
                "appid": app_id,
                "secret": app_secret,
                "js_code": code,
                "grant_type": "authorization_code",
            },
            timeout=5.0,
            follow_redirects=False,
        )
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        # Do not log requests: URL query contains AppSecret and one-time code.
        raise HTTPException(status_code=502, detail="微信登录服务暂时不可用，请稍后重试") from None
    if not isinstance(payload, dict) or payload.get("errcode") not in (None, 0):
        raise HTTPException(status_code=401, detail="微信登录凭证无效或已过期，请重新登录")
    openid = payload.get("openid")
    if not isinstance(openid, str) or not (1 <= len(openid) <= 100) or openid.strip() != openid:
        raise HTTPException(status_code=502, detail="微信身份验证返回异常")
    return openid
