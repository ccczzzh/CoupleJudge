"""Authentication request/response schemas."""
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator


class WechatLoginInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=128, pattern=r"^\S+$")
    adult_confirmed: StrictBool

    @field_validator("adult_confirmed")
    @classmethod
    def require_adult_confirmation(cls, value: bool) -> bool:
        if value is not True:
            raise ValueError("必须确认已满18周岁")
        return value


class WechatLoginResult(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user_id: UUID
