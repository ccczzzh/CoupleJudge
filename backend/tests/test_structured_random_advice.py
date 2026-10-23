"""Structured constraints are advisory, not a hard veto on the A/B draw.

Run: python -m unittest discover -s backend/tests -p test_structured_random_advice.py -v
This suite uses only mock decision/constraint objects, not the real SQLite db.
"""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from app.services.decision_recommendations_v2 import (
    RULE_VERSION,
    formulate_structured_recommendation,
)


def decision(title="周末去哪玩", option_a="去书店", option_b="去主题乐园"):
    return SimpleNamespace(
        title=title,
        description=None,
        decision_type="travel",
        option_a=option_a,
        reason_a="环境安静，方便聊天",
        option_b=option_b,
        reason_b="很有趣，想尝试",
    )


def row(side, *, cost, duration=120, budget=4000, available=180,
        required=(), offered=(), currency="GBP"):
    return SimpleNamespace(
        side=side,
        option_cost_minor=cost,
        option_minutes=duration,
        budget_max_minor=budget,
        available_minutes=available,
        required_features=list(required),
        offered_features=list(offered),
        currency=currency,
    )


class StructuredRandomAdviceTests(TestCase):
    def test_neither_feasible_still_selects_b(self):
        rows = {"A": row("A", cost=5000), "B": row("B", cost=6500, duration=240)}
        with patch("app.services.decision_recommendations_v2.draw_recommendation", return_value="B"):
            draft = formulate_structured_recommendation(decision(), rows)
        self.assertEqual(draft.strategy, "neither_feasible")
        self.assertIn("抽中了方案 B", draft.recommendation)
        self.assertIn("未满足", draft.recommendation)
        self.assertIn("超", draft.recommendation_reason)
        self.assertEqual(draft.rule_version, RULE_VERSION)

    def test_a_feasible_does_not_force_select_a(self):
        rows = {"A": row("A", cost=2500), "B": row("B", cost=6500)}
        with patch("app.services.decision_recommendations_v2.draw_recommendation", return_value="B"):
            draft = formulate_structured_recommendation(decision(), rows)
        self.assertEqual(draft.strategy, "option_a_feasible")
        self.assertIn("抽中了方案 B", draft.recommendation)
        self.assertIn("未满足", draft.recommendation)

    def test_b_feasible_can_draw_a(self):
        rows = {"A": row("A", cost=2500, duration=240), "B": row("B", cost=3000, duration=120)}
        with patch("app.services.decision_recommendations_v2.draw_recommendation", return_value="A"):
            draft = formulate_structured_recommendation(decision(), rows)
        self.assertEqual(draft.strategy, "option_b_feasible")
        self.assertIn("抽中了方案 A", draft.recommendation)

    def test_both_feasible_still_draws(self):
        rows = {"A": row("A", cost=2500), "B": row("B", cost=3000)}
        with patch("app.services.decision_recommendations_v2.draw_recommendation", return_value="A"):
            draft = formulate_structured_recommendation(decision(), rows)
        self.assertEqual(draft.strategy, "both_feasible")
        self.assertIn("抽中了方案 A", draft.recommendation)

    def test_safety_priority_never_draws(self):
        rows = {"A": row("A", cost=2500), "B": row("B", cost=6500)}
        with patch("app.services.decision_recommendations_v2.draw_recommendation", side_effect=AssertionError("must not draw")):
            draft = formulate_structured_recommendation(decision(title="他不让我出门"), rows)
        self.assertEqual(draft.strategy, "safety_support")
        self.assertNotIn("抽中", draft.recommendation)

    def test_identical_options_do_not_invent_winner(self):
        rows = {"A": row("A", cost=2500), "B": row("B", cost=2500)}
        with patch("app.services.decision_recommendations_v2.draw_recommendation", side_effect=AssertionError("same choice")):
            draft = formulate_structured_recommendation(decision(option_a="一起去书店", option_b="一起去书店"), rows)
        self.assertEqual(draft.strategy, "shared_choice")
        self.assertNotIn("抽中", draft.recommendation)

    def test_missing_partner_row_is_still_validation_error(self):
        with self.assertRaises(ValueError):
            formulate_structured_recommendation(decision(), {"A": row("A", cost=2500)})

    def test_mismatched_currency_is_still_validation_error(self):
        rows = {"A": row("A", cost=2500), "B": row("B", cost=6500, currency="CNY")}
        with self.assertRaises(ValueError):
            formulate_structured_recommendation(decision(), rows)
