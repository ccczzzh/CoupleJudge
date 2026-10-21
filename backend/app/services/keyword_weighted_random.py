"""CoupleJudge keyword-weighted recommendation engine v0.1.

Standalone, pure scoring and server-side weighted choice. It does NOT change
existing decision APIs, database records, or consent flows.

Limits: This is conservative dictionary matching, NOT Chinese NLP. Negation and
attribution checks cover common simple patterns only. Do not infer objective
quality, relationship fairness, or user agreement from these scores.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
import secrets
import unicodedata
from typing import Literal

RULE_VERSION = "keyword-random-v0.1"

# 10 categories x 10 canonical expressions = 100 unique keyword entries.
KEYWORD_CATEGORIES: dict[str, tuple[str, ...]] = {
    "C01_price": ("便宜", "实惠", "省钱", "划算", "性价比高", "优惠", "打折", "免费", "预算低", "不超预算"),
    "C02_distance": ("近", "不远", "路程短", "步行可达", "交通方便", "地铁直达", "不用换乘", "停车方便", "离家近", "省路费"),
    "C03_food": ("好吃", "美味", "口味好", "喜欢吃", "清淡", "不辣", "辣度合适", "新鲜", "菜品丰富", "吃得惯"),
    "C04_appearance": ("好看", "漂亮", "有氛围", "风景好", "拍照好看", "装修好", "明亮", "干净", "整洁", "景色美"),
    "C05_company": ("有朋友一起", "能聚会", "人多热闹", "适合约会", "一起参加", "有陪伴", "不尴尬", "方便聊天", "适合家庭", "熟人多"),
    "C06_time": ("省时间", "快捷", "不排队", "不用等", "时间合适", "提前结束", "随时可去", "不耽误事", "效率高", "安排灵活"),
    "C07_convenience": ("方便", "省事", "不折腾", "操作简单", "容易预约", "一站式", "现成的", "好安排", "好携带", "不用准备"),
    "C08_quality": ("质量好", "可靠", "安全", "有保障", "耐用", "售后好", "评价高", "口碑好", "服务好", "值得信赖"),
    "C09_comfort": ("轻松", "放松", "安静", "不累", "不拥挤", "空间大", "私密性好", "适合休息", "不赶时间", "自在"),
    "C10_values": ("开心", "有趣", "想尝试", "有纪念意义", "有惊喜", "更公平", "互相照顾", "彼此喜欢", "两个人都满意", "有共同回忆"),
}

assert len(KEYWORD_CATEGORIES) == 10
assert all(len(words) == 10 for words in KEYWORD_CATEGORIES.values())
assert len({word for words in KEYWORD_CATEGORIES.values() for word in words}) == 100

# Keep integer hundredths of one point throughout; avoid floating-point cap errors.
BASE_CENTS = 1000             # 10.00
KEYWORD_BONUS_CENTS = 10     # +0.10 per unique, valid matched expression
CATEGORY_BONUS_CENTS = 50    # +0.50 per unique matched category
NO_MATCH_BONUS_CENTS = 1     # +0.01 only when zero effective matches
BONUS_CAP_CENTS = 500       # Maximum cumulative bonus +5.00

# This short heuristic deliberately errs toward *not* awarding a point.
# Phrases which themselves begin with negation (不远, 不辣, 不排队...) are valid
# when affirmative and are still rejected when negated again (e.g. 并非不远).
NEGATION_BEFORE = re.compile(
    r"(?:不|没|没有|并不|并非|不是|不太|不够|不怎么|不算|"
    r"根本不|谈不上|否认|不认为|不觉得|不喜欢|别|无法)"
    r"(?:是|很|太|够|那么|特别|真|算|觉得)?$"
)
CLAUSE_SPLIT = re.compile(r"[。！？!?；;，,\n\r]+")
ATTRIBUTION = re.compile(r"(?:对方|别人|朋友|他|她)说|听说|有人说")
SELF_ENDORSEMENT = re.compile(r"我(?:也)?(?:觉得|认为|同意|喜欢)|我们(?:也)?(?:觉得|认为|同意|喜欢)")


def _normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text or "").casefold()


@dataclass(frozen=True)
class KeywordScore:
    """Publicly explainable scoring output, not a measure of truth or merit."""

    matched_keywords: tuple[str, ...]
    matched_categories: tuple[str, ...]
    score_cents: int

    @property
    def score(self) -> float:
        return self.score_cents / 100

    @property
    def bonus(self) -> float:
        return (self.score_cents - BASE_CENTS) / 100


def _term_valid(clause: str, start: int, term: str) -> bool:
    before = clause[max(0, start - 12):start]
    following = clause[start + len(term):]

    # A single-character 近 is a very broad substring and must not be inferred
    # from temporal terms (最近/近期) or from another longer expression.
    if term == "近" and ((before.endswith("最")) or following.startswith("期")):
        return False

    if NEGATION_BEFORE.search(before):
        return False

    # Attribution/quotations are uncertain without actual NLP. If a clause
    # only attributes the claim to another person, skip instead of rewarding it.
    if ATTRIBUTION.search(clause) and not SELF_ENDORSEMENT.search(clause):
        return False

    # A few unambiguous local counterexamples; conservative rather than
    # pretending to resolve Chinese discourse or double negation reliably.
    if term == "方便" and before.endswith("不"):
        return False
    return True


def score_proposal(option: str, reason: str) -> KeywordScore:
    """Score one person's option and reason independently.

    The exact canonical dictionary phrases are case/Unicode-normalized and
    sought longest-first. Overlapping spans are not double-counted (e.g.
    离家近 matches as one term and does not also award 近). Each unique phrase
    and each category are rewarded at most once.
    """
    if not isinstance(option, str) or not isinstance(reason, str):
        raise TypeError("方案与理由必须是字符串")

    text = _normalize(f"{option}。{reason}")
    entries = sorted(
        ((word, category) for category, words in KEYWORD_CATEGORIES.items() for word in words),
        key=lambda item: (-len(item[0]), item[0]),
    )
    used_terms: set[str] = set()
    used_cats: set[str] = set()

    for clause in CLAUSE_SPLIT.split(text):
        if not clause.strip():
            continue
        occupied = [False] * len(clause)
        for term, category in entries:
            search_from = 0
            while True:
                index = clause.find(term, search_from)
                if index < 0:
                    break
                search_from = index + 1
                end = index + len(term)
                if term in used_terms or any(occupied[index:end]):
                    continue
                if not _term_valid(clause, index, term):
                    continue
                used_terms.add(term)
                used_cats.add(category)
                for pos in range(index, end):
                    occupied[pos] = True
                break

    if not used_terms:
        cents = BASE_CENTS + NO_MATCH_BONUS_CENTS
    else:
        bonus = KEYWORD_BONUS_CENTS * len(used_terms) + CATEGORY_BONUS_CENTS * len(used_cats)
        cents = BASE_CENTS + min(BONUS_CAP_CENTS, bonus)

    return KeywordScore(
        matched_keywords=tuple(sorted(used_terms)),
        matched_categories=tuple(sorted(used_cats)),
        score_cents=cents,
    )


def probabilities(a: KeywordScore, b: KeywordScore) -> tuple[float, float]:
    """Return the *random recommendation draw* odds, never 'win' odds."""
    total = a.score_cents + b.score_cents
    if total <= 0:
        raise ValueError("无效权重")
    p_a = a.score_cents / total
    return p_a, 1 - p_a


def draw_recommendation(a: KeywordScore, b: KeywordScore) -> Literal["A", "B"]:
    """Server-side weighted sample. Call once and persist result for each case."""
    total = a.score_cents + b.score_cents
    if total <= 0:
        raise ValueError("无效权重")
    return "A" if secrets.randbelow(total) < a.score_cents else "B"


def _self_test() -> None:
    a = score_proposal("这家比较便宜，离家近", "而且好吃")
    b = score_proposal("另一家好吃", "东西新鲜")
    assert a.score_cents == 1180, a
    assert b.score_cents == 1070, b
    p_a, p_b = probabilities(a, b)
    assert round(p_a * 100, 2) == 52.44
    assert round(p_b * 100, 2) == 47.56

    zero = score_proposal("去那里", "我觉得不错")
    assert zero.score_cents == 1001 and not zero.matched_keywords, zero

    repeated = score_proposal("便宜便宜便宜", "便宜")
    assert repeated.score_cents == 1060, repeated

    negative = score_proposal("这个不好吃", "也不便宜，而且不安全")
    assert negative.score_cents == 1001, negative

    valid_negative_word = score_proposal("不远", "不辣")
    assert valid_negative_word.score_cents == 1120, valid_negative_word

    overlap = score_proposal("离家近", "拍照好看")
    assert overlap.score_cents == 1120, overlap
    assert "近" not in overlap.matched_keywords and "好看" not in overlap.matched_keywords

    temporal = score_proposal("最近", "近期再说")
    assert temporal.score_cents == 1001, temporal

    cap = score_proposal("。".join(word for words in KEYWORD_CATEGORIES.values() for word in words), "全部都是优点")
    assert cap.score_cents == 1500, cap

    for _ in range(20):
        assert draw_recommendation(a, b) in ("A", "B")

    print("PASS: 100 keywords, scoring, cap, no-match, negation, overlap, and weighted draw")
    print(f"Example A: {a.score:.2f}, B: {b.score:.2f}; P(A)={p_a*100:.2f}%, P(B)={p_b*100:.2f}%")


if __name__ == "__main__":
    _self_test()
