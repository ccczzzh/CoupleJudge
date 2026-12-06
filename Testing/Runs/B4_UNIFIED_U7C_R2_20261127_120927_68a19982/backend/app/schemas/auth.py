"""Authentication request/response schemas."""
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class WechatLoginInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=128, pattern=r"^\S+$")


class WechatLoginResult(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user_id: UUID
