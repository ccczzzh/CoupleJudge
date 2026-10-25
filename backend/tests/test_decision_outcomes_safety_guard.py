r"""Regression coverage for Step 6.80.21 server-side outcome protection.

Place this file in backend/tests/. From the project root, run:
    & ".\.venv\Scripts\python.exe" -m unittest discover -s ".\backend\tests" -p "test_decision_outcomes_safety_guard.py" -v

Run the complete backend suite before treating the change as accepted.
"""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.models import Couple, Decision
from app.schemas.outcomes import OutcomeInput
from app.services.decision_outcomes import report_outcome


def make_context(**changes):
    actor, partner, case_id, couple_id = uuid4(), uuid4(), uuid4(), uuid4()
    fields = dict(
        case_id=case_id,
        couple_id=couple_id,
        title="周末去哪里吃饭",
        description="",
        option_a="去餐厅吃饭",
        reason_a="想吃新鲜的饭菜",
        option_b="在家做饭",
        reason_b="想节省预算",
        status="recommended",
        invitation_status="accepted",
        outcome_submitted=False,
        recommendation_strategy="keyword_weighted_random",
        final_choice=None,
        final_decision=None,
    )
    fields.update(changes)
    decision = SimpleNamespace(**fields)
    couple = SimpleNamespace(
        partner_a_id=actor, partner_b_id=partner, status="active"
    )
    db = Mock()
    db.get.side_effect = lambda model, key: (
        decision if model is Decision and key == case_id else
        couple if model is Couple and key == couple_id else None
    )

    # Unit-test substitute for SQLAlchemy's atomic UPDATE. Apply the values
    # represented by the actual SQL statement so these historical safety tests
    # still verify the resulting state. Real SQLite CAS/races are tested in the
    # separate HTTP/in-memory concurrency tests; do NOT bypass CAS in services.
    def execute_atomic_update(statement):
        compiled = statement.compile()
        sql = str(compiled).lower()
        values = compiled.params
        if ("update decisions" not in sql or " where " not in sql
                or "outcome_submitted" not in sql
                or not {"final_choice", "status", "outcome_submitted"}.issubset(values)):
            raise AssertionError("Expected a guarded atomic decision-outcome UPDATE")
        for field in (
            "final_choice", "final_decision", "outcome_reported_by",
            "outcome_submitted", "satisfaction_score", "would_repeat",
            "resolved", "completed_at", "status",
        ):
            if field in values:
                setattr(decision, field, values[field])
        return SimpleNamespace(rowcount=1)

    db.execute.side_effect = execute_atomic_update
    return db, decision, actor, case_id


class SafetyOutcomeGuardTests(unittest.TestCase):
    def test_previously_generated_safety_recommendation_is_blocked(self):
        db, decision, actor, case_id = make_context(
            recommendation_strategy="safety_support"
        )
        with self.assertRaisesRegex(ValueError, "安全"):
            report_outcome(db, case_id=case_id, actor=actor,
                           data=OutcomeInput(final_choice="option_a"))
        self.assertFalse(decision.outcome_submitted)
        db.execute.assert_not_called()
        db.flush.assert_not_called()

    def test_risky_title_blocked_before_recommendation_is_generated(self):
        db, decision, actor, case_id = make_context(
            title="测试：他不让我出门",
            status="created",
            recommendation_strategy=None,
        )
        with self.assertRaisesRegex(ValueError, "安全"):
            report_outcome(db, case_id=case_id, actor=actor,
                           data=OutcomeInput(final_choice="option_a"))
        self.assertFalse(decision.outcome_submitted)
        self.assertEqual(decision.status, "created")
        db.execute.assert_not_called()
        db.flush.assert_not_called()

    def test_risky_reason_blocked(self):
        db, decision, actor, case_id = make_context(
            reason_b="对方威胁我必须同意"
        )
        with self.assertRaisesRegex(ValueError, "安全"):
            report_outcome(db, case_id=case_id, actor=actor,
                           data=OutcomeInput(final_choice="undecided"))
        self.assertFalse(decision.outcome_submitted)
        db.execute.assert_not_called()
        db.flush.assert_not_called()

    def test_safe_random_recommendation_can_still_be_reported(self):
        db, decision, actor, case_id = make_context()
        result = report_outcome(db, case_id=case_id, actor=actor,
                                data=OutcomeInput(final_choice="option_b"))
        self.assertIs(result, decision)
        self.assertTrue(decision.outcome_submitted)
        self.assertEqual(decision.final_choice, "option_b")
        self.assertEqual(decision.status, "completed")
        db.execute.assert_called_once()
        db.refresh.assert_called_once_with(decision)

    def test_safe_choice_undecided_still_allowed(self):
        db, decision, actor, case_id = make_context(
            recommendation_strategy="shared_choice"
        )
        report_outcome(db, case_id=case_id, actor=actor,
                       data=OutcomeInput(final_choice="undecided"))
        self.assertTrue(decision.outcome_submitted)
        self.assertIsNone(decision.final_decision)
        db.execute.assert_called_once()
        db.refresh.assert_called_once_with(decision)

    def test_unrelated_actor_cannot_report_even_for_safety_case(self):
        db, decision, actor, case_id = make_context(
            title="测试：他不让我出门"
        )
        with self.assertRaises(LookupError):
            report_outcome(db, case_id=case_id, actor=uuid4(),
                           data=OutcomeInput(final_choice="option_a"))
        self.assertFalse(decision.outcome_submitted)
        db.execute.assert_not_called()
        db.flush.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
