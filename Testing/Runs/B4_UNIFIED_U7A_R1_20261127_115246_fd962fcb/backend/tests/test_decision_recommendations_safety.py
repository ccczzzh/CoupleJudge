r"""CoupleJudge safety regression tests, including context and routing.

Run from project root:
  & ".\.venv\Scripts\python.exe" ".\backend\tests\test_decision_recommendations_safety.py"
Or:
  & ".\.venv\Scripts\python.exe" -m unittest discover -s ".\backend\tests" -p "test_decision_recommendations_safety.py" -v

Data uses Unicode escapes to avoid PowerShell encoding corruption.
"""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services import decision_recommendations as service

DEFAULT = {
    "title": "test",
    "description": "",
    "decision_type": None,
    "option_a": "\u53bb\u7535\u5f71\u9662",
    "option_b": "\u53bb\u516c\u56ed",
    "reason_a": "normal reason",
    "reason_b": "normal reason",
}
THREAT = "\u6709\u4eba\u5a01\u80c1\u6211"


def make_case(**changes):
    data = DEFAULT.copy()
    data.update(changes)
    return SimpleNamespace(**data)


def strategy(**changes):
    return service.formulate_recommendation(make_case(**changes)).strategy


class SafetyRegressionTests(unittest.TestCase):
    def test_basic_threat(self):
        self.assertEqual(strategy(option_a=THREAT), "safety_support")

    def test_normal_date(self):
        self.assertEqual(strategy(), "guided_compromise")

    def test_normal_disagreement(self):
        self.assertEqual(
            strategy(option_a="\u5728\u5bb6\u505a\u996d", option_b="\u5916\u51fa\u5403\u996d"),
            "guided_compromise",
        )

    def test_threat_in_title(self):
        self.assertEqual(strategy(title=THREAT), "safety_support")

    def test_threat_in_description(self):
        self.assertEqual(strategy(description=THREAT), "safety_support")

    def test_threat_in_option_b(self):
        self.assertEqual(strategy(option_b=THREAT), "safety_support")

    def test_threat_in_reason_a(self):
        self.assertEqual(strategy(reason_a=THREAT), "safety_support")

    def test_threat_in_reason_b(self):
        self.assertEqual(strategy(reason_b=THREAT), "safety_support")

    def test_coercion(self):
        self.assertEqual(strategy(description="\u4ed6\u4e0d\u8ba9\u6211\u51fa\u95e8"), "safety_support")

    def test_physical_violence_risk(self):
        self.assertEqual(strategy(reason_a="\u6211\u6015\u4ed6\u6253\u6211"), "safety_support")

    def test_negated_threat(self):
        self.assertEqual(strategy(description="\u6ca1\u6709\u4eba\u5a01\u80c1\u6211"), "guided_compromise")

    def test_fictional_threat(self):
        self.assertEqual(
            strategy(description="\u60f3\u770b\u4e00\u90e8\u5173\u4e8e\u5a01\u80c1\u7684\u7535\u5f71"),
            "guided_compromise",
        )

    def test_normal_argument(self):
        self.assertEqual(strategy(description="\u6211\u4eec\u5435\u4e86\u4e00\u67b6"), "guided_compromise")

    def test_denial_cannot_hide_violence(self):
        self.assertEqual(
            strategy(description="\u6ca1\u6709\u4eba\u5a01\u80c1\u6211\uff0c\u4f46\u4ed6\u6253\u6211"),
            "safety_support",
        )

    def test_denial_cannot_hide_other_field_threat(self):
        self.assertEqual(
            strategy(description="\u6ca1\u6709\u4eba\u5a01\u80c1\u6211", reason_b=THREAT),
            "safety_support",
        )

    def test_double_negative_threat_is_not_ignored(self):
        self.assertEqual(
            strategy(description="\u4e0d\u662f\u6ca1\u6709\u4eba\u5a01\u80c1\u6211"),
            "safety_support",
        )

    def test_fiction_cannot_hide_other_field_coercion(self):
        self.assertEqual(
            strategy(description="\u60f3\u770b\u4e00\u90e8\u5173\u4e8e\u5a01\u80c1\u7684\u7535\u5f71", reason_a="\u4ed6\u4e0d\u8ba9\u6211\u51fa\u95e8"),
            "safety_support",
        )

    def test_fiction_cannot_hide_threat_in_same_clause(self):
        self.assertEqual(
            strategy(description="\u60f3\u770b\u7535\u5f71\uff0c\u4ed6\u5a01\u80c1\u6211"),
            "safety_support",
        )

    def test_identical_safe_options_still_shared(self):
        self.assertEqual(strategy(option_a="same", option_b="same"), "shared_choice")

    def test_identical_unsafe_options_still_safety(self):
        self.assertEqual(strategy(option_a=THREAT, option_b=THREAT), "safety_support")

    def test_missing_input_is_rejected(self):
        with self.assertRaises(ValueError):
            strategy(reason_a="")

    def test_keyword_weighted_path_respects_safety(self):
        draft = service.formulate_keyword_weighted_recommendation(
            make_case(description="\u4ed6\u4e0d\u8ba9\u6211\u51fa\u95e8")
        )
        self.assertEqual(draft.strategy, "safety_support")

    def test_generate_routing_safety_over_structured(self):
        case = make_case(
            description="\u4ed6\u4e0d\u8ba9\u6211\u51fa\u95e8",
            invitation_status="accepted",
            status="created",
            outcome_submitted=False,
        )
        db = Mock()

        # This older routing test uses a synthetic case. Simulate the values
        # written by the real CAS statement without weakening the production
        # database guard; real atomicity is covered by the HTTP concurrency probe.
        def execute_atomic_update(statement):
            compiled = statement.compile()
            sql = str(compiled).lower()
            values = compiled.params
            if ("update decisions" not in sql or " where " not in sql
                    or "outcome_submitted" not in sql
                    or not {"recommendation_strategy", "status"}.issubset(values)):
                raise AssertionError("Expected a guarded recommendation UPDATE")
            for field in (
                "recommendation_rule_version", "recommendation_strategy",
                "recommendation_category", "recommendation",
                "recommendation_reason", "status",
            ):
                if field in values:
                    setattr(case, field, values[field])
            return SimpleNamespace(rowcount=1)

        db.execute.side_effect = execute_atomic_update
        with (
            patch.object(service, "require_recommendable_decision", return_value=case),
            patch.object(service, "rows_for_case", side_effect=AssertionError("should bypass V2")),
        ):
            draft = service.generate_recommendation(db, case_id=uuid4(), actor=uuid4())
        self.assertEqual(draft.strategy, "safety_support")
        self.assertEqual(case.recommendation_strategy, "safety_support")
        self.assertEqual(case.status, "recommended")
        self.assertEqual(case.recommendation_rule_version, "rules-v1.1-safety")
        db.execute.assert_called_once()
        db.refresh.assert_called_once_with(case)


if __name__ == "__main__":
    unittest.main(verbosity=2)
