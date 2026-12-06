"""Public API payloads; NEVER accept an actor user_id from the client."""
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class InviteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ttl_minutes: int = Field(default=30, ge=5, le=1440, strict=True)


class InviteCode(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=12, max_length=12)


class InviteResult(BaseModel):
    code: str
    expires_in_minutes: int


class CoupleResult(BaseModel):
    couple_id: UUID
    partner_a_id: UUID
    partner_b_id: UUID
    status: str
