"""Privacy-conscious Love Bank response schemas. No individual satisfaction data."""
from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class LoveBankSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    couple_id: UUID
    verified_decisions: int = Field(ge=0)
    partner_a_supported_b: int = Field(ge=0)
    partner_b_supported_a: int = Field(ge=0)
    latest_supporter: Literal["A", "B"] | None
    latest_consecutive_support_count: int = Field(ge=0)


class LoveBankInsights(BaseModel):
    model_config = ConfigDict(extra="forbid")
    couple_id: UUID
    window_days: int = Field(ge=7, le=90)
    window_verified_decisions: int = Field(ge=0)
    window_partner_a_supported_b: int = Field(ge=0)
    window_partner_b_supported_a: int = Field(ge=0)
    # The streak is based on verified support decisions within the selected window.
    latest_supporter: Literal["A", "B"] | None
    latest_consecutive_support_count: int = Field(ge=0)
    insight_level: Literal["gentle", "continued"] | None
    insight_text: str | None


class LoveBankHistoryItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_id: UUID
    supporter: Literal["A", "B"]
    supported_partner: Literal["A", "B"]
    recorded_at: datetime | None
    confirmed_revision: int = Field(ge=1)


class LoveBankHistory(BaseModel):
    model_config = ConfigDict(extra="forbid")
    couple_id: UUID
    total_verified: int = Field(ge=0)
    items: list[LoveBankHistoryItem]
