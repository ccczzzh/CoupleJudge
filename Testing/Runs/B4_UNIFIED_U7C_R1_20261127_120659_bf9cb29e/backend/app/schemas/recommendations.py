"""Read-only response model for V1 deterministic recommendation templates."""
from typing import Literal
from uuid import UUID
from pydantic import BaseModel


class RecommendationResult(BaseModel):
    case_id: UUID
    status: str
    category: str
    
    strategy: Literal[
        "shared_choice",
        "guided_compromise",
        "safety_support",
        "option_a_feasible",
        "option_b_feasible",
        "both_feasible",
        "neither_feasible",
        "keyword_weighted_random",
    ]

    recommendation: str
    recommendation_reason: str
    rule_version: str = "rules-v1"
