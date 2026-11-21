"""CoupleJudge explainable recommendation strategies (templates + keyword lottery).

Partner A proposes Option A and Partner B proposes Option B.
No relationship history, compromise record, private feedback, or arbitrary
client-supplied identity influences the recommendation. Scoring uses only the
current case proposals and reasons, not objective correctness.

Callers own the database transaction. Never make outbound API calls here.
"""
from dataclasses import dataclass
import re
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import Couple, Decision
from app.services.couple_access import require_g01_shared_read
from app.services.decision_constraints import rows_for_case
from app.services.keyword_weighted_random import (
    RULE_VERSION as KEYWORD_RULE_VERSION,
    score_proposal, probabilities, draw_recommendation,
)

RULE_VERSION = "rules-v1"

# Explicitly supplied decision_type is preferred. Fallback detects only clearly
# named categories in the title; do NOT pretend to understand free-text reasons.
CATEGORY_ALIASES = {
    "food": "food", "吃饭": "food", "餐饮": "food", "美食": "food",
    "travel": "travel", "旅行": "travel", "旅游": "travel", "出行": "travel",
    "dating": "dating", "date": "dating", "约会": "dating",
    "finance": "finance", "budget": "finance", "财务": "finance", "消费": "finance", "购物": "finance",
    "time": "time", "time management": "time", "时间": "time", "日程": "time",
    "family": "family", "家庭": "family", "家务": "family",
    "entertainment": "entertainment", "娱乐": "entertainment", "电影": "entertainment",
    "long distance": "long_distance", "long_distance": "long_distance", "异地": "long_distance",
}
CATEGORY_KEYWORDS = (
    ("food", ("吃", "火锅", "烧烤", "餐厅", "晚饭", "午饭")),
    ("travel", ("旅游", "旅行", "出游", "出行", "度假")),
    ("finance", ("存钱", "预算", "买", "消费")),
    ("time", ("时间", "日程", "周末安排")),
    ("dating", ("约会",)),
    ("family", ("家庭", "家务")),
    ("entertainment", ("电影", "游戏", "演出")),
    ("long_distance", ("异地",)),
)

# Safety checks remain deterministic keyword/rule checks, NOT a semantic model.
# Err on the side of flagging credible danger. Narrow exceptions below only
# prevent a few unambiguous false positives; they are not general exemptions.
SAFETY_RULE_VERSION = "rules-v1.1-safety"
SAFETY_MARKERS = ("家暴", "殴打", "打我", "被打", "威胁", "跟踪", "强迫", "逼迫", "伤害自己", "伤害对方")

# Restrictions involving leaving home, seeing others or contacting family can
# signal coercive control without using words such as "威胁" or "强迫".
COERCION_PATTERNS = (
    re.compile(r"(?:不让|不准|不许|不允许|禁止)(?:我|我们)(?:出门|出去|外出|离开|回家|见朋友|见家人|联系朋友|联系家人|给家人打电话)"),
    re.compile(r"(?:限制|阻止)(?:我|我们)(?:出门|外出|离开|回家|人身自由|联系朋友|联系家人)"),
    re.compile(r"(?:把|将)(?:我|我们)(?:关在|锁在)(?:家里|房间|屋里|屋内|室内)"),
)

# Ignore only the *matched words* of explicit denials, not the entire field.
# Another clause or safety marker must still trigger the safety route.
DOUBLE_NEGATED_THREAT = re.compile(
    r"(?:不是|并非|不可能|不能说|无法说)(?:完全)?(?:没有人|没人|无人|没有)(?:任何)?威胁"
)
SIMPLE_THREAT_DENIAL = re.compile(
    r"(?:并)?(?:没有人|没人|无人)(?:在)?威胁(?:我|我们|他|她|任何人)?"
    r"|(?:我|我们|他|她)(?:并没有|没有|从未|从没)(?:受到|遭到|被)?(?:任何)?威胁"
    r"|(?:没有|不存在)(?:任何)?威胁"
)

SENTENCE_SPLIT = re.compile(r"[，,。！？!?；;\r\n]+|(?:但是|不过|然而|可是|却|但)")
MEDIA_WORDS = ("电影", "影片", "电视剧", "剧本", "小说", "漫画", "剧情")
MEDIA_CONTEXT_STARTS = ("想看", "要看", "看一部", "看部", "看电影", "推荐", "讨论", "选择", "挑选", "研究", "电影", "影片", "电视剧", "剧本", "小说", "漫画", "这部", "一部")
PERSONAL_THREAT_WORDS = ("威胁我", "威胁我们", "威胁你", "被威胁", "受到威胁", "有人威胁", "威胁要", "威胁说")


def _fictional_threat_reference(clause: str) -> bool:
    """Recognise limited media-topic uses of '威胁', not real-world reports."""
    text = clause.strip()
    return (
        any(text.startswith(prefix) for prefix in MEDIA_CONTEXT_STARTS)
        and any(word in text for word in MEDIA_WORDS)
        and not any(word in text for word in PERSONAL_THREAT_WORDS)
    )


def _clause_has_safety_signal(clause: str) -> bool:
    text = clause.strip()
    if not text:
        return False
    # Control signals and stronger safety markers always take priority.
    if any(pattern.search(text) for pattern in COERCION_PATTERNS):
        return True
    strong_markers = tuple(marker for marker in SAFETY_MARKERS if marker != "威胁")
    if any(marker in text for marker in strong_markers):
        return True
    if "威胁" not in text:
        return False
    # "不是没有人威胁我" is an assertion of risk, not a denial.
    if DOUBLE_NEGATED_THREAT.search(text):
        return True
    # A limited exception for unequivocally fictional *topic* discussions.
    # Not an exemption for personal claims or other danger words.
    if _fictional_threat_reference(text):
        return False
    # Remove precisely the explicit denial; a second threat still matches.
    remainder = SIMPLE_THREAT_DENIAL.sub("", text)
    return "威胁" in remainder


def safety_signal(decision: Decision) -> bool:
    """Detect clear safety warning signs across current-case text fields.

    This is conservative pattern matching, not factual verification. Evaluate
    fields and clauses independently so one denial cannot mask another risk.
    """
    fields = (
        decision.title, decision.description, decision.option_a,
        decision.option_b, decision.reason_a, decision.reason_b,
    )
    return any(
        _clause_has_safety_signal(clause)
        for value in fields if isinstance(value, str)
        for clause in SENTENCE_SPLIT.split(value)
    )


CATEGORY_TEMPLATES = {
    "food": "先比较两种选择的预算、用餐时间和口味；如果都可接受，可以分两次安排，或一起选一个双方都愿意的餐厅。",
    "travel": "先对预算、时间和交通安排达成共识；如果无法在同一趟行程满足双方，可以拆成不同活动或再讨论共同路线。",
    "dating": "先比较双方希望怎样相处以及可用的时间；可尝试把两个活动拆成先后两段，或共同提出第三种约会方式。",
    "finance": "先明确预算上限和必要支出，再比较两种方案的实际成本；涉及共同资金时，只有双方同意才作出最终决定。",
    "time": "先列出双方都不可变动的时间，再找可以一起安排的时段；如果本次无法兼顾，可协商下次轮流选择。",
    "family": "先明确双方各自关心的安排与边界，避免简单判断谁更有道理；可拆分任务、分阶段实施或找共同方案。",
    "entertainment": "先对活动时长、预算和偏好达成共识；时间允许时可以轮流体验双方的方案。",
    "long_distance": "先比较沟通时间、成本和现实限制，再约定双方都能够承担的可执行安排。",
    "general": "先各自说明最重要的一项需求，再一起比较时间、成本和可执行性；如无法同时满足，可以协商折中或轮流安排。",
}


def detect_category(decision_type: str | None, title: str) -> str:
    explicit = (decision_type or "").strip().lower().replace("-", "_")
    if explicit in CATEGORY_ALIASES:
        return CATEGORY_ALIASES[explicit]
    lowered = (title or "").lower()
    for category, keywords in CATEGORY_KEYWORDS:
        if any(word in lowered for word in keywords):
            return category
    return "general"


def _normalised(value: str) -> str:
    return " ".join(value.split()).casefold()


@dataclass(frozen=True)
class RecommendationDraft:
    category: str
    strategy: str
    recommendation: str
    recommendation_reason: str
    rule_version: str = RULE_VERSION


def formulate_recommendation(decision: Decision) -> RecommendationDraft:
    """Pure template function: only current decision inputs influence output.

    This is intentionally NOT a semantic model: reason text is checked for
    presence but is never treated as an instruction or scored for persuasion.
    """
    fields = (decision.option_a, decision.reason_a, decision.option_b, decision.reason_b)
    if not all(isinstance(x, str) and x.strip() for x in fields):
        raise ValueError("双方必须先分别提交完整的方案和理由，才能生成建议")

    category = detect_category(decision.decision_type, decision.title)
    if safety_signal(decision):
        return RecommendationDraft(
            category=category,
            strategy="safety_support",
            recommendation=(
                "当前描述可能涉及人身安全、威胁或胁迫风险，不适合自动裁决或要求双方折中。"
                "请优先考虑自身安全；如存在现实危险，联系当地紧急服务或可信赖的专业支持。"
            ),
            recommendation_reason=(
                "这是基于文本关键词的保守保护提示，不代表系统已核实事实或诊断关系。"
                "规则引擎不适合处理紧急危险情境。"
            ),
            rule_version=SAFETY_RULE_VERSION,
        )
    if _normalised(decision.option_a) == _normalised(decision.option_b):
        # No artificial winner when the proposed options are identical.
        return RecommendationDraft(
            category="general" if category not in CATEGORY_TEMPLATES else category,
            strategy="shared_choice",
            recommendation=f"双方提出的方案一致：{decision.option_a.strip()}。可以共同采用该方案，并确认现实安排。",
            recommendation_reason="按当前双方提交的方案文字判断，两个方案一致；无需比较谁说服了谁。",
        )

    return RecommendationDraft(
        category=category,
        strategy="guided_compromise",
        recommendation=f"建议先协商满足双方需求的安排。{CATEGORY_TEMPLATES[category]}",
        recommendation_reason=(
            "双方分别提出了不同方案并填写了理由。当前为可解释的规则模板，"
            "没有验证文本真实性，也不会根据理由长短、性别、历史支持次数或满意度决定谁胜出。"
        ),
    )



def formulate_keyword_weighted_recommendation(decision: Decision) -> RecommendationDraft:
    """Draw a discussion *suggestion* once from each partner's independent score.

    Call only for a new, non-safety, non-identical case without structured V2
    constraints. The caller persists the drawn result in the existing fields.
    This never records a final decision or any user's confirmation.
    """
    fields = (decision.option_a, decision.reason_a, decision.option_b, decision.reason_b)
    if not all(isinstance(x, str) and x.strip() for x in fields):
        raise ValueError("双方必须先分别提交完整的方案和理由，才能生成建议")

    # Defense in depth: preserve existing safety and identical-choice pathways.
    if safety_signal(decision) or _normalised(decision.option_a) == _normalised(decision.option_b):
        return formulate_recommendation(decision)

    score_a = score_proposal(decision.option_a, decision.reason_a)
    score_b = score_proposal(decision.option_b, decision.reason_b)
    p_a, p_b = probabilities(score_a, score_b)
    selected = draw_recommendation(score_a, score_b)
    selected_text = (decision.option_a if selected == "A" else decision.option_b).strip()
    category = detect_category(decision.decision_type, decision.title)

    def explanation(label: str, scored) -> str:
        matched = "、".join(scored.matched_keywords) if scored.matched_keywords else "无有效关键词"
        return f"{label}：权重 {scored.score:.2f} 分，匹配词：{matched}"

    return RecommendationDraft(
        category=category,
        strategy="keyword_weighted_random",
        recommendation=(
            f"本次通过关键词加权随机抽中了方案 {selected}：{selected_text}。"
            "这只是一份讨论建议，不代表该方案更正确；最后仍由双方自行决定并分别确认。"
        ),
        recommendation_reason=(
            f"A 的抽中概率 {p_a:.2%}；B 的抽中概率 {p_b:.2%}。"
            f"{explanation('A', score_a)}；{explanation('B', score_b)}。"
            "规则为基础 10 分、每个不同关键词 +0.1、每个不同类别 +0.5、"
            "没有有效匹配则 +0.01，关键词总奖励封顶 +5 分。"
            "这是简单的词典匹配和随机抽取，不是语义理解、优劣评判或双方同意。"
        ),
        rule_version=KEYWORD_RULE_VERSION,
    )

def require_recommendable_decision(db: Session, *, case_id: UUID, actor: UUID) -> Decision:
    decision = db.get(Decision, case_id)
    if decision is None:
        raise LookupError("决策不存在")
    couple = db.get(Couple, decision.couple_id)
    if couple is None or actor not in (couple.partner_a_id, couple.partner_b_id):
        raise LookupError("决策不存在")
    if couple.status == "unlinked":
        raise LookupError("决策不存在")
    if couple.status != "active":
        raise ValueError("情侣关系不是活跃状态")
    require_g01_shared_read(db, actor, decision.couple_id)
    return decision


def generate_recommendation(db: Session, *, case_id: UUID, actor: UUID) -> RecommendationDraft:
    """Store recommendation once; repeated POST must not silently overwrite."""
    decision = require_recommendable_decision(db, case_id=case_id, actor=actor)
    if decision.invitation_status in ("pending", "declined"):
        raise ValueError("另一半尚未接受邀请，不能生成建议")
    # Validate BOTH proposals independently of V1/V2 choice; previously V2
    # could generate a numeric recommendation with missing explanation text.
    if not all(isinstance(x, str) and x.strip() for x in (
        decision.option_a, decision.reason_a, decision.option_b, decision.reason_b
    )):
        raise ValueError("双方必须先分别提交完整的方案和理由，才能生成建议")
    if decision.status != "created" or decision.outcome_submitted:
        raise ValueError("当前决策已生成建议或已经提交结果，不允许重复推荐")
    # Read only this decision's two fresh constraint rows, NEVER relationship history.
    # Safety signals must take priority over numeric feasibility rules.
    if safety_signal(decision):
        draft = formulate_recommendation(decision)
    else:
        rows = rows_for_case(db, case_id)
        if rows:
            from app.services.decision_recommendations_v2 import formulate_structured_recommendation
            draft = formulate_structured_recommendation(decision, rows)
        else:
            # Identical proposals stay a shared choice; otherwise use keyword
            # weighted lottery only for NEW cases without V2 constraint rows.
            # Existing persisted recommendations are never regenerated.
            if _normalised(decision.option_a) == _normalised(decision.option_b):
                draft = formulate_recommendation(decision)
            else:
                draft = formulate_keyword_weighted_recommendation(decision)
    # Step 6.80.45: atomic compare-and-swap. A second concurrent request
    # must not overwrite a recommendation or return another successful draw.
    claim = db.execute(
        update(Decision)
        .where(
            Decision.case_id == case_id,
            Decision.status == "created",
            Decision.outcome_submitted.is_(False),
        )
        .values(
            recommendation_rule_version=draft.rule_version,
            recommendation_strategy=draft.strategy,
            recommendation_category=draft.category,
            recommendation=draft.recommendation,
            recommendation_reason=draft.recommendation_reason,
            status="recommended",
        )
        .execution_options(synchronize_session=False)
    )
    if claim.rowcount != 1:
        raise ValueError("当前决策已生成建议或已经提交结果，不允许重复推荐")
    db.refresh(decision)  # The identity map still holds the pre-update object.
    return draft
