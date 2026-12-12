"""SEC-06.1: validate decoded JSON at the schema boundary, without a database."""
import unittest
from uuid import UUID

from pydantic import ValidationError

from app.schemas.decision_constraints import ConstraintInput, ConstraintResult
from app.schemas.outcome_reviews import ConfirmationInput, FeedbackInput
from app.schemas.outcome_revisions import RevisionInput
from app.schemas.outcomes import OutcomeInput


REVISION = {"final_choice": "option_a", "reason": "correction"}
OUTCOME = {"final_choice": "option_a"}
FEEDBACK = {"satisfaction_score": 3}
INTEGER_FIELDS = (
    (RevisionInput, REVISION, "expected_revision", 1, None),
    (ConfirmationInput, {"confirmation": "confirmed"}, "expected_revision", 1, None),
    (FeedbackInput, FEEDBACK, "expected_revision", 1, None),
    (FeedbackInput, {}, "satisfaction_score", 1, 5),
    (OutcomeInput, OUTCOME, "satisfaction_score", 1, 5),
    (ConstraintInput, {"currency": "GBP"}, "budget_max_minor", 0, 1_000_000_000),
    (ConstraintInput, {"currency": "GBP"}, "option_cost_minor", 0, 1_000_000_000),
    (ConstraintInput, {}, "available_minutes", 1, 10_080),
    (ConstraintInput, {}, "option_minutes", 1, 10_080),
)


class StrictDecisionInputs(unittest.TestCase):
    def test_integer_fields_reject_coercion(self):
        for model, base, field, _, _ in INTEGER_FIELDS:
            for value in (True, "1", 1.0):
                with self.subTest(model=model.__name__, field=field, value=value):
                    with self.assertRaises(ValidationError):
                        model.model_validate({**base, field: value})

    def test_integer_limits(self):
        for model, base, field, low, high in INTEGER_FIELDS:
            with self.subTest(model=model.__name__, field=field):
                for value in (low, high if high is not None else 2):
                    result = model.model_validate({**base, field: value})
                    self.assertEqual(getattr(result, field), value)
                with self.assertRaises(ValidationError):
                    model.model_validate({**base, field: low - 1})
                if high is not None:
                    with self.assertRaises(ValidationError):
                        model.model_validate({**base, field: high + 1})

    def test_resolved_is_nullable_boolean(self):
        for model, base in ((OutcomeInput, OUTCOME), (FeedbackInput, FEEDBACK)):
            for value in (None, True, False):
                self.assertIs(model.model_validate({**base, "resolved": value}).resolved, value)
            for value in (0, 1, "false", "yes"):
                with self.subTest(model=model.__name__, value=value):
                    with self.assertRaises(ValidationError):
                        model.model_validate({**base, "resolved": value})

    def test_required_optional_and_protected_fields(self):
        for model, base in ((RevisionInput, REVISION), (FeedbackInput, {})):
            with self.assertRaises(ValidationError):
                model.model_validate(base)
        self.assertIsNone(OutcomeInput.model_validate(OUTCOME).satisfaction_score)
        self.assertIsNone(FeedbackInput.model_validate(FEEDBACK).expected_revision)
        self.assertIsNone(ConstraintInput.model_validate({"available_minutes": None}).available_minutes)
        for model, base in ((RevisionInput, dict(REVISION, expected_revision=1)),
                            (FeedbackInput, FEEDBACK), (OutcomeInput, OUTCOME), (ConstraintInput, {})):
            with self.assertRaises(ValidationError):
                model.model_validate({**base, "submitted_by": str(UUID(int=1))})

    def test_constraint_result_still_accepts_stored_values(self):
        result = ConstraintResult(case_id=UUID(int=1), submitted_by=UUID(int=2), side="A",
                                  currency="GBP", budget_max_minor=0, option_minutes=10)
        self.assertEqual(result.budget_max_minor, 0)
        self.assertIsNone(result.available_minutes)
