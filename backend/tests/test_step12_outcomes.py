"""Step 12: shared outcome semantics, authorisation and database migration."""
from contextlib import closing
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.dependencies import get_current_user_id
from app.main import app
from app.models import Base, CompromiseRecord, Couple, Decision, User

BACKEND = Path(__file__).resolve().parents[1]


class TestStep12OutcomeAPI(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        @event.listens_for(self.engine, "connect")
        def fk(dbapi, _):
            dbapi.execute("PRAGMA foreign_keys=ON")
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as s:
            a, b, x = (User(user_name=n) for n in ("A", "B", "outsider"))
            s.add_all((a, b, x))
            s.flush()
            couple = Couple(partner_a_id=a.user_id, partner_b_id=b.user_id, status="active")
            s.add(couple)
            s.flush()
            decision = Decision(
                title="今晚吃什么", created_by=a.user_id, couple_id=couple.couple_id,
                option_a="火锅", reason_a="喜欢辣", option_b="烧烤", reason_b="喜欢肉",
                status="created",
            )
            s.add(decision)
            s.commit()
            self.a, self.b, self.x = a.user_id, b.user_id, x.user_id
            self.case_id, self.couple_id = decision.case_id, couple.couple_id
        self.actor = self.a
        def fake_db():
            with Session(self.engine) as s:
                yield s
        app.dependency_overrides[get_db] = fake_db
        app.dependency_overrides[get_current_user_id] = lambda: self.actor
        self.client = TestClient(app)
        self.path = f"/api/v1/decisions/{self.case_id}/outcome"

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        self.engine.dispose()

    def test_option_a_owned_by_a_and_selected_by_b(self):
        self.actor = self.b
        response = self.client.post(self.path, json={
            "final_choice": "option_a", "satisfaction_score": 4,
            "would_repeat": "yes", "resolved": True,
        })
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["final_decision"], "火锅")
        self.assertEqual(response.json()["reported_by"], str(self.b))
        self.assertFalse(response.json()["mutually_confirmed"])
        self.actor = self.a
        self.assertEqual(self.client.get(self.path).json()["final_choice"], "option_a")
        with Session(self.engine) as s:
            d = s.get(Decision, self.case_id)
            self.assertEqual(d.status, "completed")
            self.assertTrue(d.outcome_submitted)
            self.assertEqual(s.query(CompromiseRecord).count(), 0)

    def test_option_b_and_optional_feedback(self):
        result = self.client.post(self.path, json={"final_choice": "option_b"})
        self.assertEqual(result.status_code, 201, result.text)
        self.assertEqual(result.json()["final_decision"], "烧烤")
        self.assertIsNone(result.json()["satisfaction_score"])

    def test_other_requires_detail(self):
        self.assertEqual(self.client.post(self.path, json={"final_choice": "other"}).status_code, 422)
        self.assertEqual(self.client.post(self.path, json={"final_choice": "other", "other_detail": "   "}).status_code, 422)
        result = self.client.post(self.path, json={"final_choice": "other", "other_detail": "  在家做饭  "})
        self.assertEqual(result.status_code, 201, result.text)
        self.assertEqual(result.json()["final_decision"], "在家做饭")

    def test_undecided_has_no_final_decision(self):
        result = self.client.post(self.path, json={"final_choice": "undecided"})
        self.assertEqual(result.status_code, 201, result.text)
        self.assertIsNone(result.json()["final_decision"])

    def test_cannot_double_submit_or_modify_proposals_after_outcome(self):
        self.assertEqual(self.client.post(self.path, json={"final_choice": "option_a"}).status_code, 201)
        self.actor = self.b
        self.assertEqual(self.client.post(self.path, json={"final_choice": "option_b"}).status_code, 409)
        self.assertEqual(self.client.patch(f"/api/v1/decisions/{self.case_id}/proposal", json={"option":"变更"}).status_code, 409)

    def test_outsider_cannot_submit_or_read(self):
        self.actor = self.x
        self.assertEqual(self.client.post(self.path, json={"final_choice": "option_a"}).status_code, 404)
        self.assertEqual(self.client.get(self.path).status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/decisions/{uuid4()}/outcome").status_code, 404)

    def test_no_auth_returns_401(self):
        del app.dependency_overrides[get_current_user_id]
        self.assertEqual(self.client.post(self.path, json={"final_choice": "option_a"}).status_code, 401)
        self.assertEqual(self.client.get(self.path).status_code, 401)

    def test_invalid_inputs_rejected_without_changes(self):
        for payload in (
            {"final_choice":"a"}, {"final_choice":"option_a", "satisfaction_score":6},
            {"final_choice":"option_b", "other_detail":"误填"},
            {"final_choice":"option_b", "outcome_reported_by":str(self.x)},
        ):
            self.assertEqual(self.client.post(self.path, json=payload).status_code, 422)
        self.assertEqual(self.client.get(self.path).status_code, 404)

    def test_two_proposals_and_active_couple_required(self):
        with Session(self.engine) as s:
            d = s.get(Decision, self.case_id)
            d.option_b = None
            s.commit()
        self.assertEqual(self.client.post(self.path, json={"final_choice":"option_a"}).status_code, 409)
        with Session(self.engine) as s:
            s.get(Decision, self.case_id).option_b = "烧烤"
            s.get(Couple, self.couple_id).status = "paused"
            s.commit()
        self.assertEqual(self.client.post(self.path, json={"final_choice":"option_a"}).status_code, 409)

    def test_outcome_can_be_reported_even_without_ai_recommendation(self):
        response = self.client.post(self.path, json={"final_choice":"option_a"})
        self.assertEqual(response.status_code, 201, response.text)
        with Session(self.engine) as s:
            self.assertIsNone(s.get(Decision, self.case_id).recommendation)


class TestStep12Migration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dbfile = Path(self.tmp.name) / "step12.sqlite3"
        self.env = dict(os.environ, COUPLEJUDGE_MIGRATION_SQLITE_PATH=str(self.dbfile), PYTHONIOENCODING="utf-8", PYTHONUTF8="1")

    def _cmd(self, *args):
        return subprocess.run([sys.executable, *args], cwd=BACKEND, env=self.env, encoding="utf-8", text=True, capture_output=True)

    def test_migration_preserves_old_rows_and_revision(self):
        r = self._cmd("-m", "alembic", "-c", "alembic.ini", "upgrade", "0001_initial")
        self.assertEqual(r.returncode, 0, r.stderr)
        with closing(sqlite3.connect(self.dbfile)) as db:
            uid = uuid4().hex
            bid = uuid4().hex
            cid = uuid4().hex
            compromise_id = uuid4().hex
            for id_value, name in ((uid, "历史数据"), (bid, "另一人")):
                db.execute("INSERT INTO users (user_id, user_name, role, is_couple_linked, long_distance) VALUES (?,?,?,?,?)", (id_value,name,"user",0,0))
            couple_id = uuid4().hex
            db.execute("INSERT INTO couples (couple_id,partner_a_id,partner_b_id,status) VALUES (?,?,?,?)", (couple_id,uid,bid,"active"))
            db.execute("INSERT INTO decisions (case_id,created_by,couple_id,title,option_a,option_b,outcome_submitted,status) VALUES (?,?,?,?,?,?,?,?)", (cid,uid,couple_id,"旧决策","火锅","烧烤",0,"created"))
            db.execute("INSERT INTO compromise_records (compromise_id,case_id,compromising_user_id,supported_user_id) VALUES (?,?,?,?)", (compromise_id,cid,bid,uid))
            db.commit()
        r = self._cmd("-m", "scripts.upgrade_step12")
        self.assertEqual(r.returncode, 0, r.stderr)
        with closing(sqlite3.connect(self.dbfile)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM users").fetchone()[0], 2)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM decisions").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM compromise_records").fetchone()[0], 1)
            db.execute("PRAGMA foreign_keys=ON")
            self.assertFalse(db.execute("PRAGMA foreign_key_check").fetchall())
            self.assertEqual(db.execute("SELECT version_num FROM alembic_version").fetchone()[0], "0002_outcomes")
            names = {row[1] for row in db.execute("PRAGMA table_info(decisions)")}
            self.assertTrue({"final_choice", "outcome_reported_by"}.issubset(names))
        r = self._cmd("-m", "alembic", "-c", "alembic.ini", "upgrade", "head")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self._cmd("-m", "alembic", "-c", "alembic.ini", "check")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(list((self.dbfile.parent / "backups").glob("*.sqlite3"))), 1)

    def test_repeat_upgrade_refused(self):
        self.assertEqual(self._cmd("-m", "alembic", "-c", "alembic.ini", "upgrade", "head").returncode, 0)
        r = self._cmd("-m", "scripts.upgrade_step12")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("升级未完成", r.stderr)

    def test_legacy_baseline_and_then_upgrade(self):
        self.assertEqual(self._cmd("-m", "alembic", "-c", "alembic.ini", "upgrade", "0001_initial").returncode, 0)
        with closing(sqlite3.connect(self.dbfile)) as db:
            db.execute("DROP TABLE alembic_version")
        self.assertEqual(self._cmd("-m", "scripts.baseline_existing_db").returncode, 0)
        self.assertEqual(self._cmd("-m", "scripts.upgrade_step12").returncode, 0)


if __name__ == "__main__":
    unittest.main()
