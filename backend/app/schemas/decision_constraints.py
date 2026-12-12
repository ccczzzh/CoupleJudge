"""Strict per-partner structured constraints; monetary values are minor units.

Only after both condition records are saved and both proposals complete may
partners read each other's values. Submission flags remain visible.
"""
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, model_validator

Feature = Literal[
    "indoor", "outdoor", "quiet", "vegetarian", "wheelchair_accessible",
    "public_transport", "pet_friendly",
]
Currency = Literal["CNY", "GBP", "USD", "EUR"]


class ConstraintInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    budget_max_minor: int | None = Field(default=None, ge=0, le=1_000_000_000, strict=True)
    available_minutes: int | None = Field(default=None, ge=1, le=10_080, strict=True)
    required_features: list[Feature] = Field(default_factory=list, max_length=7)
    option_cost_minor: int | None = Field(default=None, ge=0, le=1_000_000_000, strict=True)
    option_minutes: int | None = Field(default=None, ge=1, le=10_080, strict=True)
    offered_features: list[Feature] = Field(default_factory=list, max_length=7)
    currency: Currency | None = None

    @model_validator(mode="after")
    def ensure_coherent(self):
        if self.currency is None and (self.budget_max_minor is not None or self.option_cost_minor is not None):
            raise ValueError("填写预算或方案费用时必须提供 currency（CNY/GBP/USD/EUR）")
        if self.currency is not None and self.budget_max_minor is None and self.option_cost_minor is None:
            raise ValueError("未填写任何金额时不需要 currency")
        if len(self.required_features) != len(set(self.required_features)):
            raise ValueError("required_features 不允许重复")
        if len(self.offered_features) != len(set(self.offered_features)):
            raise ValueError("offered_features 不允许重复")
        return self


class ConstraintResult(ConstraintInput):
    case_id: UUID
    side: Literal["A", "B"]
    submitted_by: UUID


class ConstraintsOverview(BaseModel):
    case_id: UUID
    partner_a: ConstraintResult | None
    partner_b: ConstraintResult | None
    partner_a_saved: bool
    partner_b_saved: bool
    editable: bool
