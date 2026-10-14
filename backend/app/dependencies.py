"""API dependencies. Authentication is intentionally fail-closed until Step 10.

Do NOT replace this with X-User-Id headers or accept user IDs from client bodies.
Tests may override this dependency with a trusted, synthetic principal.
"""
from uuid import UUID
from fastapi import HTTPException, status


def get_current_user_id() -> UUID:
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="尚未接入微信身份验证，请先完成下一阶段的登录服务",
    )
