"""P0-24: private feedback submission state is not a shared response field.

Scoped direct handler/DTO tests using only disposable in-memory SQLite. They
do not register HTTP routes or bypass/validate the restricted app supervisor,
real MySQL write/read scope, authentication transport, or G02.
"""
from datetime import datetime, timezone
import unittest

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.api.outcome_reviews import (
    confirm_reported_outcome,
    get_review_summary,
    submit_personal_feedback,
)
from app.api.outcome_revisions import revise_outcome
from app.models import (
    Base, CompromiseRecord, Couple, CurrentCoupleMembership, Decision,
    OutcomeReview, OutcomeReviewArchive, User,
)
from app.schemas.outcome_reviews import ConfirmationInput, FeedbackInput
from app.schemas.outcome_revisions import RevisionInput
from app.services.g01_private_get_registry_candidate import route_for
from app.services.g01_business_write_safe_send_candidate import write_route


class TestPrivateFeedbackSubmissionDTO(unittest.TestCase):
    shared_keys = {
        "outcome_revision", "case_id", "final_choice", "reported_by",
        "my_confirmation", "my_feedback", "confirmation_count",
        "disputed_count", "mutually_confirmed",
    }

    def setUp(self):
        self.engine = create_engine("sqlite+pysqlite:///:memory:")
        self.addCleanup(self.engine.dispose)

        @event.listens_for(self.engine, "connect")
        def _foreign_keys(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        with Session(self.engine) as db, db.begin():
            a, b = (User(user_name=name, is_couple_linked=True) for name in ("A", "B"))
            db.add_all([a, b])
            db.flush()
            couple = Couple(partner_a_id=a.user_id, partner_b_id=b.user_id, status="active")
            db.add(couple)
            db.flush()
            db.add_all([
                CurrentCoupleMembership(user_id=a.user_id, couple_id=couple.couple_id, side="A", created_at=now),
                CurrentCoupleMembership(user_id=b.user_id, couple_id=couple.couple_id, side="B", created_at=now),
            ])
            decision = Decision(
                created_by=a.user_id, couple_id=couple.couple_id, title="fixture",
                option_a="A", option_b="B", final_choice="option_a", final_decision="A",
                outcome_reported_by=a.user_id, outcome_submitted=True, status="completed",
                completed_at=now, outcome_revision=1,
            )
            db.add(decision)
            db.flush()
            self.a, self.b, self.case = a.user_id, b.user_id, decision.case_id

    def _serialize(self, handler, actor, **kwargs):
        with Session(self.engine) as db:
            dto = handler(case_id=self.case, actor=actor, db=db, **kwargs).model_dump(mode="json")
        return dto

    def _assert_private_shape(self, dto):
        self.assertEqual(set(dto), self.shared_keys)
        self.assertNotIn("feedback_count", dto)
        self.assertNotIn("partner_feedback", dto)

    def _assert_noninterference(self, first, second):
        # Compare the second participant's entire DTO before and after the
        # first submits. The other participant must not infer submission.
        before = self._serialize(get_review_summary, second)
        self.assertIsNone(before["my_feedback"])
        submitted = self._serialize(
            submit_personal_feedback, first,
            payload=FeedbackInput(expected_revision=1, satisfaction_score=1, would_repeat="no", resolved=False),
        )
        self.assertEqual(submitted["my_feedback"]["satisfaction_score"], 1)
        after = self._serialize(get_review_summary, second)
        self.assertEqual(before, after)
        self._assert_private_shape(submitted)
        self._assert_private_shape(after)

        confirmed = self._serialize(
            confirm_reported_outcome, second,
            payload=ConfirmationInput(expected_revision=1, confirmation="confirmed"),
        )
        self.assertIsNone(confirmed["my_feedback"])
        self.assertEqual(confirmed["confirmation_count"], 1)
        self.assertFalse(confirmed["mutually_confirmed"])
        self._assert_private_shape(confirmed)

        first_before = self._serialize(get_review_summary, first)
        second_submitted = self._serialize(
            submit_personal_feedback, second,
            payload=FeedbackInput(expected_revision=1, satisfaction_score=5, would_repeat="yes", resolved=True),
        )
        self.assertEqual(second_submitted["my_feedback"]["satisfaction_score"], 5)
        self._assert_private_shape(second_submitted)
        self.assertEqual(first_before, self._serialize(get_review_summary, first))

        both = self._serialize(
            confirm_reported_outcome, first,
            payload=ConfirmationInput(expected_revision=1, confirmation="confirmed"),
        )
        self._assert_private_shape(both)
        self.assertEqual(both["confirmation_count"], 2)
        self.assertEqual(both["disputed_count"], 0)
        self.assertTrue(both["mutually_confirmed"])
        self.assertEqual(both["my_feedback"]["satisfaction_score"], 1)
        for actor, expected_score in ((first, 1), (second, 5)):
            current = self._serialize(get_review_summary, actor)
            self._assert_private_shape(current)
            self.assertTrue(current["mutually_confirmed"])
            self.assertEqual(current["my_feedback"]["satisfaction_score"], expected_score)
        with Session(self.engine) as db:
            self.assertEqual(db.query(OutcomeReview).count(), 2)
            self.assertEqual(db.query(CompromiseRecord).count(), 1)

    def test_a_submission_hidden_from_b(self):
        self._assert_noninterference(self.a, self.b)

    def test_b_submission_hidden_from_a(self):
        self._assert_noninterference(self.b, self.a)

    def _assert_revised_feedback_private(self, author, observer):
        old_scores = {self.a: 1, self.b: 2}
        for actor, score in old_scores.items():
            self._serialize(
                submit_personal_feedback, actor,
                payload=FeedbackInput(expected_revision=1, satisfaction_score=score,
                                      would_repeat="no", resolved=False),
            )
        self._serialize(
            confirm_reported_outcome, self.b,
            payload=ConfirmationInput(expected_revision=1, confirmation="disputed"),
        )
        self._serialize(
            revise_outcome, self.a,
            payload=RevisionInput(expected_revision=1, final_choice="other",
                                  other_detail="revised choice", reason="correction"),
        )
        for actor in (author, observer):
            current = self._serialize(get_review_summary, actor)
            self._assert_private_shape(current)
            self.assertEqual(current["outcome_revision"], 2)
            self.assertIsNone(current["my_feedback"])

        before = self._serialize(get_review_summary, observer)
        submitted = self._serialize(
            submit_personal_feedback, author,
            payload=FeedbackInput(expected_revision=2, satisfaction_score=5,
                                  would_repeat="yes", resolved=True),
        )
        self._assert_private_shape(submitted)
        self.assertEqual(submitted["outcome_revision"], 2)
        self.assertEqual(submitted["my_feedback"]["satisfaction_score"], 5)
        self.assertEqual(submitted["my_feedback"]["would_repeat"], "yes")
        self.assertIs(submitted["my_feedback"]["resolved"], True)
        self.assertEqual(self._serialize(get_review_summary, author), submitted)
        self.assertEqual(self._serialize(get_review_summary, observer), before)
        with Session(self.engine) as db:
            for actor, score in old_scores.items():
                saved = db.get(OutcomeReviewArchive, (self.case, 1, actor))
                self.assertEqual((saved.satisfaction_score, saved.would_repeat, saved.resolved),
                                 (score, "no", False))

    def test_revised_a_feedback_hidden_from_b(self):
        self._assert_revised_feedback_private(self.a, self.b)

    def test_revised_b_feedback_hidden_from_a(self):
        self._assert_revised_feedback_private(self.b, self.a)

    def test_restricted_route_selection_points_to_same_handlers(self):
        prefix = f"/api/v1/decisions/{self.case}/outcome"
        def scope(method, path):
            return {"type": "http", "method": method, "path": path, "raw_path": path.encode()}
        self.assertEqual(route_for(scope("GET", prefix + "/reviews")), ("reviews", self.case))
        self.assertIs(write_route(scope("POST", prefix + "/confirmation"))[0][0], confirm_reported_outcome)
        self.assertIs(write_route(scope("POST", prefix + "/feedback"))[0][0], submit_personal_feedback)


if __name__ == "__main__":
    unittest.main()
