"""Step18 deterministic two-sided feasibility checks.

Current self-reported option facts are assessed against *both* partners' limits.
Historical compromises, happiness scores, genders or user identity do not enter.
"""
from app.models import Decision, DecisionConstraint
from app.services.decision_recommendations import RecommendationDraft, detect_category

LABELS = {
    "indoor": "室内", "outdoor": "室外", "quiet": "安静", "vegetarian": "素食选项",
    "wheelchair_accessible": "无障碍", "public_transport": "公共交通可达", "pet_friendly": "宠物友好",
}


def formulate_structured_recommendation(decision: Decision,
                                          rows: dict[str, DecisionConstraint]) -> RecommendationDraft:
    if set(rows) != {"A", "B"}:
        raise ValueError("双方均需提交各自的结构化条件后，才能进行 V2 推荐")
    a, b = rows["A"], rows["B"]
    category = detect_category(decision.decision_type, decision.title)
    budgets = [r for r in (a, b) if r.budget_max_minor is not None]
    if budgets:
        if a.option_cost_minor is None or b.option_cost_minor is None:
            raise ValueError("有预算限制时，请双方分别填写自己方案的估计费用")
        if a.currency is None or b.currency is None or any(r.currency != a.currency for r in budgets):
            raise ValueError("预算与两种方案的费用必须采用同一种币种；请双方先统一币种")
    if (a.available_minutes is not None or b.available_minutes is not None) and (
            a.option_minutes is None or b.option_minutes is None):
        raise ValueError("有可用时间限制时，请双方分别填写自己方案的预计时长")

    def assess(option: DecisionConstraint, side: str) -> list[str]:
        issues = []
        for partner in (a, b):
            person = partner.side
            if partner.budget_max_minor is not None and option.option_cost_minor > partner.budget_max_minor:
                issues.append(f"{side} 方案的估计费用超过 Partner {person} 填写的预算上限")
            if partner.available_minutes is not None and option.option_minutes > partner.available_minutes:
                issues.append(f"{side} 方案的预计时长超过 Partner {person} 的可用时间")
            missing = set(partner.required_features) - set(option.offered_features)
            if missing:
                names = "、".join(LABELS[t] for t in sorted(missing))
                issues.append(f"{side} 方案尚未声明满足 Partner {person} 的必要条件：{names}")
        return issues

    issues_a, issues_b = assess(a, "A"), assess(b, "B")
    assumptions = ("依据双方自行填写的费用、时间及条件标签进行规则比较，信息未经核实；"
                   "不参考爱情银行、历史让步、私人满意度或性别。最终仍由双方自主决定。")
    if not issues_a and issues_b:
        return RecommendationDraft(
            category=category, strategy="option_a_feasible",
            recommendation="按目前填写的条件，A 方案满足双方约束，可优先讨论采用 A；B 方案仍有待解决的限制。",
            recommendation_reason="；".join(issues_b) + "。" + assumptions, rule_version="rules-v2")
    if not issues_b and issues_a:
        return RecommendationDraft(
            category=category, strategy="option_b_feasible",
            recommendation="按目前填写的条件，B 方案满足双方约束，可优先讨论采用 B；A 方案仍有待解决的限制。",
            recommendation_reason="；".join(issues_a) + "。" + assumptions, rule_version="rules-v2")
    if issues_a and issues_b:
        return RecommendationDraft(
            category=category, strategy="neither_feasible",
            recommendation="两种方案均存在尚未满足的条件，建议调整预算或时间，或一起提出第三种选择。",
            recommendation_reason="；".join(issues_a + issues_b) + "。" + assumptions, rule_version="rules-v2")
    # Both satisfy all declared constraints; this is NOT evidence that either partner should give way.
    shared = " ".join((decision.option_a or "").split()).casefold() == " ".join((decision.option_b or "").split()).casefold()
    return RecommendationDraft(
        category=category, strategy="shared_choice" if shared else "both_feasible",
        recommendation=("双方方案相同，且按当前填写的条件均可行；请共同确认现实安排。" if shared
                        else "按目前填写的条件，两种方案都满足双方限制；请根据个人偏好共同选择，也可提出折中方案。"),
        recommendation_reason=assumptions, rule_version="rules-v2")
