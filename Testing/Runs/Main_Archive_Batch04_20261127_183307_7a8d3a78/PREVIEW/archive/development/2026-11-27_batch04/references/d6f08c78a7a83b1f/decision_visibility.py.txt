"""Privacy gate for two independent partner proposals (response-time redaction).

Only the public submission *status* is shared before both complete submissions.
The authenticated member may always read their own saved text through the
existing couple-membership and relationship-status guards.
"""
from typing import Protocol


class ProposalLike(Protocol):
    invitation_status: str | None
    option_a: str | None
    reason_a: str | None
    option_b: str | None
    reason_b: str | None


def proposal_is_complete(option: str | None, reason: str | None) -> bool:
    return (isinstance(option, str) and bool(option.strip())
            and isinstance(reason, str) and bool(reason.strip()))


def proposals_revealed(decision: ProposalLike) -> bool:
    # Never publish stale data on an invitation that has not been accepted.
    if decision.invitation_status in ("pending", "declined"):
        return False
    return (proposal_is_complete(decision.option_a, decision.reason_a)
            and proposal_is_complete(decision.option_b, decision.reason_b))
