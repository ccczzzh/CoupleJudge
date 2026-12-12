"""A correction request for a previously disputed outcome.

expected_revision prevents a stale client from revising an outdated result.
"""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class RevisionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1, strict=True)
    final_choice: Literal["option_a", "option_b", "other", "undecided"]
    other_detail: str | None = Field(default=None, max_length=2000)
    reason: str = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def validate_revision(self):
        self.reason = self.reason.strip()
        if not self.reason:
            raise ValueError("请填写本次更正的原因")
        detail = (self.other_detail or "").strip()
        if self.final_choice == "other" and not detail:
            raise ValueError("其他方案必须填写内容")
        if self.final_choice != "other" and detail:
            raise ValueError("只有其他方案可填写 other_detail")
        self.other_detail = detail or None
        return self
