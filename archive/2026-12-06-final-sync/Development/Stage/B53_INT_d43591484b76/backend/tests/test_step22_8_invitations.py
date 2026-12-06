"""Step 22.8: invitations gated by verified partner role; no fake acceptance."""
from contextlib import closing
from pathlib import Path
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.dependencies import get_current_user_id
from app.main import app
from app.models import Base, Couple, Decision, User
from app.services.keyword_weighted_random import RULE_VERSION as KEYWORD_RULE_VERSION

BACKEND = Path(__file__).resolve().parents[1]

class InvitationAPITest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite+pysqlite://",poolclass=StaticPool,
                                    connect_args={"check_same_thread": False})
        @event.listens_for(self.engine,"connect")
        def foreign_keys(dbapi, _):
            dbapi.execute("PRAGMA foreign_keys=ON")
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as db:
            a,b,x=[User(user_name=n) for n in ('A','B','outsider')]
            db.add_all((a,b,x)); db.flush()
            c=Couple(partner_a_id=a.user_id,partner_b_id=b.user_id,status='active')
            db.add(c); db.commit()
            self.a,self.b,self.x,self.c=a.user_id,b.user_id,x.user_id,c.couple_id
        self.actor=self.a
        def override_db():
            with Session(self.engine) as db:yield db
        app.dependency_overrides[get_db]=override_db
        app.dependency_overrides[get_current_user_id]=lambda: self.actor
        self.client=TestClient(app)

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        self.engine.dispose()

    def create(self, actor=None):
        self.actor = actor or self.a
        r=self.client.post('/api/v1/decisions',headers={'Idempotency-Key': uuid4().hex}, json={'couple_id':str(self.c),'title':'一起看电影'})
        self.assertEqual(r.status_code,201,r.text)
        return r.json()['case_id']

    def respond(self,case,act,actor=None):
        if actor is not None:self.actor=actor
        return self.client.post(f'/api/v1/decisions/{case}/invitation/respond',json={'action':act})

    def test_new_invitation_waits_and_disables_all_new_writes(self):
        case=self.create()
        self.assertEqual(self.client.get(f'/api/v1/decisions/{case}').json()['invitation_status'],'pending')
        self.assertEqual(self.client.patch(f'/api/v1/decisions/{case}/proposal',json={'expected_edit_revision': 1, 'option':'去海边','reason':'散步'}).status_code,409)
        self.assertEqual(self.client.get(f'/api/v1/decisions/{case}/constraints').json()['editable'],False)
        self.assertEqual(self.client.post(f'/api/v1/decisions/{case}/recommendation').status_code,409)
        self.assertEqual(self.client.post(f'/api/v1/decisions/{case}/outcome',json={'final_choice':'undecided'}).status_code,409)

    def test_only_invited_partner_can_accept(self):
        case=self.create()
        self.assertEqual(self.respond(case,'accept').status_code,403)
        self.assertEqual(self.respond(case,'accept',self.x).status_code,404)
        res=self.respond(case,'accept',self.b)
        self.assertEqual(res.status_code,200,res.text)
        self.assertEqual(res.json()['invitation_status'],'accepted')
        self.assertEqual(self.respond(case,'accept').status_code,409)
        self.assertEqual(self.respond(case,'decline').status_code,409)

    def test_inviter_may_be_partner_b_and_partner_a_accepts(self):
        case=self.create(self.b)
        self.assertEqual(self.respond(case,'accept',self.a).status_code,200)
        self.assertEqual(self.client.patch(f'/api/v1/decisions/{case}/proposal',json={'expected_edit_revision': 1, 'option':'A方案','reason':'A理由'}).json()['side'],'A')
        self.actor=self.b
        self.assertEqual(self.client.patch(f'/api/v1/decisions/{case}/proposal',json={'expected_edit_revision': 2, 'option':'B方案','reason':'B理由'}).json()['side'],'B')
        with Session(self.engine) as db:
            d=db.get(Decision,UUID(case))
            self.assertEqual((d.option_a,d.reason_a,d.option_b,d.reason_b),('A方案','A理由','B方案','B理由'))
            self.assertEqual(d.created_by,self.b)

    def test_decline_cannot_submit_proposals_or_generate(self):
        case=self.create()
        self.assertEqual(self.respond(case,'decline',self.b).json()['invitation_status'],'declined')
        self.actor=self.a
        self.assertEqual(self.client.patch(f'/api/v1/decisions/{case}/proposal',json={'expected_edit_revision': 1, 'option':'A','reason':'Why'}).status_code,409)
        self.assertEqual(self.client.post(f'/api/v1/decisions/{case}/recommendation').status_code,409)
        self.assertEqual(self.respond(case,'accept',self.b).status_code,409)

    def test_pending_list_is_couple_and_recipient_only(self):
        case=self.create()
        self.assertEqual(self.client.get('/api/v1/decisions/invitations/pending').json()['invitations'],[])
        self.actor=self.x
        self.assertEqual(self.client.get('/api/v1/decisions/invitations/pending').json()['invitations'],[])
        self.actor=self.b
        result=self.client.get('/api/v1/decisions/invitations/pending')
        self.assertEqual(result.status_code,200,result.text)
        self.assertEqual([x['case_id'] for x in result.json()['invitations']],[case])
        self.assertEqual(self.respond(case,'accept').status_code,200)
        self.assertEqual(self.client.get('/api/v1/decisions/invitations/pending').json()['invitations'],[])

    def test_incomplete_accepted_proposal_is_rejected(self):
        case=self.create()
        self.respond(case,'accept',self.b)
        res=self.client.patch(f'/api/v1/decisions/{case}/proposal',json={'expected_edit_revision': 1, 'option':'电影院'})
        self.assertEqual(res.status_code,409,res.text)
        self.assertEqual(self.client.patch(f'/api/v1/decisions/{case}/proposal',json={'expected_edit_revision': 1, 'option':'电影院','reason':'  '}).status_code,409)
        self.assertEqual(self.client.patch(f'/api/v1/decisions/{case}/proposal',json={'expected_edit_revision': 1, 'option':'电影院','reason':'想看电影'}).status_code,200)
        self.assertEqual(self.client.post(f'/api/v1/decisions/{case}/recommendation').status_code,409)

    def test_accepted_two_complete_proposals_enable_v1(self):
        case=self.create()
        self.assertEqual(self.respond(case,'accept',self.b).status_code,200)
        self.actor=self.a
        a=self.client.patch(f'/api/v1/decisions/{case}/proposal',json={'expected_edit_revision': 1, 'option':'电影院','reason':'想看新片'})
        self.assertEqual(a.status_code,200,a.text)
        self.actor=self.b
        b=self.client.patch(f'/api/v1/decisions/{case}/proposal',json={'expected_edit_revision': 2, 'option':'公园','reason':'想晒太阳'})
        self.assertEqual(b.status_code,200,b.text)
        rec=self.client.post(f'/api/v1/decisions/{case}/recommendation')
        self.assertEqual(rec.status_code,201,rec.text)
        self.assertEqual(rec.json()['strategy'],'keyword_weighted_random')
        self.assertEqual(rec.json()['rule_version'],KEYWORD_RULE_VERSION)

    def test_v2_cannot_omit_one_partners_reason(self):
        case=self.create()
        self.respond(case,'accept',self.b)
        with Session(self.engine) as db:
            d=db.get(Decision,UUID(case))
            d.option_a='A';d.reason_a='完整理由';d.option_b='B';d.reason_b=None
            from app.models import DecisionConstraint
            db.add_all([
                DecisionConstraint(case_id=d.case_id,side='A',submitted_by=self.a,required_features=[],offered_features=[]),
                DecisionConstraint(case_id=d.case_id,side='B',submitted_by=self.b,required_features=[],offered_features=[])
            ])
            db.commit()
        r=self.client.post(f'/api/v1/decisions/{case}/recommendation')
        self.assertEqual(r.status_code,409,r.text)
        self.assertIn('理由',r.text)

    def test_old_null_invitation_does_not_masquerade_as_accepted(self):
        with Session(self.engine) as db:
            d=Decision(created_by=self.a,couple_id=self.c,title='旧决策',status='created')
            db.add(d);db.commit();case=d.case_id
        r=self.client.get(f'/api/v1/decisions/{case}')
        self.assertIsNone(r.json()['invitation_status'])
        self.assertEqual(self.respond(case,'accept',self.b).status_code,409)

    def test_invalid_response_and_noauth(self):
        case=self.create()
        self.assertEqual(self.respond(case,'bad',self.b).status_code,422)
        del app.dependency_overrides[get_current_user_id]
        self.assertEqual(self.client.get('/api/v1/decisions/invitations/pending').status_code,401)
        self.assertEqual(self.client.post(f'/api/v1/decisions/{case}/invitation/respond',json={'action':'accept'}).status_code,401)

    def test_inactive_couple_cannot_accept(self):
        case=self.create()
        with Session(self.engine) as db:
            c=db.get(Couple,self.c);c.status='unlinked';db.commit()
        self.assertEqual(self.respond(case,'accept',self.b).status_code,409)
        self.assertEqual(self.client.get('/api/v1/decisions/invitations/pending').json()['invitations'],[])

class InvitationMigrationTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='cj_invitation_')
        self.path=Path(self.tmp.name)/'case.sqlite3'
    def tearDown(self):self.tmp.cleanup()
    def cmd(self,*args):
        env=os.environ.copy()
        env['COUPLEJUDGE_MIGRATION_SQLITE_PATH']=str(self.path)
        env['PYTHONUTF8']='1';env['PYTHONIOENCODING']='utf-8'
        return subprocess.run([sys.executable,*args],cwd=BACKEND,env=env,
                              text=True,capture_output=True,encoding='utf-8',errors='replace',timeout=75)

    def test_migration_preserves_legacy_rows_and_backup(self):
        self.assertEqual(self.cmd('-m','alembic','-c','alembic.ini','upgrade','0006_decision_constraints').returncode,0)
        with closing(sqlite3.connect(self.path)) as db:
            uid_a,uid_b,cid,did= [uuid4().hex for _ in range(4)]
            db.execute("INSERT INTO users(user_id,user_name,role,is_couple_linked,long_distance) VALUES (?,?,'user',0,0)",(uid_a,'Old A'))
            db.execute("INSERT INTO users(user_id,user_name,role,is_couple_linked,long_distance) VALUES (?,?,'user',0,0)",(uid_b,'Old B'))
            db.execute("INSERT INTO couples(couple_id,partner_a_id,partner_b_id,status) VALUES (?,?,?,'active')",(cid,uid_a,uid_b))
            db.execute("INSERT INTO decisions(case_id,created_by,couple_id,title,status,outcome_submitted) VALUES (?,?,?,?,'created',0)",(did,uid_a,cid,'历史主题'))
            db.commit()
        result=self.cmd('-m','scripts.upgrade_step22_8')
        self.assertEqual(result.returncode,0,result.stderr)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute('SELECT version_num FROM alembic_version').fetchone()[0],'0007_decision_invitations')
            self.assertEqual(db.execute('SELECT invitation_status FROM decisions').fetchone()[0],None)
            self.assertEqual(db.execute('SELECT title FROM decisions').fetchone()[0],'历史主题')
        self.assertTrue(list((self.path.parent/'backups').glob('*_before_step22_8_*.sqlite3')))
        self.assertEqual(self.cmd('-m','alembic','-c','alembic.ini','upgrade','head').returncode,0)
        self.assertEqual(self.cmd('-m','alembic','-c','alembic.ini','check').returncode,0)

    def test_wrong_version_rejected_without_backup(self):
        self.assertEqual(self.cmd('-m','alembic','-c','alembic.ini','upgrade','0005_love_bank').returncode,0)
        self.assertNotEqual(self.cmd('-m','scripts.upgrade_step22_8').returncode,0)
        self.assertFalse((self.path.parent/'backups').exists())

if __name__=='__main__':unittest.main()
