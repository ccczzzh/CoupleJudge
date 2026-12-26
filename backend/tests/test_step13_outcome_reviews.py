"""Step 13 integration: consent, privacy, two ratings and safe 0003 migration."""
from contextlib import closing
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.dependencies import get_current_user_id
from app.main import app
from app.models import Base, CompromiseRecord, Couple, Decision, OutcomeReview, User

BACKEND = Path(__file__).resolve().parents[1]


class TestOutcomeReviews(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite+pysqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        @event.listens_for(self.engine, "connect")
        def _fk(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as db:
            alice, bob, outsider = (User(user_name=n) for n in ("Alice", "Bob", "Outsider"))
            db.add_all([alice, bob, outsider]); db.flush()
            c = Couple(partner_a_id=alice.user_id, partner_b_id=bob.user_id, status="active")
            db.add(c); db.flush()
            d = Decision(created_by=alice.user_id, couple_id=c.couple_id, title="今晚吃什么", option_a="火锅", option_b="烧烤", status="created")
            db.add(d); db.commit()
            self.a, self.b, self.x = alice.user_id, bob.user_id, outsider.user_id
            self.case, self.couple = d.case_id, c.couple_id
        self.actor = self.a
        def fake_db():
            with Session(self.engine) as session:
                yield session
        app.dependency_overrides[get_db] = fake_db
        app.dependency_overrides[get_current_user_id] = lambda: self.actor
        self.client = TestClient(app)
        self.base = f"/api/v1/decisions/{self.case}/outcome"

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        self.engine.dispose()

    def report(self, choice="option_a"):
        res = self.client.post(self.base, json={"final_choice": choice, "satisfaction_score": 5})
        self.assertEqual(res.status_code, 201, res.text)
        return res

    def post_confirmation(self, value="confirmed"):
        return self.client.post(self.base + "/confirmation", json={"confirmation": value})

    def post_feedback(self, rating=4):
        return self.client.post(self.base + "/feedback", json={"satisfaction_score": rating, "would_repeat": "yes", "resolved": True})

    def test_report_does_not_auto_confirm_and_no_love_bank(self):
        self.report()
        data = self.client.get(self.base + "/reviews").json()
        self.assertFalse(data["mutually_confirmed"])
        self.assertEqual(data["confirmation_count"], 0)
        self.assertNotIn("feedback_count", data)
        self.assertIsNone(data["my_feedback"])
        with Session(self.engine) as db:
            self.assertEqual(db.query(CompromiseRecord).count(), 0)

    def test_both_must_explicitly_confirm(self):
        self.report()
        first = self.post_confirmation().json()
        self.assertFalse(first["mutually_confirmed"])
        self.assertEqual(first["confirmation_count"], 1)
        self.actor = self.b
        second = self.post_confirmation().json()
        self.assertTrue(second["mutually_confirmed"])
        self.assertEqual(second["confirmation_count"], 2)
        self.assertTrue(self.client.get(self.base).json()["mutually_confirmed"])
        with Session(self.engine) as db:
            self.assertEqual(db.query(CompromiseRecord).count(), 1)
            record = db.query(CompromiseRecord).one()
            self.assertEqual(record.compromising_user_id, self.b)
            self.assertEqual(record.supported_user_id, self.a)
            self.assertEqual(record.confirmed_revision, 1)
            self.assertEqual(db.get(Decision, self.case).final_choice, "option_a")

    def test_dissent_prevents_mutual_confirmation(self):
        self.report()
        self.assertEqual(self.post_confirmation().status_code, 201)
        self.actor = self.b
        disagreed = self.post_confirmation("disputed")
        self.assertEqual(disagreed.status_code, 201, disagreed.text)
        self.assertFalse(disagreed.json()["mutually_confirmed"])
        self.assertEqual(disagreed.json()["disputed_count"], 1)
        self.assertFalse(self.client.get(self.base).json()["mutually_confirmed"])

    def test_two_feedbacks_private_and_distinct(self):
        self.report()
        self.assertEqual(self.post_feedback(1).status_code, 201)
        self.actor = self.b
        second = self.post_feedback(5)
        self.assertEqual(second.status_code, 201, second.text)
        self.assertEqual(second.json()["my_feedback"]["satisfaction_score"], 5)
        self.assertNotIn("feedback_count", second.json())
        self.actor = self.a
        summary = self.client.get(self.base + "/reviews").json()
        self.assertEqual(summary["my_feedback"]["satisfaction_score"], 1)
        self.assertNotIn("partner_feedback", summary)
        self.assertNotIn("feedback_count", summary)
        with Session(self.engine) as db:
            self.assertEqual(db.query(OutcomeReview).count(), 2)
            self.assertEqual(db.get(OutcomeReview, (self.case, self.b)).satisfaction_score, 5)
            # Reporter-supplied legacy rating remains stored separately.
            self.assertEqual(db.get(Decision, self.case).satisfaction_score, 5)

    def test_confirmation_and_feedback_can_be_submitted_in_either_order(self):
        self.report()
        self.assertEqual(self.post_feedback(3).status_code, 201)
        self.assertEqual(self.post_confirmation().status_code, 201)
        data = self.client.get(self.base + "/reviews").json()
        self.assertEqual(data["confirmation_count"], 1)
        self.assertNotIn("feedback_count", data)
        self.assertIsNotNone(data["my_feedback"])

    def test_no_duplicate_confirmation_or_feedback(self):
        self.report()
        self.assertEqual(self.post_confirmation().status_code, 201)
        self.assertEqual(self.post_confirmation("disputed").status_code, 409)
        self.assertEqual(self.post_feedback(2).status_code, 201)
        self.assertEqual(self.post_feedback(4).status_code, 409)
        with Session(self.engine) as db:
            self.assertEqual(db.get(OutcomeReview, (self.case, self.a)).satisfaction_score, 2)

    def test_rejects_invalid_payloads(self):
        self.report()
        for payload in ({"confirmation": "unconfirmed"}, {"confirmation": "confirmed", "user_id": str(self.b)}):
            self.assertEqual(self.client.post(self.base + "/confirmation", json=payload).status_code, 422)
        for payload in ({"satisfaction_score": 0}, {"satisfaction_score": 6}, {"satisfaction_score": 4, "resolved": "xyz"}, {"satisfaction_score": 4, "actor": str(self.b)}):
            self.assertEqual(self.client.post(self.base + "/feedback", json=payload).status_code, 422)
        data = self.client.get(self.base + "/reviews").json()
        self.assertNotIn("feedback_count", data)
        self.assertIsNone(data["my_feedback"])

    def test_requires_existing_report_and_active_couple(self):
        self.assertEqual(self.post_confirmation().status_code, 409)
        self.assertEqual(self.post_feedback().status_code, 409)
        self.assertEqual(self.client.get(self.base + "/reviews").status_code, 404)
        self.report()
        with Session(self.engine) as db:
            db.get(Couple, self.couple).status = "paused"
            db.commit()
        self.assertEqual(self.post_confirmation().status_code, 409)
        self.assertEqual(self.post_feedback().status_code, 409)
        self.assertEqual(self.client.get(self.base + "/reviews").status_code, 200)

    def test_outsider_can_neither_view_nor_submit(self):
        self.report()
        self.actor = self.x
        self.assertEqual(self.client.get(self.base + "/reviews").status_code, 404)
        self.assertEqual(self.post_confirmation().status_code, 404)
        self.assertEqual(self.post_feedback().status_code, 404)

    def test_unauthenticated_rejected(self):
        self.report()
        del app.dependency_overrides[get_current_user_id]
        self.assertEqual(self.client.get(self.base + "/reviews").status_code, 401)
        self.assertEqual(self.client.post(self.base + "/confirmation", json={"confirmation": "confirmed"}).status_code, 401)
        self.assertEqual(self.client.post(self.base + "/feedback", json={"satisfaction_score": 4}).status_code, 401)


class TestStep13Migration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "step13.sqlite3"
        self.env = dict(os.environ, COUPLEJUDGE_MIGRATION_SQLITE_PATH=str(self.path), PYTHONIOENCODING="utf-8", PYTHONUTF8="1")

    def run_cmd(self, *args):
        return subprocess.run([sys.executable, *args], cwd=BACKEND, env=self.env, text=True, capture_output=True, encoding="utf-8", timeout=30)

    def test_upgrade_preserves_old_users_decisions_and_backup(self):
        r = self.run_cmd("-m", "alembic", "-c", "alembic.ini", "upgrade", "0002_outcomes")
        self.assertEqual(r.returncode, 0, r.stderr)
        with closing(sqlite3.connect(self.path)) as db:
            aid, bid, cid, did = (uuid4().hex for _ in range(4))
            db.execute("INSERT INTO users (user_id,user_name,role,is_couple_linked,long_distance) VALUES (?,?,?,?,?)", (aid, "原用户A", "user", 0, 0))
            db.execute("INSERT INTO users (user_id,user_name,role,is_couple_linked,long_distance) VALUES (?,?,?,?,?)", (bid, "原用户B", "user", 0, 0))
            db.execute("INSERT INTO couples (couple_id,partner_a_id,partner_b_id,status) VALUES (?,?,?,?)", (cid, aid, bid, "active"))
            db.execute("INSERT INTO decisions (case_id,created_by,couple_id,title,option_a,option_b,final_choice,final_decision,outcome_reported_by,outcome_submitted,status,satisfaction_score) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (did,aid,cid,"历史决策","火锅","烧烤","option_a","火锅",aid,1,"completed",3))
            db.commit()
        r = self.run_cmd("-m", "scripts.upgrade_step13")
        self.assertEqual(r.returncode, 0, r.stderr)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT version_num FROM alembic_version").fetchone()[0], "0003_outcome_reviews")
            self.assertEqual(db.execute("SELECT user_name FROM users WHERE user_id=?", (aid,)).fetchone()[0], "原用户A")
            self.assertEqual(db.execute("SELECT final_choice,satisfaction_score FROM decisions WHERE case_id=?", (did,)).fetchone(), ("option_a", 3))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM outcome_reviews").fetchone()[0], 0)
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(len(list((self.path.parent / "backups").glob("*.sqlite3"))), 1)
        # This historical test stops at 0003. Upgrade further before the
        # current-head drift check; never alter the original 0003 assertions.
        r = self.run_cmd("-m", "alembic", "-c", "alembic.ini", "upgrade", "head")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.run_cmd("-m", "alembic", "-c", "alembic.ini", "check")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_refuses_repeat_upgrade_and_wrong_schema(self):
        self.assertEqual(self.run_cmd("-m", "alembic", "-c", "alembic.ini", "upgrade", "head").returncode, 0)
        r = self.run_cmd("-m", "scripts.upgrade_step13")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("升级未完成", r.stderr)
        self.assertEqual(len(list((self.path.parent / "backups").glob("*.sqlite3"))), 0)


if __name__ == "__main__":
    unittest.main()
