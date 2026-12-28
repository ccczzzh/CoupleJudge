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


class MySQLClosureReceipt(unittest.TestCase):
    """Simulate scope-entry race only; no MySQL server or row-lock claim."""

    def _fixture(self, *, phase="entry", error=None, **state):
        from contextlib import contextmanager
        from types import SimpleNamespace
        from unittest.mock import MagicMock
        from app.services import g02_account_closure_candidate as service
        from app.services.couple_access import G01RelationshipUnavailable

        target = uuid4()
        old = SimpleNamespace(wechat_openid="fixture-A", closed_wechat_openid=None,
                              closed_at=None, is_couple_linked=True)
        fields = dict(wechat_openid="fixture-A", closed_wechat_openid=None,
                      closed_at=datetime.now(timezone.utc), is_couple_linked=False)
        fields.update(state.pop("user", {}))
        locked = None if state.pop("missing", False) else SimpleNamespace(**fields)
        error = error or G01RelationshipUnavailable("fixture relation disappeared")
        db = MagicMock()
        db.get_bind.return_value.dialect.name = "mysql"
        db.connection.return_value.get_isolation_level.return_value = state.pop("isolation", "READ COMMITTED")
        membership = state.pop("membership", None)
        paired = state.pop("paired", True)
        values = iter([target if paired else None, locked, state.pop("conflicting", None),
                       state.pop("live_session", None)])
        self.assertFalse(state)
        events = []
        active = False

        @contextmanager
        def begin():
            nonlocal active
            self.assertFalse(active, "fallback must not reuse failed transaction")
            active = True
            events.append("begin")
            try:
                yield
            except BaseException:
                events.append("rollback")
                raise
            else:
                events.append("commit")
            finally:
                active = False

        def get(model, key):
            self.assertTrue(active)
            self.assertEqual(key, target)
            return old if model is User else membership

        def scalar(statement):
            self.assertTrue(active)
            self.assertIn(target, statement.compile().params.values())
            value = next(values)
            if value is locked:
                self.assertIsNotNone(statement._for_update_arg)
                self.assertTrue(statement.get_execution_options().get("populate_existing"))
            return value

        @contextmanager
        def scope(session, actor):
            self.assertIs(session, db)
            self.assertEqual(actor, target)
            with db.begin():
                if phase == "entry":
                    raise error
                yield
                if phase == "commit":
                    raise error

        db.begin.side_effect = begin
        db.get.side_effect = get
        db.scalar.side_effect = scalar
        proof = service.recent.G01WechatProof(operation="account_close", openid="fixture-A")
        payload = AccountCloseInput(code="fixture", target_user_id=target, confirm=True)
        for patcher in (patch.object(service.recent, "exchange_g01_wechat_proof", return_value=proof),
                        patch.object(service, "mysql_unlink_write_scope", side_effect=scope),
                        patch.object(service, "safety_exit")):
            patcher.start()
            self.addCleanup(patcher.stop)
        return service, db, payload, locked, events

    def _no_writes(self, service, db):
        db.execute.assert_not_called()
        db.flush.assert_not_called()
        service.safety_exit.assert_not_called()

    def test_scope_entry_race_returns_original_receipt(self):
        service, db, payload, locked, events = self._fixture()
        at = locked.closed_at
        receipt = service.close_account(payload, db)
        self.assertEqual(receipt.user_id, payload.target_user_id)
        self.assertEqual(locked.closed_at, at)
        self.assertEqual(events, ["begin", "commit", "begin", "rollback", "begin", "commit"])
        self._no_writes(service, db)

    def test_archived_identity_returns_old_receipt(self):
        service, db, payload, _, _ = self._fixture(user={"wechat_openid": None,
                                                         "closed_wechat_openid": "fixture-A"})
        self.assertEqual(service.close_account(payload, db).user_id, payload.target_user_id)
        self._no_writes(service, db)

    def test_scope_entry_open_account_rejects_without_writes(self):
        service, db, payload, locked, _ = self._fixture(user={"closed_at": None})
        with self.assertRaises(HTTPException) as denied:
            service.close_account(payload, db)
        self.assertEqual(denied.exception.status_code, 409)
        self.assertIsNone(locked.closed_at)
        self._no_writes(service, db)

    def test_inconsistent_or_wrong_owner_rejected(self):
        for state, status in (({"user": {"wechat_openid": "fixture-B"}}, 404),
                              ({"missing": True}, 404),
                              ({"membership": object()}, 409),
                              ({"conflicting": uuid4()}, 409),
                              ({"user": {"is_couple_linked": True}}, 409),
                              ({"live_session": uuid4()}, 409),
                              ({"user": {"closed_wechat_openid": "fixture-A"}}, 409),
                              ({"isolation": "REPEATABLE READ"}, 503)):
            with self.subTest(state=state):
                service, db, payload, _, _ = self._fixture(**state)
                with self.assertRaises(HTTPException) as denied:
                    service.close_account(payload, db)
                self.assertEqual(denied.exception.status_code, status)
                self._no_writes(service, db)

    def test_proof_expires_before_receipt(self):
        service, db, payload, _, _ = self._fixture()
        proof = service.recent.exchange_g01_wechat_proof.return_value
        with patch.object(service.recent, "_proof_monotonic_now",
                          side_effect=[proof.issued_monotonic, proof.issued_monotonic + 121]):
            with self.assertRaises(HTTPException) as denied:
                service.close_account(payload, db)
        self.assertEqual(denied.exception.status_code, 401)
        self._no_writes(service, db)

    def test_body_and_commit_relationship_errors_propagate(self):
        from app.services.couple_access import G01RelationshipUnavailable
        for phase in ("body", "commit"):
            with self.subTest(phase=phase):
                error = G01RelationshipUnavailable("fixture post-entry failure")
                service, db, payload, _, events = self._fixture(phase=phase, error=error)
                with patch.object(service, "_close_locked", **(
                    {"side_effect": error} if phase == "body" else {"return_value": object()})) as locked:
                    with self.assertRaises(G01RelationshipUnavailable) as denied:
                        service.close_account(payload, db)
                self.assertIs(denied.exception, error)
                locked.assert_called_once()
                self.assertEqual(events, ["begin", "commit", "begin", "rollback"])
                self._no_writes(service, db)

    def test_nonrelationship_entry_errors_propagate(self):
        from app.services.couple_access import G01MembershipConflict
        from app.services.g01_mysql_lock_v2 import MySQLStageProtocolError
        for error in (G01MembershipConflict("fixture conflict"), MySQLStageProtocolError("fixture protocol")):
            with self.subTest(error=type(error).__name__):
                service, db, payload, _, events = self._fixture(error=error)
                with self.assertRaises(type(error)) as denied:
                    service.close_account(payload, db)
                self.assertIs(denied.exception, error)
                self.assertEqual(events, ["begin", "commit", "begin", "rollback"])
                self._no_writes(service, db)

    def test_normal_unpaired_active_close_still_writes(self):
        service, db, payload, locked, events = self._fixture(paired=False, user={"closed_at": None})
        self.assertEqual(service.close_account(payload, db).user_id, payload.target_user_id)
        self.assertIsNotNone(locked.closed_at)
        self.assertEqual(db.execute.call_count, 2)
        db.flush.assert_called_once()
        service.safety_exit.assert_not_called()
        self.assertEqual(events, ["begin", "commit", "begin", "commit"])
