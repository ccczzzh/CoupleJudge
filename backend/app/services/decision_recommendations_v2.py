"""Structured decision advice: draw one discussion suggestion, do not impose vetoes.

A/B are proposer roles, not a measure of who's right. Any stated budget,
travel/time and feature limits are advisory; a selected option may need work.
The *caller* routes safety cases away before invoking this function. We also
check safety here as defense in depth. Existing saved recommendations are not
redrawn, and no relationship history or private feedback is used.
"""

from app.models import Decision, DecisionConstraint
from app.services.decision_recommendations import (
    RecommendationDraft,
    detect_category,
    formulate_recommendation,
    safety_signal,
)
from app.services.keyword_weighted_random import (
    draw_recommendation,
    probabilities,
    score_proposal,
)

# Change the version because V2 used to give deterministic feasibility advice.
# Previous results retain their persisted rule_version/recommendation unchanged.
RULE_VERSION = "rules-v2.1-random"

LABELS = {
    "indoor": "室内", "outdoor": "室外", "quiet": "安静", "vegetarian": "素食选项",
    "wheelchair_accessible": "无障碍", "public_transport": "公共交通可达", "pet_friendly": "宠物友好",
}


def formulate_structured_recommendation(
    decision: Decision, rows: dict[str, DecisionConstraint]
) -> RecommendationDraft:
    """Keep structured checks, but draw a recommendation even when unmet.

    A/B must both provide their constraint rows under the current V2 API.
    Missing numeric data or mismatched currencies remain validation errors,
    since they prevent a reliable comparison. Once comparable, neither
    constraint failures nor feasibility classifications veto the random draw.
    """
    # Defensive priority; normal production caller does this first too.
    if safety_signal(decision):
        return formulate_recommendation(decision)

    if set(rows) != {"A", "B"}:
        raise ValueError("双方均需提交各自的结构化条件后，才能进行 V2 推荐")

    a, b = rows["A"], rows["B"]
    category = detect_category(decision.decision_type, decision.title)
    budgets = [row for row in (a, b) if row.budget_max_minor is not None]
    if budgets:
        if a.option_cost_minor is None or b.option_cost_minor is None:
            raise ValueError("有预算限制时，请双方分别填写自己方案的估计费用")
        if (a.currency is None or b.currency is None or
                any(row.currency != a.currency for row in budgets) or
                a.currency != b.currency):
            raise ValueError("预算与两种方案的费用必须采用同一种币种；请双方先统一币种")
    if (a.available_minutes is not None or b.available_minutes is not None) and (
        a.option_minutes is None or b.option_minutes is None
    ):
        raise ValueError("有可用时间限制时，请双方分别填写自己方案的预计时长")

    def assess(option: DecisionConstraint, side: str) -> list[str]:
        issues: list[str] = []
        for partner in (a, b):
            person = partner.side
            if (partner.budget_max_minor is not None and
                    option.option_cost_minor is not None and
                    option.option_cost_minor > partner.budget_max_minor):
                issues.append(f"{side} 方案的预计费用超过 {person} 方预算上限")
            if (partner.available_minutes is not None and
                    option.option_minutes is not None and
                    option.option_minutes > partner.available_minutes):
                issues.append(f"{side} 方案的预计耗时超过 {person} 方可用时间")
            missing = set(partner.required_features) - set(option.offered_features)
            if missing:
                names = "、".join(LABELS[tag] for tag in sorted(missing))
                issues.append(f"{side} 方案尚未声明满足 {person} 方的必要条件：{names}")
        return issues

    issues_a, issues_b = assess(a, "A"), assess(b, "B")
    option_a = (decision.option_a or "").strip()
    option_b = (decision.option_b or "").strip()

    # Identical proposals do not need a pretend A/B winner.
    if " ".join(option_a.split()).casefold() == " ".join(option_b.split()).casefold():
        notes = "；".join(issues_a) if issues_a else "当前提交的条件下未发现冲突"
        return RecommendationDraft(
            category=category,
            strategy="shared_choice",
            recommendation=(
                f"双方提出的是同一个方案：{option_a}。"
                + ("仍有条件需要核对或调整，" if issues_a else "")
                + "请一起确认实际安排。"
            ),
            recommendation_reason=(
                f"按方案文字识别为共同选择。条件提醒：{notes}。"
                "条件信息均由双方填写，尚未经核实；安全风险案例不在此规则中随机推荐。"
            ),
            rule_version=RULE_VERSION,
        )

    # Strategy continues to describe the constraint assessment for API
    # compatibility. It is NOT the selected winner; recommendation text
    # explicitly records the sampled option instead.
    if not issues_a and issues_b:
        strategy = "option_a_feasible"
    elif not issues_b and issues_a:
        strategy = "option_b_feasible"
    elif issues_a and issues_b:
        strategy = "neither_feasible"
    else:
        strategy = "both_feasible"

    score_a = score_proposal(option_a, decision.reason_a or "")
    score_b = score_proposal(option_b, decision.reason_b or "")
    p_a, p_b = probabilities(score_a, score_b)
    selected = draw_recommendation(score_a, score_b)
    selected_text = option_a if selected == "A" else option_b
    selected_issues = issues_a if selected == "A" else issues_b

    if selected_issues:
        warning = "提醒：这个方案目前有未满足的条件，请先核对并调整预算、时间或必要安排。"
    else:
        warning = "按目前填写的信息，暂未发现这个方案违反双方条件；仍请核实实际安排。"

    def describe(side: str, issues: list[str]) -> str:
        return f"{side} 方案：" + ("；".join(issues) if issues else "暂未发现条件冲突")

    return RecommendationDraft(
        category=category,
        strategy=strategy,
        recommendation=(
            f"本次随机抽中了方案 {selected}：{selected_text}。"
            f"{warning}这只是一份讨论建议，最终由双方自行决定并确认。"
        ),
        recommendation_reason=(
            f"本次沿用关键词加权随机抽取，A 的概率 {p_a:.2%}，B 的概率 {p_b:.2%}；"
            f"{describe('A', issues_a)}；{describe('B', issues_b)}。"
            "未满足的条件不会自动淘汰方案，也没有用于调整本次随机权重。"
            "方案费用、耗时和条件均由双方自行填写，尚未经核实；"
            "不根据性别、历史让步或私人满意度决定结果。"
        ),
        rule_version=RULE_VERSION,
    )
