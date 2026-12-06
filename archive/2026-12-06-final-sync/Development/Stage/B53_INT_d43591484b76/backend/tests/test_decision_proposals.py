r"""Step 7 corrected: Partner A authors Option A, Partner B authors Option B."""
import unittest
from uuid import uuid4

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, configure_mappers

from app.models.base import Base
from app.models.user import User
from app.models.couple import Couple
from app.models.decision import Decision
from app.models.compromise_record import CompromiseRecord  # noqa: F401
from app.models.notification import Notification  # noqa: F401
from app.services.decision_proposals import submit_partner_proposal


class TestPartnerProposals(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite+pysqlite:///:memory:')
        @event.listens_for(self.engine, 'connect')
        def fk_on(connection, _record):
            connection.execute('PRAGMA foreign_keys=ON')
        configure_mappers()
        Base.metadata.create_all(self.engine)

    def tearDown(self):
        self.engine.dispose()

    def new_case(self, s):
        a, b, stranger = User(user_name='甲'), User(user_name='乙'), User(user_name='其他人')
        s.add_all([a, b, stranger]); s.flush()
        couple = Couple(partner_a_id=a.user_id, partner_b_id=b.user_id, status='active')
        s.add(couple); s.flush()
        decision = Decision(created_by=a.user_id, couple_id=couple.couple_id, title='晚餐')
        s.add(decision); s.flush()
        return a, b, stranger, couple, decision

    def test_partner_b_proposes_first_and_a_owns_only_a(self):
        with Session(self.engine) as s:
            a, b, _, _, d = self.new_case(s)
            self.assertEqual(submit_partner_proposal(s, case_id=d.case_id, actor_user_id=b.user_id,
                expected_edit_revision=1, option='烧烤', reason='想吃肉'), 'B')
            self.assertEqual(submit_partner_proposal(s, case_id=d.case_id, actor_user_id=a.user_id,
                expected_edit_revision=2, option='火锅', reason='想吃辣'), 'A')
            s.commit()
            stored=s.scalar(select(Decision).where(Decision.case_id==d.case_id))
            self.assertEqual((stored.option_a, stored.reason_a), ('火锅', '想吃辣'))
            self.assertEqual((stored.option_b, stored.reason_b), ('烧烤', '想吃肉'))
            self.assertEqual(len(stored.compromise_records), 0)

    def test_partner_a_updates_a_without_overwriting_b(self):
        with Session(self.engine) as s:
            a, b, _, _, d = self.new_case(s)
            submit_partner_proposal(s, case_id=d.case_id, actor_user_id=b.user_id, expected_edit_revision=1, option='烧烤')
            submit_partner_proposal(s, case_id=d.case_id, actor_user_id=a.user_id, expected_edit_revision=2, option='火锅')
            submit_partner_proposal(s, case_id=d.case_id, actor_user_id=a.user_id, expected_edit_revision=3, option='面条')
            self.assertEqual(d.option_a, '面条')
            self.assertEqual(d.option_b, '烧烤')

    def test_outsider_rejected(self):
        with Session(self.engine) as s:
            a, b, outsider, _, d = self.new_case(s)
            with self.assertRaises(PermissionError):
                submit_partner_proposal(s, case_id=d.case_id, actor_user_id=outsider.user_id, expected_edit_revision=1, option='其他')
            self.assertIsNone(d.option_a)
            self.assertIsNone(d.option_b)

    def test_empty_proposal_and_non_existing_case_rejected(self):
        with Session(self.engine) as s:
            a, _, _, _, d = self.new_case(s)
            with self.assertRaises(ValueError):
                submit_partner_proposal(s, case_id=d.case_id, actor_user_id=a.user_id, expected_edit_revision=1, option='  ')
            with self.assertRaises(ValueError):
                submit_partner_proposal(s, case_id=uuid4(), actor_user_id=a.user_id, expected_edit_revision=1, option='火锅')

    def test_no_proposal_changes_after_recommendation_or_unlinked(self):
        with Session(self.engine) as s:
            a, _, _, couple, d = self.new_case(s)
            d.status='recommended';s.flush()
            with self.assertRaises(ValueError):
                submit_partner_proposal(s, case_id=d.case_id, actor_user_id=a.user_id, expected_edit_revision=1, option='火锅')
            d.status='created'; couple.status='unlinked';s.flush()
            with self.assertRaises(ValueError):
                submit_partner_proposal(s, case_id=d.case_id, actor_user_id=a.user_id, expected_edit_revision=1, option='火锅')


if __name__ == '__main__':
    unittest.main()
