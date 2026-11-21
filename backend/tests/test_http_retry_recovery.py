"""Step 6.80.44: isolated HTTP replay / lost-response recovery tests.

Install as backend/tests/test_http_retry_recovery.py (new file).

Coverage: two logged-in partners see the same SAVED recommendation; repeat
POST cannot redraw or replace it; duplicate outcome reports cannot overwrite
the first result; after a response is assumed lost, a GET reveals what the
server already saved so a client need not blindly resend a POST.

IMPORTANT: This is SEQUENTIAL HTTP regression testing, not simultaneous
requests or a real network-fault injection test. True multi-client concurrency
and network-failure tests belong to a subsequent step.

Each test uses an independent SQLite database in RAM and synthetic bearer
sessions. The real session validator and real FastAPI routes are exercised.
No WeChat service, running dev server, .env or local/prod SQLite is accessed.
"""

import secrets
import unittest
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.main import app
from app.models import (
    AuthSession,
    Base,
    CompromiseRecord,
    Couple,
    CurrentCoupleMembership,
    Decision,
    OutcomeReview,
    User,
)


class TestHttpRetryRecovery(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _):
            cursor = connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys=ON")
            finally:
                cursor.close()

        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(
            bind=self.engine, autoflush=False, expire_on_commit=False
        )
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        self.tokens = {name: secrets.token_urlsafe(32) for name in ("A", "B")}

        with self.session_factory.begin() as db:
            a = User(user_name="BTWN isolated retry test partner A")
            b = User(user_name="BTWN isolated retry test partner B")
            db.add_all([a, b])
            db.flush()
            a.is_couple_linked = True
            b.is_couple_linked = True
            couple = Couple(
                partner_a_id=a.user_id, partner_b_id=b.user_id,
                status="active",
            )
            db.add(couple)
            db.flush()
            self.couple_id = couple.couple_id
            db.add_all([
                CurrentCoupleMembership(user_id=a.user_id, couple_id=couple.couple_id, side="A", created_at=now),
                CurrentCoupleMembership(user_id=b.user_id, couple_id=couple.couple_id, side="B", created_at=now),
            ])
            case = Decision(
                couple_id=couple.couple_id,
                created_by=a.user_id,
                title="周末怎么安排",
                description="讨论周末的轻松安排",
                option_a="周末去公园散步",
                reason_a="想在户外走走",
                option_b="周末在家看电影",
                reason_b="想休息放松",
                status="created",
                invitation_status="accepted",
                outcome_submitted=False,
            )
            db.add(case)
            db.flush()
            self.case_id = case.case_id
            for label, user in (("A", a), ("B", b)):
                token = self.tokens[label]
                db.add(AuthSession(
                    user_id=user.user_id,
                    token_hash=sha256(token.encode("ascii")).hexdigest(),
                    created_at=now,
                    expires_at=now + timedelta(hours=2),
                    revoked_at=None,
                ))

        # Isolate only the SQLAlchemy connections. Keep the real bearer-token
        # verifier enabled, unlike tests which override get_current_user_id.
        self.old_overrides = dict(app.dependency_overrides)

        def isolated_get_db():
            with self.session_factory() as db:
                yield db

        app.dependency_overrides[get_db] = isolated_get_db
        self.auth_patch = patch(
            "app.dependencies._session_factory",
            return_value=self.session_factory,
        )
        self.auth_patch.start()
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        self.auth_patch.stop()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.old_overrides)
        self.engine.dispose()

    def headers(self, who="A"):
        return {"Authorization": f"Bearer {self.tokens[who]}"}

    def post_recommendation(self, who="A"):
        return self.client.post(
            f"/api/v1/decisions/{self.case_id}/recommendation",
            headers=self.headers(who),
        )

    def get_recommendation(self, who="A"):
        return self.client.get(
            f"/api/v1/decisions/{self.case_id}/recommendation",
            headers=self.headers(who),
        )

    def post_outcome(self, who="A", choice="option_a"):
        return self.client.post(
            f"/api/v1/decisions/{self.case_id}/outcome",
            headers=self.headers(who),
            json={"final_choice": choice},
        )

    def get_outcome(self, who="A"):
        return self.client.get(
            f"/api/v1/decisions/{self.case_id}/outcome",
            headers=self.headers(who),
        )

    def db_snapshot(self):
        with self.session_factory() as db:
            case = db.get(Decision, self.case_id)
            self.assertIsNotNone(case)
            return (
                case.status,
                case.recommendation,
                case.recommendation_reason,
                case.recommendation_strategy,
                case.recommendation_rule_version,
                case.recommendation_category,
                case.outcome_submitted,
                case.final_choice,
                case.final_decision,
                case.outcome_reported_by,
                case.completed_at,
                case.outcome_revision,
            )

    def assert_no_approval_or_love_bank_writes(self):
        with self.session_factory() as db:
            self.assertEqual(
                db.scalar(select(func.count()).select_from(OutcomeReview)), 0
            )
            self.assertEqual(
                db.scalar(select(func.count()).select_from(CompromiseRecord)), 0
            )
        response = self.client.get(
            f"/api/v1/couples/{self.couple_id}/love-bank",
            headers=self.headers("A"),
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["verified_decisions"], 0)

    def test_both_partners_read_the_one_saved_recommendation(self):
        first = self.post_recommendation("A")
        self.assertEqual(first.status_code, 201, first.text)
        data = first.json()
        self.assertTrue(data["recommendation"])
        snapshot = self.db_snapshot()

        for who in ("A", "B", "A"):
            read = self.get_recommendation(who)
            self.assertEqual(read.status_code, 200, read.text)
            for key in ("recommendation", "recommendation_reason", "strategy", "rule_version"):
                self.assertEqual(read.json()[key], data[key])
        self.assertEqual(self.db_snapshot(), snapshot)
        self.assert_no_approval_or_love_bank_writes()

    def test_duplicate_recommendation_post_is_409_and_never_redraws(self):
        first = self.post_recommendation("A")
        self.assertEqual(first.status_code, 201, first.text)
        persisted = self.db_snapshot()

        # A different partner submitting a second POST must not cause a new
        # random draw, overwrite the text, or change the existing status.
        duplicate = self.post_recommendation("B")
        self.assertEqual(duplicate.status_code, 409, duplicate.text)
        self.assertEqual(self.db_snapshot(), persisted)
        self.assertEqual(
            self.get_recommendation("B").json()["recommendation"],
            first.json()["recommendation"],
        )
        self.assert_no_approval_or_love_bank_writes()

    def test_duplicate_outcome_posts_from_both_partners_cannot_overwrite(self):
        recommendation = self.post_recommendation("A")
        self.assertEqual(recommendation.status_code, 201, recommendation.text)
        first = self.post_outcome("A", "option_a")
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(first.json()["final_choice"], "option_a")
        self.assertFalse(first.json()["mutually_confirmed"])
        persisted = self.db_snapshot()

        # Replays by the original reporter AND a different partner are rejected.
        for who, choice in (("A", "option_a"), ("B", "option_b")):
            repeat = self.post_outcome(who, choice)
            self.assertEqual(repeat.status_code, 409, repeat.text)
            self.assertEqual(self.db_snapshot(), persisted)

        read = self.get_outcome("B")
        self.assertEqual(read.status_code, 200, read.text)
        self.assertEqual(read.json()["final_choice"], "option_a")
        self.assertEqual(read.json()["final_decision"], "周末去公园散步")
        self.assertFalse(read.json()["mutually_confirmed"])
        self.assert_no_approval_or_love_bank_writes()

    def test_lost_response_can_be_recovered_by_get_without_new_post(self):
        # Simulate the CLIENT not receiving/using its response after the server
        # actually persisted the write. This does not inject a real timeout.
        sent_recommendation = self.post_recommendation("A")
        self.assertEqual(sent_recommendation.status_code, 201, sent_recommendation.text)
        saved_recommendation = self.db_snapshot()
        del sent_recommendation

        recovered_recommendation = self.get_recommendation("B")
        self.assertEqual(recovered_recommendation.status_code, 200, recovered_recommendation.text)
        self.assertTrue(recovered_recommendation.json()["recommendation"])
        self.assertEqual(self.db_snapshot(), saved_recommendation)

        sent_outcome = self.post_outcome("B", "option_b")
        self.assertEqual(sent_outcome.status_code, 201, sent_outcome.text)
        saved_outcome = self.db_snapshot()
        del sent_outcome

        recovered_outcome = self.get_outcome("A")
        self.assertEqual(recovered_outcome.status_code, 200, recovered_outcome.text)
        self.assertEqual(recovered_outcome.json()["final_choice"], "option_b")
        self.assertEqual(recovered_outcome.json()["final_decision"], "周末在家看电影")
        self.assertFalse(recovered_outcome.json()["mutually_confirmed"])
        self.assertEqual(self.db_snapshot(), saved_outcome)
        self.assert_no_approval_or_love_bank_writes()


if __name__ == "__main__":
    unittest.main(verbosity=2)
