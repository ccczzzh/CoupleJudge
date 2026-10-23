"""Step18 partner ownership, deterministic feasibility, auth, migration safety."""
from contextlib import closing
import os
from pathlib import Path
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
from app.models import Base, Couple, Decision, DecisionConstraint, CompromiseRecord, User
from app.services.decision_recommendations import formulate_recommendation
from app.services.keyword_weighted_random import RULE_VERSION as KEYWORD_RULE_VERSION

BACKEND = Path(__file__).resolve().parents[1]


class Step18APITests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite+pysqlite://", poolclass=StaticPool,
                                    connect_args={"check_same_thread": False})
        @event.listens_for(self.engine, "connect")
        def fk(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as db:
            a, b, x = [User(user_name=n) for n in ("A", "B", "X")]
            db.add_all((a, b, x)); db.flush()
            couple = Couple(partner_a_id=a.user_id, partner_b_id=b.user_id, status="active")
            db.add(couple); db.flush()
            dec = Decision(created_by=a.user_id, couple_id=couple.couple_id,
                           title="晚餐", decision_type="food", option_a="火锅", reason_a="想吃辣",
                           option_b="烧烤", reason_b="好久没吃", status="created")
            db.add(dec); db.commit()
            self.a, self.b, self.x = a.user_id, b.user_id, x.user_id
            self.case, self.couple_id = dec.case_id, couple.couple_id
        self.actor = self.a
        def override_db():
            with Session(self.engine) as db:
                yield db
        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_current_user_id] = lambda: self.actor
        self.client = TestClient(app)
        self.constraints_url = f"/api/v1/decisions/{self.case}/constraints"
        self.rec_url = f"/api/v1/decisions/{self.case}/recommendation"

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        self.engine.dispose()

    def payload(self, cost, *, budget=3000, minutes=60, duration=45, currency="GBP", required=None, offered=None):
        return {"currency": currency, "budget_max_minor": budget,
                "available_minutes": minutes, "required_features": required or [],
                "option_cost_minor": cost, "option_minutes": duration,
                "offered_features": offered or []}

    def submit(self, side, **changes):
        self.actor = self.a if side == "A" else self.b
        cost = changes.pop("cost", 1500 if side == "A" else 4000)
        return self.client.patch(self.constraints_url, json=self.payload(cost, **changes))

    def both(self, **adjust):
        self.assertEqual(self.submit("A", **adjust.get("a", {})).status_code, 200)
        self.assertEqual(self.submit("B", **adjust.get("b", {})).status_code, 200)
        self.actor = self.a

    def test_one_partner_cannot_trigger_structured_recommendation(self):
        self.assertEqual(self.submit("A").status_code, 200)
        self.assertEqual(self.client.post(self.rec_url).status_code, 409)
        with Session(self.engine) as db:
            self.assertEqual(db.get(Decision, self.case).status, "created")

    def test_constraints_are_owned_and_readable_by_both_members(self):
        self.both()
        self.assertEqual(self.client.get(self.constraints_url).json()["partner_a"]["side"], "A")
        self.assertEqual(self.client.get(self.constraints_url).json()["partner_b"]["side"], "B")
        self.actor = self.b
        self.assertEqual(self.client.get(self.constraints_url).status_code, 200)
        with Session(self.engine) as db:
            rows=db.query(DecisionConstraint).order_by(DecisionConstraint.side).all()
            self.assertEqual([r.submitted_by for r in rows], [self.a,self.b])
            self.assertEqual([r.option_cost_minor for r in rows], [1500,4000])

    def test_a_feasible_b_over_budget(self):
        self.both()
        response=self.client.post(self.rec_url)
        self.assertEqual(response.status_code,201,response.text)
        self.assertEqual(response.json()["strategy"],"option_a_feasible")
        self.assertEqual(response.json()["rule_version"],"rules-v2.1-random")
        self.assertIn("预算",response.json()["recommendation_reason"])
        self.assertEqual(self.client.get(self.rec_url).json(),response.json())

    def test_b_feasible_a_over_time_limit(self):
        self.both(a={"duration":120,"cost":1500}, b={"duration":30,"cost":1500})
        res=self.client.post(self.rec_url)
        self.assertEqual(res.status_code,201,res.text)
        self.assertEqual(res.json()["strategy"],"option_b_feasible")
        self.assertIn("预计耗时",res.json()["recommendation_reason"])

    def test_both_feasible_no_forced_winner(self):
        self.both(b={"cost":2000})
        res=self.client.post(self.rec_url)
        self.assertEqual(res.status_code,201,res.text)
        self.assertEqual(res.json()["strategy"],"both_feasible")
        self.assertNotIn("优先讨论采用 A",res.json()["recommendation"])

    def test_neither_feasible(self):
        self.both(a={"cost":4000},b={"cost":5000})
        res=self.client.post(self.rec_url)
        self.assertEqual(res.status_code,201,res.text)
        self.assertEqual(res.json()["strategy"],"neither_feasible")

    def test_required_features_are_checked_for_both(self):
        self.both(a={"required":["vegetarian"], "offered":["vegetarian"]},
                  b={"cost":2000,"offered":[]})
        res=self.client.post(self.rec_url)
        self.assertEqual(res.status_code,201,res.text)
        self.assertEqual(res.json()["strategy"],"option_a_feasible")
        self.assertIn("素食",res.json()["recommendation_reason"])

    def test_budget_missing_cost_does_not_assume_feasible(self):
        self.both(a={"cost":None})
        res=self.client.post(self.rec_url)
        self.assertEqual(res.status_code,409)
        self.assertIn("费用",res.text)
        self.assertEqual(self.submit("A", cost=900).status_code,200)
        self.assertEqual(self.client.post(self.rec_url).status_code,201)

    def test_currency_mismatch_blocks_comparison(self):
        self.both(b={"currency":"CNY"})
        self.assertEqual(self.client.post(self.rec_url).status_code,409)
        self.assertEqual(self.submit("B", currency="GBP").status_code,200)
        self.assertEqual(self.client.post(self.rec_url).status_code,201)

    def test_safety_warning_overrides_math(self):
        self.both()
        with Session(self.engine) as db:
            db.get(Decision,self.case).reason_b="对方威胁我"
            db.commit()
        res=self.client.post(self.rec_url)
        self.assertEqual(res.status_code,201,res.text)
        self.assertEqual(res.json()["strategy"],"safety_support")
        self.assertNotIn("可优先讨论",res.json()["recommendation"])

    def test_inputs_frozen_after_generation(self):
        self.both()
        self.assertEqual(self.client.post(self.rec_url).status_code,201)
        self.assertEqual(self.submit("A",cost=100).status_code,409)
        self.assertFalse(self.client.get(self.constraints_url).json()["editable"])

    def test_invalid_payload_rejected(self):
        self.assertEqual(self.client.patch(self.constraints_url,json={"currency":"GBP","budget_max_minor":-3}).status_code,422)
        self.assertEqual(self.client.patch(self.constraints_url,json={"option_cost_minor":700}).status_code,422)
        self.assertEqual(self.client.patch(self.constraints_url,json={"actor_user_id":str(self.b)}).status_code,422)
        self.assertEqual(self.client.patch(self.constraints_url,json={"required_features":["evil"]}).status_code,422)
        self.assertEqual(self.client.patch(self.constraints_url,json={"required_features":["indoor","indoor"]}).status_code,422)

    def test_outsider_and_unauthenticated_are_denied(self):
        self.actor=self.x
        self.assertEqual(self.client.get(self.constraints_url).status_code,404)
        self.assertEqual(self.client.patch(self.constraints_url,json=self.payload(100)).status_code,404)
        del app.dependency_overrides[get_current_user_id]
        self.assertEqual(self.client.get(self.constraints_url).status_code,401)
        self.assertEqual(self.client.patch(self.constraints_url,json=self.payload(100)).status_code,401)

    def test_cannot_submit_before_own_proposal(self):
        with Session(self.engine) as db:
            db.get(Decision,self.case).reason_a=None
            db.commit()
        self.assertEqual(self.submit("A").status_code,409)
        self.assertEqual(self.submit("B").status_code,200)

    def test_history_does_not_change_structured_result(self):
        self.both()
        first=self.client.post(self.rec_url).json()
        with Session(self.engine) as db:
            db.add(CompromiseRecord(case_id=self.case, compromising_user_id=self.a,
                                    supported_user_id=self.b, confirmed_revision=None))
            db.commit()
        after=self.client.get(self.rec_url).json()
        self.assertEqual(first,after)
        self.assertEqual(after["strategy"],"option_a_feasible")

    def test_keyword_version_and_legacy_null_version_fallback(self):
        # New unstructured, non-identical cases use the keyword lottery.
        current = self.client.post(self.rec_url)
        self.assertEqual(current.status_code, 201, current.text)
        self.assertEqual(current.json()["strategy"], "keyword_weighted_random")
        self.assertEqual(current.json()["rule_version"], KEYWORD_RULE_VERSION)
        self.assertEqual(self.client.get(self.rec_url).json()["rule_version"], KEYWORD_RULE_VERSION)

        # Emulate an actual historical template recommendation with old NULL
        # metadata; do not relabel a newly drawn lottery recommendation as V1.
        with Session(self.engine) as db:
            d = db.get(Decision, self.case)
            legacy = formulate_recommendation(d)
            self.assertEqual(legacy.strategy, "guided_compromise")
            d.recommendation = legacy.recommendation
            d.recommendation_reason = legacy.recommendation_reason
            d.recommendation_rule_version = None
            d.recommendation_strategy = None
            d.recommendation_category = None
            db.commit()
        legacy_response = self.client.get(self.rec_url)
        self.assertEqual(legacy_response.status_code, 200, legacy_response.text)
        self.assertEqual(legacy_response.json()["rule_version"], "rules-v1")
        self.assertEqual(legacy_response.json()["recommendation"], legacy.recommendation)

    def test_proposal_and_constraints_stay_separately_owned(self):
        self.both()
        with Session(self.engine) as db:
            d=db.get(Decision,self.case)
            self.assertEqual(d.option_a,"火锅")
            self.assertEqual(d.option_b,"烧烤")
        self.assertEqual(self.submit("A",cost=700).status_code,200)
        with Session(self.engine) as db:
            self.assertEqual(db.query(DecisionConstraint).filter_by(side="B").one().option_cost_minor,4000)


class Step18MigrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="cj18_")
        self.path=Path(self.tmp.name)/"step18.sqlite3"

    def tearDown(self):
        self.tmp.cleanup()

    def cmd(self,*args):
        env=os.environ.copy()
        env["COUPLEJUDGE_MIGRATION_SQLITE_PATH"]=str(self.path)
        env["PYTHONUTF8"]="1"
        return subprocess.run([sys.executable,*args],cwd=BACKEND,env=env,
                              capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=65)

    def test_migration_preserves_preexisting_records_and_autogenerate_check(self):
        result=self.cmd("-m","alembic","-c","alembic.ini","upgrade","0005_love_bank")
        self.assertEqual(result.returncode,0,result.stderr)
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("INSERT INTO users (user_id, user_name, role, is_couple_linked, long_distance) VALUES (?, ?, 'user', 0, 0)",(uuid4().hex,"old-user"))
            db.commit()
        result=self.cmd("-m","scripts.upgrade_step18")
        self.assertEqual(result.returncode,0,result.stderr)
        with closing(sqlite3.connect(self.path)) as db:
            rev=db.execute("SELECT version_num FROM alembic_version").fetchone()[0]
            self.assertEqual(rev,"0006_decision_constraints")
            self.assertEqual(db.execute("SELECT user_name FROM users").fetchone()[0],"old-user")
            tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertIn("decision_constraints",tables)
        # Step18 stays at its historical 0006 revision; current metadata has
        # new invitation columns added by Step22.8, so advance a TEST db to head.
        self.assertEqual(self.cmd("-m","alembic","-c","alembic.ini","upgrade","head").returncode,0)
        self.assertEqual(self.cmd("-m","alembic","-c","alembic.ini","check").returncode,0)
        self.assertEqual(self.cmd("-m","scripts.upgrade_step18").returncode,1)
        self.assertTrue(list((self.path.parent/"backups").glob("*_before_step18_*.sqlite3")))

    def test_wrong_version_refused_without_backup(self):
        self.assertEqual(self.cmd("-m","alembic","-c","alembic.ini","upgrade","0004_outcome_revisions").returncode,0)
        res=self.cmd("-m","scripts.upgrade_step18")
        self.assertEqual(res.returncode,1)
        self.assertFalse((self.path.parent/"backups").exists())

if __name__ == "__main__":
    unittest.main()
