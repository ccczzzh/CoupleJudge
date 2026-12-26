"""Two separate, per-user submissions: confirmation and subjective feedback."""
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ConfirmationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int | None = Field(default=None, ge=1, strict=True)
    confirmation: Literal["confirmed", "disputed"]


class FeedbackInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int | None = Field(default=None, ge=1, strict=True)
    satisfaction_score: int = Field(ge=1, le=5, strict=True)
    would_repeat: Literal["yes", "no", "maybe"] | None = None
    resolved: bool | None = Field(default=None, strict=True)


class MyFeedback(BaseModel):
    satisfaction_score: int
    would_repeat: Literal["yes", "no", "maybe"] | None
    resolved: bool | None
    submitted_at: datetime


class ReviewSummary(BaseModel):
    outcome_revision: int = 1
    case_id: UUID
    final_choice: Literal["option_a", "option_b", "other", "undecided"]
    reported_by: UUID
    my_confirmation: Literal["confirmed", "disputed"] | None
    my_feedback: MyFeedback | None
    confirmation_count: int
    disputed_count: int
    mutually_confirmed: bool
    # Partner's private feedback and submission status are deliberately NOT included.
