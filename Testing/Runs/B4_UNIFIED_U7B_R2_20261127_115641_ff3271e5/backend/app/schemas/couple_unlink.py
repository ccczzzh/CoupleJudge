"""G01 request/response contracts; actor identity always comes from Bearer auth.

The actual routes, recent authentication proof and server-side idempotency
header checks are added separately after security design review.
"""
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class UnlinkRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirm: bool = Field(strict=True)

    @model_validator(mode="after")
    def require_confirmation(self):
        if not self.confirm:
            raise ValueError("请确认正常解绑申请")
        return self


class UnlinkRespondInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["accept", "reject"]
    confirm: bool | None = Field(default=None, strict=True)

    @model_validator(mode="after")
    def require_confirmation_for_accept(self):
        if self.action == "accept" and self.confirm is not True:
            raise ValueError("接受解绑必须二次确认")
        return self


class UnlinkSafetyExitInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirm: bool = Field(strict=True)

    @model_validator(mode="after")
    def require_confirmation(self):
        if not self.confirm:
            raise ValueError("安全退出必须二次确认")
        return self


class UnlinkRequestResult(BaseModel):
    request_id: UUID
    status: Literal[
        "pending", "accepted", "rejected", "cancelled", "expired", "superseded"
    ]
    expires_at: datetime
    requester_is_me: bool
    can_respond: bool


class UnlinkResult(BaseModel):
    status: Literal["unlinked"]
    method: Literal["mutual", "safety"]
    unlinked_at: datetime
