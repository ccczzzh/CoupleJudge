"""Step 8: couple invitations, identity rules and access-critical invariants."""
from datetime import datetime, timedelta
import unittest
from uuid import UUID, uuid4

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, configure_mappers

from app.models import Base, User, Couple, CoupleInvite, Decision
from app.services.couple_linking import (
    create_couple_invite, accept_couple_invite, revoke_couple_invite,
)
from app.services.decision_proposals import submit_partner_proposal

T = datetime(2026, 10, 14, 12, 0, 0)


class TestCoupleLinking(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite+pysqlite:///:memory:")
        @event.listens_for(self.engine, "connect")
        def enable_fk(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")
        configure_mappers()
        Base.metadata.create_all(self.engine)

    def tearDown(self):
        self.engine.dispose()

    def users(self, session, sex_a=None, sex_b=None):
        a = User(user_name="邀请方", sex=sex_a)
        b = User(user_name="接受方", sex=sex_b)
        session.add_all((a, b))
        session.flush()
        return a, b

    def test_success_one_time_linking_and_hash_only(self):
        with Session(self.engine) as s:
            a, b = self.users(s)
            code = create_couple_invite(s, inviter_user_id=a.user_id, now=T)
            self.assertEqual(len(code), 12)
            invitation = s.scalar(select(CoupleInvite))
            self.assertNotEqual(invitation.code_hash, code)
            self.assertEqual(len(invitation.code_hash), 64)
            s.commit()
            couple = accept_couple_invite(s, code=code, acceptor_user_id=b.user_id, now=T + timedelta(minutes=1))
            self.assertIsInstance(couple.couple_id, UUID)
            self.assertEqual((couple.partner_a_id, couple.partner_b_id), (a.user_id, b.user_id))
            s.commit()
            self.assertEqual(s.scalar(select(CoupleInvite)).status, "accepted")
            self.assertTrue(s.get(User, a.user_id).is_couple_linked)
            self.assertTrue(s.get(User, b.user_id).is_couple_linked)
            with self.assertRaises(ValueError):
                accept_couple_invite(s, code=code, acceptor_user_id=uuid4(), now=T + timedelta(minutes=2))
            self.assertEqual(len(s.scalars(select(Couple)).all()), 1)

    def test_expired_code_cannot_link(self):
        with Session(self.engine) as s:
            a, b = self.users(s)
            code = create_couple_invite(s, inviter_user_id=a.user_id, ttl_minutes=5, now=T)
            s.commit()
            with self.assertRaises(ValueError):
                accept_couple_invite(s, code=code, acceptor_user_id=b.user_id, now=T + timedelta(minutes=5))
            self.assertFalse(s.get(User, a.user_id).is_couple_linked)
            self.assertEqual(s.query(Couple).count(), 0)

    def test_self_and_random_code_blocked(self):
        with Session(self.engine) as s:
            a, _ = self.users(s)
            code = create_couple_invite(s, inviter_user_id=a.user_id, now=T)
            s.commit()
            with self.assertRaisesRegex(ValueError, "自己"):
                accept_couple_invite(s, code=code, acceptor_user_id=a.user_id, now=T)
            with self.assertRaises(ValueError):
                accept_couple_invite(s, code="AAAAAAAAAAAA", acceptor_user_id=a.user_id, now=T)
            self.assertEqual(s.scalar(select(CoupleInvite)).status, "pending")

    def test_rotating_code_revokes_old_one(self):
        with Session(self.engine) as s:
            a, b = self.users(s)
            first = create_couple_invite(s, inviter_user_id=a.user_id, now=T)
            second = create_couple_invite(s, inviter_user_id=a.user_id, now=T+timedelta(minutes=1))
            self.assertNotEqual(first, second)
            s.commit()
            with self.assertRaises(ValueError):
                accept_couple_invite(s, code=first, acceptor_user_id=b.user_id, now=T+timedelta(minutes=2))
            couple = accept_couple_invite(s, code=second, acceptor_user_id=b.user_id, now=T+timedelta(minutes=2))
            self.assertIsNotNone(couple)
            self.assertEqual(s.query(Couple).count(), 1)

    def test_wrong_user_cannot_revoke_and_revoke_blocks(self):
        with Session(self.engine) as s:
            a, b = self.users(s)
            code = create_couple_invite(s, inviter_user_id=a.user_id, now=T)
            s.commit()
            with self.assertRaises(PermissionError):
                revoke_couple_invite(s, code=code, actor_user_id=b.user_id)
            revoke_couple_invite(s, code=code, actor_user_id=a.user_id)
            s.commit()
            with self.assertRaises(ValueError):
                accept_couple_invite(s, code=code, acceptor_user_id=b.user_id, now=T)

    def test_refuse_already_linked_inviter_or_invitee(self):
        with Session(self.engine) as s:
            a, b = self.users(s)
            c = User(user_name="第三人")
            s.add(c); s.flush()
            code1 = create_couple_invite(s, inviter_user_id=a.user_id, now=T)
            code2 = create_couple_invite(s, inviter_user_id=c.user_id, now=T)
            accept_couple_invite(s, code=code1, acceptor_user_id=b.user_id, now=T)
            s.commit()
            with self.assertRaises(ValueError):
                create_couple_invite(s, inviter_user_id=a.user_id, now=T)
            with self.assertRaises(ValueError):
                accept_couple_invite(s, code=code2, acceptor_user_id=b.user_id, now=T)
            self.assertEqual(s.query(Couple).count(), 1)
            self.assertEqual(s.scalar(select(CoupleInvite).where(CoupleInvite.inviter_user_id == c.user_id)).status, "pending")

    def test_gender_rule_male_partner_a_even_when_invited(self):
        with Session(self.engine) as s:
            female, male = self.users(s, "女", "男")
            code = create_couple_invite(s, inviter_user_id=female.user_id, now=T)
            couple = accept_couple_invite(s, code=code, acceptor_user_id=male.user_id, now=T)
            self.assertEqual((couple.partner_a_id, couple.partner_b_id), (male.user_id, female.user_id))
            case = Decision(created_by=female.user_id, couple_id=couple.couple_id, title="去哪吃")
            s.add(case); s.flush()
            self.assertEqual(submit_partner_proposal(s, case_id=case.case_id,
                actor_user_id=male.user_id, expected_edit_revision=1, option="火锅"), "A")
            self.assertEqual(submit_partner_proposal(s, case_id=case.case_id,
                actor_user_id=female.user_id, expected_edit_revision=2, option="烧烤"), "B")
            self.assertEqual((case.option_a, case.option_b), ("火锅", "烧烤"))

    def test_same_sex_or_unknown_inviter_is_partner_a(self):
        for gender1, gender2 in [("男", "男"), ("女", "女"), (None, "女")]:
            with self.subTest(gender1=gender1, gender2=gender2):
                with Session(self.engine) as s:
                    a, b = self.users(s, gender1, gender2)
                    code = create_couple_invite(s, inviter_user_id=a.user_id, now=T)
                    couple = accept_couple_invite(s, code=code, acceptor_user_id=b.user_id, now=T)
                    self.assertEqual(couple.partner_a_id, a.user_id)
                    self.assertEqual(couple.partner_b_id, b.user_id)
                    s.rollback()

    def test_old_active_couple_blocks_even_if_user_flag_is_false(self):
        with Session(self.engine) as s:
            a, b = self.users(s)
            s.add(Couple(partner_a_id=a.user_id, partner_b_id=b.user_id, status="active"))
            s.commit()
            with self.assertRaises(ValueError):
                create_couple_invite(s, inviter_user_id=a.user_id, now=T)

    def test_bad_ttl_and_unknown_user(self):
        with Session(self.engine) as s:
            a, _ = self.users(s)
            for ttl in (0, 1441, True, 1.5):
                with self.assertRaises(ValueError):
                    create_couple_invite(s, inviter_user_id=a.user_id, ttl_minutes=ttl)
            with self.assertRaises(ValueError):
                create_couple_invite(s, inviter_user_id=uuid4(), now=T)


if __name__ == "__main__":
    unittest.main()
