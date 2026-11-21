"""Step 6.80.40 — HTTP-level safety-outcome guard regression tests.

Copy this file to: backend/tests/test_http_safety_outcome.py
Run it from the repo root with PYTHONPATH set to backend.

This exercises real FastAPI routes and real bearer-token authentication but
uses an isolated in-memory SQLite database for each test. No application .env,
WeChat login, live server, development SQLite database or real account is used.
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


class TestHttpSafetyOutcome(unittest.TestCase):
    """Test the actual HTTP guard, rather than mocking report_outcome()."""

    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(dbapi_connection, _):
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys=ON")
            finally:
                cursor.close()

        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(
            bind=self.engine, autoflush=False, expire_on_commit=False
        )
        self.token = secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        with self.session_factory.begin() as db:
            actor = User(user_name="BTWN safety HTTP test A")
            partner = User(user_name="BTWN safety HTTP test B")
            db.add_all([actor, partner])
            db.flush()
            actor.is_couple_linked = True
            partner.is_couple_linked = True
            self.actor_id = actor.user_id
            self.couple = Couple(
                partner_a_id=actor.user_id,
                partner_b_id=partner.user_id,
                status="active",
            )
            db.add(self.couple)
            db.flush()
            db.add_all([
                CurrentCoupleMembership(user_id=actor.user_id, couple_id=self.couple.couple_id, side="A", created_at=now),
                CurrentCoupleMembership(user_id=partner.user_id, couple_id=self.couple.couple_id, side="B", created_at=now),
            ])
            db.add(
                AuthSession(
                    user_id=actor.user_id,
                    token_hash=sha256(self.token.encode("ascii")).hexdigest(),
                    created_at=now,
                    expires_at=now + timedelta(hours=2),
                    revoked_at=None,
                )
            )
            db.flush()
            self.couple_id = self.couple.couple_id

        # Only replace database connections. In particular DO NOT override
        # get_current_user_id: real bearer authentication is part of this test.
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

    def seed_case(self, **overrides):
        """Create exactly one synthetic accepted case, never a real case."""
        fields = dict(
            couple_id=self.couple_id,
            created_by=self.actor_id,
            title="晚饭怎么安排",
            description="普通日常讨论",
            option_a="出去吃晚饭",
            reason_a="想尝试新餐厅",
            option_b="在家做晚饭",
            reason_b="希望节省开销",
            invitation_status="accepted",
            status="created",
            recommendation_strategy=None,
            outcome_submitted=False,
            final_choice=None,
            final_decision=None,
        )
        fields.update(overrides)
        with self.session_factory.begin() as db:
            case = Decision(**fields)
            db.add(case)
            db.flush()
            return case.case_id

    @property
    def headers(self):
        return {"Authorization": f"Bearer {self.token}"}

    def submit_outcome(self, case_id, choice="option_a"):
        return self.client.post(
            f"/api/v1/decisions/{case_id}/outcome",
            headers=self.headers,
            json={"final_choice": choice},
        )

    def love_bank_count(self):
        res = self.client.get(
            f"/api/v1/couples/{self.couple_id}/love-bank",
            headers=self.headers,
        )
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()["verified_decisions"]

    def assert_blocked_without_writes(self, case_id, original_status):
        result = self.submit_outcome(case_id)
        self.assertEqual(result.status_code, 409, result.text)
        # Check that this is the safety rejection, not some unrelated 409.
        self.assertTrue(
            any(mark in result.json().get("detail", "") for mark in ("安全", "威胁", "胁迫")),
            result.text,
        )
        with self.session_factory() as db:
            case = db.get(Decision, case_id)
            self.assertIsNotNone(case)
            self.assertEqual(case.status, original_status)
            self.assertFalse(case.outcome_submitted)
            self.assertIsNone(case.final_choice)
            self.assertIsNone(case.final_decision)
            self.assertIsNone(case.outcome_reported_by)
            self.assertIsNone(case.completed_at)
            self.assertEqual(
                db.scalar(select(func.count()).select_from(OutcomeReview)), 0
            )
            self.assertEqual(
                db.scalar(select(func.count()).select_from(CompromiseRecord)), 0
            )
        read = self.client.get(
            f"/api/v1/decisions/{case_id}/outcome", headers=self.headers
        )
        self.assertEqual(read.status_code, 404, read.text)
        self.assertEqual(self.love_bank_count(), 0)

    def test_risky_title_blocked_even_without_recommendation(self):
        """API bypass cannot skip the recommendation safety screen."""
        case_id = self.seed_case(
            title="他不让我出门", status="created",
            recommendation_strategy=None,
        )
        self.assert_blocked_without_writes(case_id, "created")

    def test_saved_safety_route_blocks_outcome(self):
        """A stored safety_support strategy takes priority over benign text."""
        case_id = self.seed_case(
            title="普通标题",
            description="无危险词的示例文本",
            status="recommended",
            recommendation_strategy="safety_support",
        )
        self.assert_blocked_without_writes(case_id, "recommended")

    def test_risky_reason_blocked_after_recommendation(self):
        """Safety is checked across both partners' submitted reasons."""
        case_id = self.seed_case(
            reason_b="对方威胁我必须同意",
            status="recommended",
            recommendation_strategy="keyword_weighted_random",
        )
        self.assert_blocked_without_writes(case_id, "recommended")

    def test_normal_case_can_submit_but_is_not_mutually_confirmed(self):
        """The guard must not accidentally disable ordinary decisions."""
        case_id = self.seed_case(
            status="recommended",
            recommendation_strategy="keyword_weighted_random",
        )
        result = self.submit_outcome(case_id, choice="option_b")
        self.assertEqual(result.status_code, 201, result.text)
        self.assertEqual(result.json()["final_choice"], "option_b")
        self.assertFalse(result.json()["mutually_confirmed"])
        with self.session_factory() as db:
            case = db.get(Decision, case_id)
            self.assertTrue(case.outcome_submitted)
            self.assertEqual(case.status, "completed")
            self.assertEqual(case.final_choice, "option_b")
            self.assertEqual(
                db.scalar(select(func.count()).select_from(CompromiseRecord)), 0
            )
        self.assertEqual(self.love_bank_count(), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
