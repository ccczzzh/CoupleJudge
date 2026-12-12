"""G02 disposable SQLite business tests; mock only the WeChat provider."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session

from app.api.auth import wechat_login
from app.models import (AuthSession, Base, Couple, CoupleInvite, CurrentCoupleMembership,
                        Decision, User)
from app.schemas.auth import AccountCloseInput, AccountIdentityInput, WechatLoginInput
from app.services.g02_account_closure_candidate import closure_target, close_account


class AccountClosure(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite+pysqlite:///:memory:")
        @event.listens_for(self.engine, "connect")
        def enable_fk(connection, _record):
            connection.execute("PRAGMA foreign_keys=ON")
        Base.metadata.create_all(self.engine)
        self.now = datetime.now(timezone.utc).replace(tzinfo=None)
        self.a, self.b, self.cid = uuid4(), uuid4(), uuid4()
        with Session(self.engine) as db, db.begin():
            db.add_all([User(user_id=self.a, user_name="A", wechat_openid="fixture-A"),
                        User(user_id=self.b, user_name="B", wechat_openid="fixture-B")])
            db.flush()
            for actor, suffix in ((self.a, "a1"), (self.a, "a2"), (self.b, "b1")):
                db.add(AuthSession(user_id=actor, token_hash=sha256(suffix.encode()).hexdigest(),
                    created_at=self.now, expires_at=self.now + timedelta(days=1)))
        self.addCleanup(self.engine.dispose)

    def linked(self):
        with Session(self.engine) as db, db.begin():
            db.get(User, self.a).is_couple_linked = True
            db.get(User, self.b).is_couple_linked = True
            db.add(Couple(couple_id=self.cid, partner_a_id=self.a, partner_b_id=self.b))
            db.flush()
            db.add_all([CurrentCoupleMembership(user_id=self.a, couple_id=self.cid, side="A", created_at=self.now),
                        CurrentCoupleMembership(user_id=self.b, couple_id=self.cid, side="B", created_at=self.now),
                        Decision(couple_id=self.cid, created_by=self.b, title="fixture",
                                 option_b="partner-only fixture", reason_b="fixture reason")])

    def close(self, target=None, identity="fixture-A"):
        with Session(self.engine) as db, patch(
            "app.services.g01_recent_auth.exchange_wechat_code", return_value=identity):
            return close_account(AccountCloseInput(code="fixture", target_user_id=target or self.a,
                                                    confirm=True), db)

    def login(self, register_new=False):
        with Session(self.engine) as db, patch("app.api.auth.exchange_wechat_code", return_value="fixture-A"):
            return wechat_login(WechatLoginInput(code="fixture", adult_confirmed=True,
                                                  register_new=register_new), db)

    def test_identity_target_without_age_or_session(self):
        with Session(self.engine) as db, patch(
            "app.services.g01_recent_auth.exchange_wechat_code", return_value="fixture-A"):
            target = closure_target(AccountIdentityInput(code="fixture"), db)
        self.assertEqual(target.user_id, self.a)
        self.assertEqual(target.status, "active")
        self.assertNotIn("access_token", target.model_dump())
        with self.assertRaises(ValidationError):
            AccountCloseInput(code="fixture", target_user_id=self.a, confirm=1)
        with self.assertRaises(ValidationError):
            AccountCloseInput(code="fixture", target_user_id=self.a, confirm=False)

    def test_pending_invite_revoked_for_unbound_account(self):
        with Session(self.engine) as db, db.begin():
            db.add(CoupleInvite(inviter_user_id=self.a, code_hash=sha256(b"fixture-invite").hexdigest(),
                                status="pending", created_at=self.now,
                                expires_at=self.now + timedelta(days=1)))
        self.close()
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(CoupleInvite)).status, "revoked")

    def test_wrong_identity_does_not_mutate(self):
        with self.assertRaises(HTTPException) as denied:
            self.close(target=self.b)
        self.assertEqual(denied.exception.status_code, 404)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(User, self.b).closed_at)
            self.assertTrue(all(s.revoked_at is None for s in db.scalars(select(AuthSession))))

    def test_linked_close_revokes_only_own_sessions_preserves_records(self):
        self.linked()
        self.assertEqual(self.close().user_id, self.a)
        with Session(self.engine) as db:
            self.assertIsNotNone(db.get(User, self.a).closed_at)
            self.assertIsNone(db.get(User, self.b).closed_at)
            self.assertEqual(db.get(Couple, self.cid).status, "unlinked")
            self.assertEqual(db.scalars(select(CurrentCoupleMembership)).all(), [])
            self.assertTrue(all(s.revoked_at is not None for s in db.scalars(
                select(AuthSession).where(AuthSession.user_id == self.a))))
            self.assertTrue(all(s.revoked_at is None for s in db.scalars(
                select(AuthSession).where(AuthSession.user_id == self.b))))
            self.assertEqual(db.scalar(select(Decision)).option_b, "partner-only fixture")

    def test_replay_and_new_registration_are_separate(self):
        first = self.close()
        with Session(self.engine) as db:
            at = db.get(User, self.a).closed_at
        self.assertEqual(self.close(), first)
        with self.assertRaises(HTTPException) as denied:
            self.login()
        self.assertEqual(denied.exception.status_code, 409)
        new = self.login(register_new=True)
        self.assertNotEqual(new.user_id, self.a)
        self.assertEqual(self.login().user_id, new.user_id)
        self.assertEqual(self.close(), first)
        with Session(self.engine) as db:
            old = db.get(User, self.a)
            self.assertEqual(old.closed_at, at)
            self.assertIsNone(old.wechat_openid)
            self.assertEqual(old.closed_wechat_openid, "fixture-A")
            self.assertIsNone(db.get(User, new.user_id).closed_at)
            self.assertIsNone(db.get(CurrentCoupleMembership, new.user_id))
            self.assertTrue(all(s.revoked_at is not None for s in db.scalars(
                select(AuthSession).where(AuthSession.user_id == self.a))))

    def test_unlink_failure_rolls_back_account_and_sessions(self):
        self.linked()
        from app.services import g02_account_closure_candidate as service
        original = service.safety_exit
        def fail_after_unlink(*args, **kwargs):
            original(*args, **kwargs)
            raise RuntimeError("fixture rollback")
        with patch.object(service, "safety_exit", side_effect=fail_after_unlink):
            with self.assertRaises(RuntimeError):
                self.close()
        with Session(self.engine) as db:
            self.assertIsNone(db.get(User, self.a).closed_at)
            self.assertEqual(db.get(Couple, self.cid).status, "active")
            self.assertEqual(len(db.scalars(select(CurrentCoupleMembership)).all()), 2)
            self.assertTrue(all(s.revoked_at is None for s in db.scalars(select(AuthSession))))
