"""Step15: mutually confirmed support only; privacy, revisions and schema migrations."""
from datetime import datetime, timezone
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
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.database import get_db
from app.dependencies import get_current_user_id
from app.main import app
from app.models import Base, CompromiseRecord, Couple, CurrentCoupleMembership, Decision, OutcomeReview, User

BACKEND = Path(__file__).resolve().parents[1]


class TestLoveBankAPI(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite+pysqlite://", poolclass=StaticPool,
                                    connect_args={"check_same_thread": False})
        @event.listens_for(self.engine, "connect")
        def fk(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as db:
            a, b, x = [User(user_name=n, is_couple_linked=(n != "outsider")) for n in ("A", "B", "outsider")]
            db.add_all([a,b,x]); db.flush()
            couple = Couple(partner_a_id=a.user_id, partner_b_id=b.user_id, status="active")
            db.add(couple); db.flush()
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            db.add_all([
                CurrentCoupleMembership(user_id=a.user_id, couple_id=couple.couple_id, side="A", created_at=now),
                CurrentCoupleMembership(user_id=b.user_id, couple_id=couple.couple_id, side="B", created_at=now),
            ])
            db.commit()
            self.a, self.b, self.x = a.user_id, b.user_id, x.user_id
            self.couple = couple.couple_id
        self.actor = self.a
        def get_test_db():
            with Session(self.engine) as db:
                yield db
        app.dependency_overrides[get_db] = get_test_db
        app.dependency_overrides[get_current_user_id] = lambda: self.actor
        self.client = TestClient(app)
        self.summary_url = f"/api/v1/couples/{self.couple}/love-bank"

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        self.engine.dispose()

    def new_case(self):
        with Session(self.engine) as db:
            d=Decision(created_by=self.a, couple_id=self.couple, title="test", option_a="火锅", option_b="烧烤", status="created", recommendation="保持互相尊重")
            db.add(d); db.commit()
            return d.case_id

    def url(self, cid):
        return f"/api/v1/decisions/{cid}/outcome"

    def report(self, cid, choice="option_a", detail=None):
        payload={"final_choice":choice,"satisfaction_score":4}
        if detail is not None: payload["other_detail"] = detail
        r=self.client.post(self.url(cid), json=payload)
        self.assertEqual(r.status_code, 201, r.text)

    def confirm(self, cid, who, value="confirmed", *, version=None):
        self.actor=who
        payload={"confirmation":value}
        if version is not None: payload["expected_revision"] = version
        return self.client.post(self.url(cid)+"/confirmation", json=payload)

    def summary(self):
        return self.client.get(self.summary_url)

    def test_initially_empty_and_no_entry_before_both_confirm(self):
        cid=self.new_case(); self.report(cid)
        self.assertEqual(self.summary().json()["verified_decisions"], 0)
        self.assertEqual(self.confirm(cid,self.a).status_code,201)
        self.assertEqual(self.summary().json()["verified_decisions"], 0)
        with Session(self.engine) as db: self.assertEqual(db.query(CompromiseRecord).count(),0)

    def test_choice_a_creates_once_and_records_b_supporting_a(self):
        cid=self.new_case(); self.report(cid,"option_a")
        self.assertEqual(self.confirm(cid,self.b).status_code,201)
        r=self.confirm(cid,self.a)
        self.assertEqual(r.status_code,201,r.text)
        data=self.summary().json()
        self.assertEqual(data["partner_a_supported_b"],0)
        self.assertEqual(data["partner_b_supported_a"],1)
        self.assertEqual(data["latest_supporter"],"B")
        self.assertEqual(data["latest_consecutive_support_count"],1)
        self.assertEqual(self.confirm(cid,self.a).status_code,409)
        with Session(self.engine) as db:
            rows=db.query(CompromiseRecord).all()
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0].compromising_user_id,self.b)
            self.assertEqual(rows[0].supported_user_id,self.a)
            self.assertEqual(rows[0].confirmed_revision,1)
            self.assertEqual(db.get(Decision,cid).recommendation,"保持互相尊重")

    def test_choice_b_and_consecutive_support_sequence(self):
        for choice in ("option_b","option_b","option_a"):
            cid=self.new_case(); self.report(cid,choice)
            self.assertEqual(self.confirm(cid,self.a).status_code,201)
            self.assertEqual(self.confirm(cid,self.b).status_code,201)
        obj=self.summary().json()
        self.assertEqual(obj["verified_decisions"],3)
        self.assertEqual(obj["partner_a_supported_b"],2)
        self.assertEqual(obj["partner_b_supported_a"],1)
        self.assertEqual(obj["latest_supporter"],"B")
        self.assertEqual(obj["latest_consecutive_support_count"],1)

    def test_dispute_other_undecided_not_counted(self):
        disputed=self.new_case(); self.report(disputed)
        self.confirm(disputed,self.a)
        self.assertEqual(self.confirm(disputed,self.b,"disputed").status_code,201)
        for choice,detail in (("other","在家吃"),("undecided",None)):
            cid=self.new_case(); self.report(cid,choice,detail)
            self.confirm(cid,self.a); self.confirm(cid,self.b)
        self.actor=self.a
        self.assertEqual(self.summary().json()["verified_decisions"],0)
        with Session(self.engine) as db: self.assertEqual(db.query(CompromiseRecord).count(),0)

    def test_revision_resets_confirmations_and_only_current_one_counts(self):
        cid=self.new_case(); self.report(cid,"option_a")
        self.confirm(cid,self.b,"disputed")
        self.actor=self.a
        response=self.client.post(self.url(cid)+"/revision",json={"expected_revision":1,"final_choice":"option_b","reason":"纠正结果"})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(self.summary().json()["verified_decisions"],0)
        # Version 2 requires an explicit revision; legacy unversioned V1 still works.
        self.assertEqual(self.confirm(cid,self.a).status_code,409)
        self.assertEqual(self.confirm(cid,self.a,version=2).status_code,201)
        self.assertEqual(self.confirm(cid,self.b,version=2).status_code,201)
        self.assertEqual(self.summary().json()["partner_a_supported_b"],1)
        with Session(self.engine) as db:
            self.assertEqual(db.query(CompromiseRecord).one().confirmed_revision,2)

    def test_outsider_cannot_read_and_no_auth_returns_401(self):
        self.actor=self.x
        self.assertEqual(self.summary().status_code,404)
        del app.dependency_overrides[get_current_user_id]
        self.assertEqual(self.summary().status_code,401)

    def test_cannot_read_unlinked_and_legacy_event_not_counted(self):
        cid=self.new_case()
        with Session(self.engine) as db:
            db.add(CompromiseRecord(case_id=cid,compromising_user_id=self.a,supported_user_id=self.b))
            db.commit()
        self.assertEqual(self.summary().json()["verified_decisions"],0)
        with Session(self.engine) as db:
            db.get(Couple,self.couple).status="paused"
            db.commit()
        self.assertEqual(self.summary().status_code,409)

    def test_database_prevents_duplicate_case_records(self):
        cid=self.new_case()
        with Session(self.engine) as db:
            db.add(CompromiseRecord(case_id=cid,compromising_user_id=self.a,supported_user_id=self.b))
            db.commit()
        with Session(self.engine) as db:
            db.add(CompromiseRecord(case_id=cid,compromising_user_id=self.a,supported_user_id=self.b))
            with self.assertRaises(IntegrityError): db.commit()
            db.rollback()


class TestStep15Migration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/"step15.sqlite3"
        self.env=dict(os.environ,COUPLEJUDGE_MIGRATION_SQLITE_PATH=str(self.db),PYTHONUTF8="1",PYTHONIOENCODING="utf-8")

    def run_cmd(self,*parts):
        return subprocess.run([sys.executable,*parts],cwd=BACKEND,env=self.env,
                              encoding="utf-8",text=True,capture_output=True,timeout=90)

    def test_preserve_existing_legacy_and_no_backfill(self):
        p=self.run_cmd("-m","alembic","-c","alembic.ini","upgrade","0004_outcome_revisions")
        self.assertEqual(p.returncode,0,p.stderr)
        with closing(sqlite3.connect(self.db)) as c:
            a,b,cou,cas,record=[uuid4().hex for _ in range(5)]
            c.execute("INSERT INTO users (user_id,user_name,role,is_couple_linked,long_distance) VALUES (?,?,'user',0,0)",(a,"A"))
            c.execute("INSERT INTO users (user_id,user_name,role,is_couple_linked,long_distance) VALUES (?,?,'user',0,0)",(b,"B"))
            c.execute("INSERT INTO couples (couple_id,partner_a_id,partner_b_id,status) VALUES (?,?,?,'active')",(cou,a,b))
            c.execute("INSERT INTO decisions (case_id,created_by,couple_id,title,option_a,option_b,status,outcome_submitted) VALUES (?,?,?,?,?,?,?,0)",(cas,a,cou,"历史","火锅","烤肉","created"))
            c.execute("INSERT INTO compromise_records (compromise_id,case_id,compromising_user_id,supported_user_id) VALUES (?,?,?,?)",(record,cas,b,a))
            c.commit()
        p=self.run_cmd("-m","scripts.upgrade_step15")
        self.assertEqual(p.returncode,0,p.stderr)
        with closing(sqlite3.connect(self.db)) as c:
            self.assertEqual(c.execute("SELECT version_num FROM alembic_version").fetchone()[0],"0005_love_bank")
            self.assertEqual(c.execute("SELECT confirmed_revision FROM compromise_records").fetchone()[0],None)
            self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(),[])
            self.assertEqual(c.execute("SELECT count(*) FROM compromise_records").fetchone()[0],1)
        self.assertEqual(len(list((self.db.parent/"backups").glob("*.sqlite3"))),1)
        # This historical Step15 assertion runs before later-version migrations;
        # check current metadata only after advancing to the latest head.
        p=self.run_cmd("-m","alembic","-c","alembic.ini","upgrade","head")
        self.assertEqual(p.returncode,0,p.stderr)
        p=self.run_cmd("-m","alembic","-c","alembic.ini","check")
        self.assertEqual(p.returncode,0,p.stderr)

    def test_repeat_upgrade_fails_and_no_extra_backup(self):
        self.assertEqual(self.run_cmd("-m","alembic","-c","alembic.ini","upgrade","head").returncode,0)
        p=self.run_cmd("-m","scripts.upgrade_step15")
        self.assertNotEqual(p.returncode,0)
        self.assertFalse((self.db.parent/"backups").exists())

    def test_duplicate_legacy_preflight_rejects_without_mutation(self):
        self.assertEqual(self.run_cmd("-m","alembic","-c","alembic.ini","upgrade","0004_outcome_revisions").returncode,0)
        with closing(sqlite3.connect(self.db)) as c:
            a,b,cou,cas=[uuid4().hex for _ in range(4)]
            c.execute("INSERT INTO users (user_id,user_name,role,is_couple_linked,long_distance) VALUES (?,?,'user',0,0)",(a,"A"))
            c.execute("INSERT INTO users (user_id,user_name,role,is_couple_linked,long_distance) VALUES (?,?,'user',0,0)",(b,"B"))
            c.execute("INSERT INTO couples (couple_id,partner_a_id,partner_b_id,status) VALUES (?,?,?,'active')",(cou,a,b))
            c.execute("INSERT INTO decisions (case_id,created_by,couple_id,title,status,outcome_submitted) VALUES (?,?,?,?,?,0)",(cas,a,cou,"旧","created"))
            c.execute("INSERT INTO compromise_records (compromise_id,case_id) VALUES (?,?)",(uuid4().hex,cas))
            c.execute("INSERT INTO compromise_records (compromise_id,case_id) VALUES (?,?)",(uuid4().hex,cas))
            c.commit()
        p=self.run_cmd("-m","scripts.upgrade_step15")
        self.assertNotEqual(p.returncode,0)
        self.assertIn("重复",p.stderr)
        with closing(sqlite3.connect(self.db)) as c:
            self.assertEqual(c.execute("SELECT version_num FROM alembic_version").fetchone()[0],"0004_outcome_revisions")
            self.assertEqual(c.execute("SELECT count(*) FROM compromise_records").fetchone()[0],2)
        self.assertFalse((self.db.parent/"backups").exists())


if __name__=="__main__": unittest.main()
