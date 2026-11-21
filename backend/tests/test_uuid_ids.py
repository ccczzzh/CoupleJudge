r"""Step 6: SQLite memory test for UUID PK/FK consistency and insert/read.

Run from backend: ..\.venv\Scripts\python.exe -m unittest discover -s tests -v
This test does not connect to Supabase or PostgreSQL.
"""

import unittest
from uuid import UUID

from sqlalchemy import create_engine, event, inspect, select
from sqlalchemy.orm import Session, configure_mappers
from sqlalchemy.dialects.postgresql import dialect as pg_dialect
from sqlalchemy.types import Uuid

from app.models.base import Base
from app.models.user import User
from app.models.couple import Couple
from app.models.decision import Decision
from app.models.compromise_record import CompromiseRecord
from app.models.notification import Notification
from app.models.couple_invite import CoupleInvite


class TestUUIDModels(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite+pysqlite:///:memory:')
        @event.listens_for(self.engine, 'connect')
        def enable_sqlite_foreign_keys(conn, record):
            conn.execute('PRAGMA foreign_keys=ON')
        configure_mappers()
        Base.metadata.create_all(self.engine)

    def tearDown(self):
        self.engine.dispose()

    def test_all_uuid_identifiers_and_links(self):
        refs = {
            'users': ['user_id'],
            'couples': ['couple_id', 'partner_a_id', 'partner_b_id'],
            'decisions': ['case_id', 'created_by', 'couple_id'],
            'compromise_records': ['compromise_id', 'case_id', 'compromising_user_id', 'supported_user_id'],
            'notifications': ['notification_id', 'user_id'],
            'couple_invites': ['invite_id', 'inviter_user_id', 'accepted_by_user_id'],
            'outcome_reviews': ['case_id', 'user_id'],
            'outcome_revisions': ['case_id', 'revised_by', 'old_reported_by'],
            'outcome_review_archives': ['case_id', 'user_id'],
            'decision_constraints': ['constraint_id', 'case_id', 'submitted_by'],
            'auth_sessions': ['session_id', 'user_id'],
        }
        # G01 adds four authoritative lifecycle tables. Preserve the legacy
        # schema checks rather than silently dropping the old 11 tables.
        g01_refs = {
            'current_couple_memberships': ['user_id', 'couple_id'],
            'couple_unlink_requests': [
                'request_id', 'couple_id', 'requester_user_id', 'responder_user_id',
            ],
            'couple_lifecycle_events': [
                'event_id', 'couple_id', 'actor_user_id', 'request_id',
            ],
            'couple_operation_idempotency': [
                'record_id', 'couple_id', 'actor_user_id', 'result_request_id',
            ],
        }
        self.assertEqual(len(refs), 11)
        self.assertEqual(len(g01_refs), 4)
        all_refs = {**refs, **g01_refs}
        for table, cols in all_refs.items():
            for col in cols:
                typ = Base.metadata.tables[table].c[col].type
                self.assertIsInstance(typ, Uuid, f'{table}.{col} not UUID')
                self.assertEqual(typ.compile(dialect=pg_dialect()), 'UUID')
        self.assertEqual(set(inspect(self.engine).get_table_names()), set(all_refs))

    def test_ids_generated_and_relationship_data_saved(self):
        with Session(self.engine) as session:
            a = User(user_name='Alice')
            b = User(user_name='Bob')
            session.add_all([a, b]); session.flush()
            self.assertIsInstance(a.user_id, UUID)
            self.assertIsInstance(b.user_id, UUID)
            couple = Couple(partner_a_id=a.user_id, partner_b_id=b.user_id)
            session.add(couple); session.flush()
            case = Decision(created_by=a.user_id, couple_id=couple.couple_id, title='今晚吃什么')
            session.add(case); session.flush()
            comp = CompromiseRecord(case_id=case.case_id, compromising_user_id=b.user_id, supported_user_id=a.user_id)
            notif = Notification(user_id=b.user_id)
            session.add_all([comp, notif]); session.commit()
            self.assertTrue(all(isinstance(v, UUID) for v in (couple.couple_id, case.case_id, comp.compromise_id, notif.notification_id)))
            self.assertEqual(session.scalar(select(Decision).where(Decision.case_id == case.case_id)).title, '今晚吃什么')


if __name__ == '__main__':
    unittest.main()
