"""Schema for recording the *single shared outcome* of a couple decision.

A/B refer to which partner PROPOSED the option, not a vote by the other.
"""
from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, model_validator

Choice = Literal["option_a", "option_b", "other", "undecided"]
RepeatIntent = Literal["yes", "no", "maybe"]


class OutcomeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    final_choice: Choice
    other_detail: str | None = Field(default=None, max_length=2000)
    satisfaction_score: int | None = Field(default=None, ge=1, le=5, strict=True)
    would_repeat: RepeatIntent | None = None
    resolved: bool | None = Field(default=None, strict=True)

    @model_validator(mode="after")
    def check_other_detail(self):
        detail = (self.other_detail or "").strip()
        if self.final_choice == "other":
            if not detail:
                raise ValueError("选择其他方案时必须填写内容")
        elif detail:
            raise ValueError("只有选择其他方案时才能填写 other_detail")
        self.other_detail = detail if detail else None
        return self


class OutcomeResult(BaseModel):
    outcome_revision: int = 1
    case_id: UUID
    final_choice: Choice
    final_decision: str | None
    reported_by: UUID
    completed_at: datetime
    satisfaction_score: int | None
    would_repeat: RepeatIntent | None
    resolved: bool | None
    # The response is a report submitted by one member, NOT mutual confirmation.
    mutually_confirmed: bool = False
