"""Authentication request/response schemas."""
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator


class WechatLoginInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=128, pattern=r"^\S+$")
    adult_confirmed: StrictBool
    register_new: StrictBool = False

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


class AccountIdentityInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=128, pattern=r"^\S+$", repr=False)


class AccountCloseInput(AccountIdentityInput):
    target_user_id: UUID
    confirm: StrictBool

    @field_validator("confirm")
    @classmethod
    def require_confirmation(cls, value: bool) -> bool:
        if value is not True:
            raise ValueError("必须明确确认注销")
        return value


class AccountClosureTarget(BaseModel):
    user_id: UUID
    status: Literal["active", "closed"]


class AccountClosureResult(BaseModel):
    user_id: UUID
    status: Literal["closed"] = "closed"
