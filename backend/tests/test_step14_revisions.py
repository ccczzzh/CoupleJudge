"""Step 14: disputed result corrections, immutable history and migration safety."""
from datetime import datetime, timezone
from contextlib import closing
from pathlib import Path
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.dependencies import get_current_user_id
from app.main import app
from app.models import Base, Couple, CurrentCoupleMembership, Decision, OutcomeReview, OutcomeReviewArchive, OutcomeRevision, CompromiseRecord, User

BACKEND = Path(__file__).resolve().parents[1]


class TestStep14OutcomeRevisions(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite+pysqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        @event.listens_for(self.engine, "connect")
        def fk(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as db:
            people = [User(user_name=n, is_couple_linked=(n != "X")) for n in ("A", "B", "X")]
            db.add_all(people); db.flush()
            couple = Couple(partner_a_id=people[0].user_id, partner_b_id=people[1].user_id, status="active")
            db.add(couple); db.flush()
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            db.add_all([
                CurrentCoupleMembership(user_id=people[0].user_id, couple_id=couple.couple_id, side="A", created_at=now),
                CurrentCoupleMembership(user_id=people[1].user_id, couple_id=couple.couple_id, side="B", created_at=now),
            ])
            case = Decision(created_by=people[0].user_id, couple_id=couple.couple_id, title="去哪儿", option_a="海边", option_b="公园", status="created")
            db.add(case); db.commit()
            self.a, self.b, self.x = [p.user_id for p in people]
            self.case, self.couple = case.case_id, couple.couple_id
        self.actor = self.a
        def fake_db():
            with Session(self.engine) as session:
                yield session
        app.dependency_overrides[get_db] = fake_db
        app.dependency_overrides[get_current_user_id] = lambda: self.actor
        self.client = TestClient(app)
        self.url = f"/api/v1/decisions/{self.case}/outcome"

    def tearDown(self):
        self.client.close(); app.dependency_overrides.clear(); self.engine.dispose()

    def report(self, choice="option_a"):
        r = self.client.post(self.url, json={"final_choice": choice, "satisfaction_score": 4, "would_repeat": "yes", "resolved": True})
        self.assertEqual(r.status_code, 201, r.text)
        return r

    def confirm(self, value="confirmed", *, version=None):
        payload = {"confirmation": value}
        if version is not None:
            payload["expected_revision"] = version
        return self.client.post(self.url + "/confirmation", json=payload)

    def feedback(self, score=4):
        return self.client.post(self.url + "/feedback", json={"satisfaction_score": score})

    def revise(self, choice="option_b", *, version=1, detail=None, reason="修正双方沟通结果"):
        return self.client.post(self.url + "/revision", json={"expected_revision": version, "final_choice": choice, "other_detail": detail, "reason": reason})

    def dispute(self, *, version=None):
        self.actor = self.b
        response = self.confirm("disputed", version=version)
        self.assertEqual(response.status_code, 201, response.text)
        self.actor = self.a

    def test_cannot_revise_without_dispute(self):
        self.report()
        r = self.revise()
        self.assertEqual(r.status_code, 409)
        self.assertIn("提出异议", r.text)
        with Session(self.engine) as db:
            self.assertEqual(db.query(OutcomeRevision).count(), 0)

    def test_revision_resets_confirmations_preserves_private_history(self):
        self.report()
        self.assertEqual(self.confirm().status_code, 201)
        self.assertEqual(self.feedback(2).status_code, 201)
        self.dispute()
        self.actor = self.b
        self.assertEqual(self.feedback(5).status_code, 201)
        self.actor = self.a
        r = self.revise()
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["final_choice"], "option_b")
        self.assertEqual(r.json()["outcome_revision"], 2)
        self.assertFalse(r.json()["mutually_confirmed"])
        result = self.client.get(self.url + "/reviews").json()
        self.assertEqual(result["confirmation_count"], 0)
        self.assertEqual(result["disputed_count"], 0)
        self.assertEqual(result["feedback_count"], 0)
        self.assertIsNone(result["my_feedback"])
        with Session(self.engine) as db:
            decision = db.get(Decision, self.case)
            self.assertIsNone(decision.satisfaction_score)
            self.assertEqual(decision.option_a, "海边")
            self.assertEqual(decision.option_b, "公园")
            self.assertEqual(db.query(OutcomeRevision).count(), 1)
            self.assertEqual(db.query(OutcomeReviewArchive).count(), 2)
            self.assertEqual(db.get(OutcomeReviewArchive, (self.case, 1, self.a)).satisfaction_score, 2)
            self.assertEqual(db.get(OutcomeReviewArchive, (self.case, 1, self.b)).satisfaction_score, 5)
            self.assertEqual(db.query(CompromiseRecord).count(), 0)

    def test_reconfirmation_and_second_dispute_cycle(self):
        self.report(); self.dispute()
        self.assertEqual(self.revise().status_code, 200)
        # V2+ rejects unversioned stale-page submissions, even after locking.
        self.assertEqual(self.confirm().status_code, 409)
        self.assertEqual(self.feedback().status_code, 409)
        self.assertEqual(self.confirm(version=2).status_code, 201)
        self.actor = self.b
        self.assertEqual(self.confirm(version=2).status_code, 201)
        self.assertTrue(self.client.get(self.url + "/reviews").json()["mutually_confirmed"])
        self.actor = self.a
        self.assertEqual(self.revise("option_a", version=2).status_code, 409)

    def test_repeated_disputes_keep_all_versions(self):
        self.report(); self.dispute()
        self.assertEqual(self.revise("option_b", version=1).status_code, 200)
        self.dispute(version=2)
        self.assertEqual(self.revise("other", version=2, detail="去博物馆").status_code, 200)
        with Session(self.engine) as db:
            self.assertEqual(db.get(Decision, self.case).outcome_revision, 3)
            self.assertEqual([r.revision for r in db.query(OutcomeRevision).order_by(OutcomeRevision.revision)], [2,3])
            self.assertEqual(db.get(Decision, self.case).final_decision, "去博物馆")

    def test_only_reporter_may_revise_not_other_or_outsider(self):
        self.report(); self.dispute()
        self.actor = self.b
        self.assertEqual(self.revise().status_code, 409)
        self.actor = self.x
        self.assertEqual(self.revise().status_code, 404)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.actor = self.a
        self.assertEqual(self.revise().status_code, 200)

    def test_stale_duplicate_and_unchanged_are_blocked(self):
        self.report(); self.dispute()
        self.assertEqual(self.revise("option_a").status_code, 409)
        self.assertEqual(self.revise("option_b", version=10).status_code, 409)
        self.assertEqual(self.revise().status_code, 200)
        self.assertEqual(self.revise().status_code, 409)
        with Session(self.engine) as db:
            self.assertEqual(db.query(OutcomeRevision).count(), 1)

    def test_invalid_payloads_and_no_auth(self):
        self.report(); self.dispute()
        cases = (
            {"expected_revision": 1, "final_choice": "other", "reason": "why"},
            {"expected_revision": 1, "final_choice": "option_b", "other_detail": "extra", "reason": "why"},
            {"expected_revision": 0, "final_choice": "option_b", "reason": "why"},
            {"expected_revision": 1, "final_choice": "option_b", "reason": "  "},
            {"expected_revision": 1, "final_choice": "option_b", "reason": "why", "user_id": str(self.b)},
        )
        for data in cases:
            self.assertEqual(self.client.post(self.url + "/revision", json=data).status_code, 422)
        del app.dependency_overrides[get_current_user_id]
        self.assertEqual(self.revise().status_code, 401)

    def test_cannot_revise_when_couple_paused(self):
        self.report(); self.dispute()
        with Session(self.engine) as db:
            db.get(Couple, self.couple).status = "paused"
            db.commit()
        self.assertEqual(self.revise().status_code, 409)


class TestStep14Migration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "step14.sqlite3"
        self.env = dict(os.environ, COUPLEJUDGE_MIGRATION_SQLITE_PATH=str(self.path), PYTHONUTF8="1", PYTHONIOENCODING="utf-8")

    def run_cmd(self, *args):
        return subprocess.run([sys.executable, *args], cwd=BACKEND, env=self.env, text=True, capture_output=True, encoding="utf-8", timeout=60)

    def test_upgrade_preserves_existing_reviews_and_old_data(self):
        r = self.run_cmd("-m", "alembic", "-c", "alembic.ini", "upgrade", "0003_outcome_reviews")
        self.assertEqual(r.returncode, 0, r.stderr)
        with closing(sqlite3.connect(self.path)) as db:
            a, b, c, d = (uuid4().hex for _ in range(4))
            db.execute("INSERT INTO users (user_id,user_name,role,is_couple_linked,long_distance) VALUES (?,?,'user',0,0)", (a,"A"))
            db.execute("INSERT INTO users (user_id,user_name,role,is_couple_linked,long_distance) VALUES (?,?,'user',0,0)", (b,"B"))
            db.execute("INSERT INTO couples (couple_id,partner_a_id,partner_b_id,status) VALUES (?,?,?,'active')", (c,a,b))
            db.execute("INSERT INTO decisions (case_id,created_by,couple_id,title,option_a,option_b,final_choice,final_decision,outcome_reported_by,outcome_submitted,status,satisfaction_score) VALUES (?,?,?,?,?,?,?,?,?,1,'completed',4)", (d,a,c,"旧", "火锅", "烧烤", "option_a", "火锅", a))
            db.execute("INSERT INTO outcome_reviews (case_id,user_id,confirmation,satisfaction_score) VALUES (?,?,?,?)", (d,b,"disputed",1))
            db.commit()
        r = self.run_cmd("-m", "scripts.upgrade_step14")
        self.assertEqual(r.returncode, 0, r.stderr)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT version_num FROM alembic_version").fetchone()[0], "0004_outcome_revisions")
            self.assertEqual(db.execute("SELECT outcome_revision,final_choice,satisfaction_score FROM decisions WHERE case_id=?", (d,)).fetchone(), (1,"option_a",4))
            self.assertEqual(db.execute("SELECT confirmation,satisfaction_score FROM outcome_reviews WHERE case_id=?", (d,)).fetchone(), ("disputed",1))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM outcome_revisions").fetchone()[0], 0)
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(len(list((self.path.parent / "backups").glob("*.sqlite3"))), 1)
        self.assertEqual(self.run_cmd("-m", "alembic", "-c", "alembic.ini", "upgrade", "head").returncode, 0)
        self.assertEqual(self.run_cmd("-m", "alembic", "-c", "alembic.ini", "check").returncode, 0)

    def test_second_upgrade_blocked_without_adding_backup(self):
        self.assertEqual(self.run_cmd("-m", "alembic", "-c", "alembic.ini", "upgrade", "head").returncode, 0)
        r = self.run_cmd("-m", "scripts.upgrade_step14")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("升级未完成", r.stderr)
        self.assertFalse((self.path.parent / "backups").exists())


if __name__ == "__main__":
    unittest.main()
