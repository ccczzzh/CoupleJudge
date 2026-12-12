"""Submit a partner's own candidate proposal for an existing Decision.

Business rule:
  - couples.partner_a_id owns decisions.option_a / reason_a.
  - couples.partner_b_id owns decisions.option_b / reason_b.

The function performs domain-level identity checks; the API layer must obtain
actor_user_id from verified authentication, NEVER from a trusted client field.
Transaction commit is intentionally left to the caller.
"""

from uuid import UUID
from sqlalchemy.orm import Session

from app.models.couple import Couple
from app.models.decision import Decision


def proposal_is_complete(option: str | None, reason: str | None) -> bool:
    return (isinstance(option, str) and bool(option.strip())
            and isinstance(reason, str) and bool(reason.strip()))


def proposals_revealed(decision: Decision) -> bool:
    # Pending/declined or unknown invitations never reveal partner text.
    # None is the existing pre-invitation legacy workflow.
    if decision.invitation_status not in (None, "accepted"):
        return False
    return (proposal_is_complete(decision.option_a, decision.reason_a)
            and proposal_is_complete(decision.option_b, decision.reason_b))


def submit_partner_proposal(
    session: Session, *, case_id: UUID, actor_user_id: UUID, option: str, reason: str | None = None
) -> str:
    """Write only the proposal assigned to the authenticated partner.

    Returns "A" or "B". Until recommendation starts, partners may edit
    their own proposal. No new tables or independent option selection needed.
    """
    if not isinstance(option, str) or not option.strip():
        raise ValueError("方案内容不能为空")
    if reason is not None and not isinstance(reason, str):
        raise ValueError("理由必须为文本或空值")

    decision = session.get(Decision, case_id)
    if decision is None:
        raise ValueError("决策不存在")

    couple = session.get(Couple, decision.couple_id)
    if couple is None:
        raise ValueError("情侣关系不存在")

    if actor_user_id == couple.partner_a_id:
        side = "A"
    elif actor_user_id == couple.partner_b_id:
        side = "B"
    else:
        raise PermissionError("无权提交这对情侣的方案")

    if couple.status != "active":
        raise ValueError("情侣关系当前不可提交方案")
    if decision.invitation_status in ("pending", "declined"):
        raise ValueError("另一半尚未接受邀请，不能提交方案")
    # None is reserved for decisions created before the invitation workflow.
    # New decisions always start as pending and must explicitly be accepted.
    if decision.invitation_status == "accepted" and (
        not isinstance(reason, str) or not reason.strip()
    ):
        raise ValueError("请填写完整的方案和理由")
    if decision.status != "created":
        raise ValueError("只有尚未进入推荐阶段的决策可以修改方案")

    if side == "A":
        decision.option_a = option.strip()
        decision.reason_a = reason.strip() if reason is not None else None
    else:
        decision.option_b = option.strip()
        decision.reason_b = reason.strip() if reason is not None else None
    session.flush()
    return side
