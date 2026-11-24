from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class DecisionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    couple_id: UUID
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=4000)
    decision_type: str | None = Field(default=None, max_length=50)


class InvitationRespond(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: str = Field(pattern="^(accept|decline)$")


class InvitationResponse(BaseModel):
    case_id: UUID
    invitation_status: str


class PendingInvitations(BaseModel):
    invitations: list["DecisionResult"]


class ProposalInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    option: str = Field(min_length=1, max_length=2000)
    reason: str | None = Field(default=None, max_length=4000)


class DecisionResult(BaseModel):
    case_id: UUID
    couple_id: UUID
    created_by: UUID
    title: str
    description: str | None
    status: str
    invitation_status: str | None = None
    option_a: str | None
    reason_a: str | None
    option_b: str | None
    reason_b: str | None
    # False: other partner's saved text is redacted from this response.
    proposals_revealed: bool = False


class ProposalResult(BaseModel):
    side: str
    decision: DecisionResult
