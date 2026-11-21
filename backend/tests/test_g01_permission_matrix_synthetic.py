"""05D.4.5P.1 — isolated HTTP shared-read permission matrix.

Synthetic principals + model-created SQLite :memory: only. No real bearer
resolution, network, migrations, active database, or production app startup.
Expected failures are KNOWN OPEN GAPS, not passing release requirements.
"""
from datetime import datetime, timezone
import unittest
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api import (
    couples, decision_constraints, decision_invitations, decisions,
    love_bank, outcome_reviews, outcomes, recommendations,
)
from app.database import get_db
from app.dependencies import get_current_user_id, require_bearer_token
from app.models import (
    Base, Couple, CurrentCoupleMembership, Decision, OutcomeReview, User,
)


class G01SharedReadPermissionMatrixSyntheticTest(unittest.TestCase):
    """All HTTP reads use local TestClient, fake principal, and one new DB."""

    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite://", poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(raw_connection, _record):
            raw_connection.execute("PRAGMA foreign_keys=ON")

        # Model-defined schema: NEVER execute disabled migration 0009.
        Base.metadata.create_all(self.engine)
        now = datetime(2026, 11, 19, 12, 0, 0)
        with Session(self.engine) as db:
            with db.begin():
                users = {
                    "a": User(user_name="G01 synthetic Alice", is_couple_linked=True),
                    "b": User(user_name="G01 synthetic Bob", is_couple_linked=True),
                    "x": User(user_name="G01 synthetic outsider", is_couple_linked=False),
                }
                db.add_all(users.values())
                db.flush()
                self.users = {alias: user.user_id for alias, user in users.items()}
                couple = Couple(
                    partner_a_id=self.users["a"], partner_b_id=self.users["b"],
                    status="active",
                )
                db.add(couple)
                db.flush()
                self.couple_id = couple.couple_id
                db.add_all((
                    CurrentCoupleMembership(
                        user_id=self.users["a"], couple_id=self.couple_id,
                        side="A", created_at=now,
                    ),
                    CurrentCoupleMembership(
                        user_id=self.users["b"], couple_id=self.couple_id,
                        side="B", created_at=now,
                    ),
                ))
                decision = Decision(
                    couple_id=self.couple_id, created_by=self.users["a"],
                    title="Synthetic existing shared decision", status="completed",
                    invitation_status="accepted", created_at=now,
                    option_a="Synthetic option A", reason_a="Reason A",
                    option_b="Synthetic option B", reason_b="Reason B",
                    recommendation="Synthetic saved recommendation",
                    recommendation_reason="Synthetic saved explanation",
                    recommendation_rule_version="rules-v1",
                    recommendation_strategy="guided_compromise",
                    recommendation_category="general",
                    outcome_revision=1, outcome_submitted=True,
                    final_choice="option_a", final_decision="Synthetic option A",
                    outcome_reported_by=self.users["a"], completed_at=now,
                    satisfaction_score=4, would_repeat="yes", resolved=True,
                )
                db.add(decision)
                db.flush()
                self.case_id = decision.case_id
                db.add(OutcomeReview(
                    case_id=self.case_id, user_id=self.users["a"],
                    confirmation="confirmed", confirmation_at=now,
                    satisfaction_score=5, would_repeat="no",
                    resolved=False, feedback_at=now,
                ))
        self.actor = "a"
        self.app = FastAPI()
        for router_module in (
            decisions, decision_invitations, outcomes, outcome_reviews,
            decision_constraints, recommendations, love_bank, couples,
        ):
            self.app.include_router(router_module.router, prefix="/api/v1")
        self.app.dependency_overrides[get_current_user_id] = lambda: self.users[self.actor]

        def synthetic_db():
            with Session(self.engine) as db:
                yield db

        self.app.dependency_overrides[get_db] = synthetic_db
        self.client = TestClient(self.app, raise_server_exceptions=True)
        self.case_path = f"/api/v1/decisions/{self.case_id}"
        self.couple_path = f"/api/v1/couples/{self.couple_id}"

    def tearDown(self):
        self.client.close()
        self.app.dependency_overrides.clear()
        self.engine.dispose()

    def read(self, path, *, actor="a"):
        self.actor = actor
        # The actor override is intentional. This does NOT test real bearer auth.
        return self.client.get(path)

    def set_status(self, status):
        with Session(self.engine) as db:
            with db.begin():
                couple = db.get(Couple, self.couple_id)
                couple.status = status
                if status == "unlinked":
                    couple.unlinked_at = datetime(2026, 11, 19, 12, 30)
                    couple.unlink_method = "mutual"
                    for member in db.scalars(
                        select(CurrentCoupleMembership).where(
                            CurrentCoupleMembership.couple_id == self.couple_id
                        )
                    ).all():
                        db.delete(member)
                    db.get(User, self.users["a"]).is_couple_linked = False
                    db.get(User, self.users["b"]).is_couple_linked = False

    def remove_membership(self):
        # Deliberate synthetic corruption: old Couple remains active.
        with Session(self.engine) as db:
            with db.begin():
                db.delete(db.get(CurrentCoupleMembership, self.users["a"]))

    def snapshot(self):
        """Protect synthetic data against side effects of denied GETs."""
        with Session(self.engine) as db:
            couple = db.get(Couple, self.couple_id)
            decision = db.get(Decision, self.case_id)
            memberships = db.scalars(select(CurrentCoupleMembership)).all()
            feedback = db.get(OutcomeReview, (self.case_id, self.users["a"]))
            return (
                couple.status, couple.version, couple.unlinked_at,
                decision.status, decision.final_decision, decision.recommendation,
                tuple(sorted((str(m.user_id), str(m.couple_id), m.side) for m in memberships)),
                feedback.satisfaction_score, feedback.feedback_at,
            )

    def test_active_shared_case_get_works_for_original_pair(self):
        for actor in ("a", "b"):
            with self.subTest(actor=actor):
                r = self.read(self.case_path, actor=actor)
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json()["case_id"], str(self.case_id))

    def test_outsider_cannot_read_any_old_shared_resource(self):
        paths = (
            self.case_path,
            self.case_path + "/outcome",
            self.case_path + "/outcome/reviews",
            self.case_path + "/constraints",
            self.case_path + "/recommendation",
            self.couple_path + "/love-bank",
            self.couple_path + "/love-bank/insights",
            self.couple_path + "/love-bank/history",
        )
        before = self.snapshot()
        for path in paths:
            with self.subTest(path=path):
                r = self.read(path, actor="x")
                self.assertEqual(r.status_code, 404, r.text)
        self.assertEqual(self.snapshot(), before)

    def test_active_details_summary_and_saved_recommendation_readable(self):
        for suffix in ("/outcome", "/outcome/reviews", "/recommendation", "/constraints"):
            with self.subTest(suffix=suffix):
                r = self.read(self.case_path + suffix)
                self.assertEqual(r.status_code, 200, r.text)

    def test_active_love_bank_all_three_readable(self):
        for suffix in ("/love-bank", "/love-bank/insights", "/love-bank/history"):
            with self.subTest(suffix=suffix):
                self.assertEqual(self.read(self.couple_path + suffix).status_code, 200)

    def test_active_history_list_contains_existing_case(self):
        r = self.read("/api/v1/decisions")
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual([d["case_id"] for d in r.json()["decisions"]], [str(self.case_id)])

    def test_feedback_raw_values_only_to_owning_user(self):
        alice = self.read(self.case_path + "/outcome/reviews", actor="a")
        bob = self.read(self.case_path + "/outcome/reviews", actor="b")
        self.assertEqual((alice.status_code, bob.status_code), (200, 200))
        self.assertEqual(alice.json()["my_feedback"]["satisfaction_score"], 5)
        self.assertEqual(alice.json()["my_feedback"]["would_repeat"], "no")
        self.assertIsNone(bob.json()["my_feedback"])
        self.assertNotIn('"satisfaction_score":5', bob.text.replace(" ", ""))
        # NOTE: aggregate feedback_count remains visible: policy review pending.
        self.assertEqual(bob.json()["feedback_count"], 1)

    def test_outcome_reporter_private_fields_are_hidden_from_partner(self):
        a = self.read(self.case_path + "/outcome", actor="a")
        b = self.read(self.case_path + "/outcome", actor="b")
        self.assertEqual((a.status_code, b.status_code), (200, 200))
        self.assertEqual(a.json()["satisfaction_score"], 4)
        for key in ("satisfaction_score", "would_repeat", "resolved"):
            self.assertIsNone(b.json()[key], key)

    def test_paused_details_and_own_feedback_remain_readable(self):
        self.set_status("paused")
        for actor in ("a", "b"):
            for suffix in ("", "/outcome", "/outcome/reviews"):
                with self.subTest(actor=actor, suffix=suffix):
                    r = self.read(self.case_path + suffix, actor=actor)
                    self.assertEqual(r.status_code, 200, r.text)

    def test_paused_constraints_recommendations_and_love_bank_blocked(self):
        self.set_status("paused")
        before = self.snapshot()
        paths = (
            self.case_path + "/constraints",
            self.case_path + "/recommendation",
            self.couple_path + "/love-bank",
            self.couple_path + "/love-bank/insights",
            self.couple_path + "/love-bank/history",
        )
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(self.read(path).status_code, 409)
        self.assertEqual(self.snapshot(), before)

    def test_unlinked_all_shared_details_blocked_and_unchanged(self):
        self.set_status("unlinked")
        before = self.snapshot()
        paths = (
            self.case_path,
            self.case_path + "/outcome",
            self.case_path + "/outcome/reviews",
            self.case_path + "/constraints",
            self.case_path + "/recommendation",
            self.couple_path + "/love-bank",
            self.couple_path + "/love-bank/insights",
            self.couple_path + "/love-bank/history",
        )
        for actor in ("a", "b", "x"):
            for path in paths:
                with self.subTest(actor=actor, path=path):
                    r = self.read(path, actor=actor)
                    self.assertEqual(r.status_code, 404, r.text)
        self.assertEqual(self.snapshot(), before)

    def test_unlinked_history_and_pending_list_do_not_show_old_case(self):
        self.set_status("unlinked")
        for actor in ("a", "b", "x"):
            decisions_result = self.read("/api/v1/decisions", actor=actor)
            self.assertEqual(decisions_result.status_code, 200)
            self.assertEqual(decisions_result.json()["decisions"], [])
            invitations = self.read("/api/v1/decisions/invitations/pending", actor=actor)
            self.assertEqual(invitations.status_code, 200)
            self.assertEqual(invitations.json()["invitations"], [])

    def test_unlinked_old_couple_me_is_404(self):
        self.set_status("unlinked")
        for actor in ("a", "b"):
            self.assertEqual(self.read("/api/v1/couples/me", actor=actor).status_code, 404)

    def test_new_relationship_never_restores_old_case_access(self):
        self.set_status("unlinked")
        with Session(self.engine) as db:
            with db.begin():
                couple = Couple(
                    partner_a_id=self.users["a"], partner_b_id=self.users["x"],
                    status="active",
                )
                db.add(couple)
                db.flush()
                new_couple_id = couple.couple_id
                db.add_all((
                    CurrentCoupleMembership(
                        user_id=self.users["a"], couple_id=new_couple_id, side="A",
                        created_at=datetime(2026, 11, 19, 13, 0),
                    ),
                    CurrentCoupleMembership(
                        user_id=self.users["x"], couple_id=new_couple_id, side="B",
                        created_at=datetime(2026, 11, 19, 13, 0),
                    ),
                ))
                db.get(User, self.users["a"]).is_couple_linked = True
                db.get(User, self.users["x"]).is_couple_linked = True
        before = self.snapshot()
        for actor in ("a", "b", "x"):
            for suffix in ("", "/outcome", "/outcome/reviews", "/recommendation"):
                with self.subTest(actor=actor, suffix=suffix):
                    r = self.read(self.case_path + suffix, actor=actor)
                    self.assertEqual(r.status_code, 404, r.text)
        self.assertEqual(self.snapshot(), before)
        r = self.read("/api/v1/couples/me", actor="a")
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["couple_id"], str(new_couple_id))

    def test_gap_missing_membership_must_block_decision_detail(self):
        self.remove_membership()
        before = self.snapshot()
        for actor in ("a", "b"):
            self.assertEqual(self.read(self.case_path, actor=actor).status_code, 404)
        self.assertEqual(self.snapshot(), before)

    def test_gap_missing_membership_must_block_old_history_list(self):
        self.remove_membership()
        before = self.snapshot()
        for actor in ("a", "b"):
            self.assertEqual(self.read("/api/v1/decisions", actor=actor).json()["decisions"], [])
            self.assertEqual(self.read("/api/v1/decisions/invitations/pending", actor=actor).json()["invitations"], [])
        self.assertEqual(self.snapshot(), before)

    def test_gap_missing_membership_must_block_outcome_details(self):
        self.remove_membership()
        before = self.snapshot()
        for actor in ("a", "b"):
            self.assertEqual(self.read(self.case_path + "/outcome", actor=actor).status_code, 404)
        self.assertEqual(self.snapshot(), before)

    def test_gap_missing_membership_must_block_reviews(self):
        self.remove_membership()
        before = self.snapshot()
        for actor in ("a", "b"):
            self.assertEqual(self.read(self.case_path + "/outcome/reviews", actor=actor).status_code, 404)
        self.assertEqual(self.snapshot(), before)

    def test_gap_missing_membership_must_block_recommendations(self):
        self.remove_membership()
        before = self.snapshot()
        for actor in ("a", "b"):
            for suffix in ("/recommendation", "/constraints"):
                self.assertEqual(self.read(self.case_path + suffix, actor=actor).status_code, 404)
        self.assertEqual(self.snapshot(), before)

    def test_gap_missing_membership_must_block_love_bank(self):
        self.remove_membership()
        before = self.snapshot()
        for actor in ("a", "b"):
            for suffix in ("/love-bank", "/love-bank/insights", "/love-bank/history"):
                self.assertEqual(self.read(self.couple_path + suffix, actor=actor).status_code, 404)
            self.assertEqual(self.read("/api/v1/couples/me", actor=actor).status_code, 404)
        self.assertEqual(self.snapshot(), before)

    def test_gap_paused_history_should_be_discoverable_through_authorized_entry(self):
        # Approved policy: paused members may discover existing shared
        # decisions through this read-only list, but no outsider or old
        # relationship may regain shared access.
        self.set_status("paused")
        before = self.snapshot()
        path = "/api/v1/decisions?limit=1&offset=0"
        for actor in ("a", "b"):
            with self.subTest(actor=actor):
                response = self.read(path, actor=actor)
                self.assertEqual(response.status_code, 200, response.text)
                body = response.json()
                self.assertEqual([str(x["case_id"]) for x in body["decisions"]], [str(self.case_id)])
                self.assertEqual(body["has_more"], False)
                self.assertIsNone(body["next_offset"])
                item = body["decisions"][0]
                self.assertEqual(item["created_by_me"], actor == "a")
                self.assertEqual(item["my_proposal_submitted"], True)
                self.assertEqual(item["partner_proposal_submitted"], True)
                for private_field in ("satisfaction_score", "would_repeat", "resolved", "my_feedback"):
                    self.assertNotIn(private_field, item)
                next_page = self.read("/api/v1/decisions?limit=1&offset=1", actor=actor)
                self.assertEqual(next_page.status_code, 200, next_page.text)
                self.assertEqual(next_page.json()["decisions"], [])
        outsider = self.read(path, actor="x")
        self.assertEqual(outsider.status_code, 200, outsider.text)
        self.assertEqual(outsider.json()["decisions"], [])
        self.assertEqual(self.snapshot(), before)

    def test_gap_non_ascii_bearer_should_be_rejected_with_401(self):
        # Call only the PURE token-format checker; never resolve a token against a DB.
        for character in ("é", "中", "Ａ", "١", "𝟘"):
            with self.subTest(character=character):
                with self.assertRaises(HTTPException) as caught:
                    require_bearer_token("Bearer " + character * 43)
                self.assertEqual(caught.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
