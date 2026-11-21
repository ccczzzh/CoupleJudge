"""Offline, in-memory SQLite-only checks for the non-routed G01 step-up guard."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import AuthSession, Base, User
from app.services.couple_access import lock_g01_sqlite_transaction
from app.services.g01_recent_auth import (
    exchange_g01_wechat_proof, require_g01_recent_auth,
)


class G01RecentAuthContractTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite+pysqlite://", poolclass=StaticPool,
                                    connect_args={"check_same_thread": False})

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)  # Synthetic memory only; no Alembic.
        self.bearer = "A" * 43
        self.now = datetime.now(timezone.utc).replace(tzinfo=None)
        with Session(self.engine) as db:
            with db.begin():
                user = User(user_name="Synthetic actor", wechat_openid="wx_synthetic_A")
                db.add(user)
                db.flush()
                self.actor = user.user_id
                db.add(AuthSession(
                    user_id=self.actor,
                    token_hash=sha256(self.bearer.encode("ascii")).hexdigest(),
                    created_at=self.now,
                    expires_at=self.now + timedelta(hours=1),
                ))

    def tearDown(self):
        self.engine.dispose()

    def proof(self, openid="wx_synthetic_A", operation="unlink_safety_exit"):
        with patch("app.services.g01_recent_auth.exchange_wechat_code", return_value=openid) as exchange:
            proof = exchange_g01_wechat_proof(code="synthetic-one-use-code", operation=operation)
            exchange.assert_called_once_with("synthetic-one-use-code")
            return proof

    def authorize(self, proof, *, operation="unlink_safety_exit", bearer=None, actor=None):
        with Session(self.engine) as db:
            with db.begin():
                lock_g01_sqlite_transaction(db)
                require_g01_recent_auth(
                    db, actor=self.actor if actor is None else actor,
                    bearer_token=self.bearer if bearer is None else bearer,
                    proof=proof, operation=operation,
                )

    def expect_http(self, status, fn):
        with self.assertRaises(HTTPException) as exc:
            fn()
        self.assertEqual(exc.exception.status_code, status)

    def test_current_actor_and_fresh_exchange_pass(self):
        self.authorize(self.proof())

    def test_wrong_wechat_identity_rejected(self):
        self.expect_http(401, lambda: self.authorize(self.proof("wx_other")))

    def test_operation_scope_rejected(self):
        self.expect_http(403, lambda: self.authorize(
            self.proof(operation="unlink_request_create")))

    def test_invalid_bearer_rejected(self):
        self.expect_http(401, lambda: self.authorize(self.proof(), bearer="bad-token"))

    def test_revoked_session_rejected(self):
        with Session(self.engine) as db:
            with db.begin():
                db.scalar(select(AuthSession)).revoked_at = self.now
        self.expect_http(401, lambda: self.authorize(self.proof()))

    def test_expired_session_rejected(self):
        with Session(self.engine) as db:
            with db.begin():
                row = db.scalar(select(AuthSession))
                row.created_at = self.now - timedelta(days=2)
                row.expires_at = self.now - timedelta(days=1)
        self.expect_http(401, lambda: self.authorize(self.proof()))

    def test_missing_g01_writer_lock_fails_closed(self):
        with Session(self.engine) as db:
            with db.begin():
                with self.assertRaises(RuntimeError):
                    require_g01_recent_auth(db, actor=self.actor,
                        bearer_token=self.bearer, proof=self.proof(),
                        operation="unlink_safety_exit")

    def test_bad_code_does_not_call_wechat(self):
        with patch("app.services.g01_recent_auth.exchange_wechat_code") as exchange:
            self.expect_http(422, lambda: exchange_g01_wechat_proof(
                code="not a code", operation="unlink_safety_exit"))
            exchange.assert_not_called()

    def test_failed_exchange_fails_closed(self):
        with patch("app.services.g01_recent_auth.exchange_wechat_code",
                   side_effect=HTTPException(status_code=401, detail="code expired")):
            self.expect_http(401, lambda: exchange_g01_wechat_proof(
                code="expired-code", operation="unlink_safety_exit"))

    def test_unknown_operation_fails_closed_before_exchange(self):
        with patch("app.services.g01_recent_auth.exchange_wechat_code") as exchange:
            with self.assertRaises(RuntimeError):
                exchange_g01_wechat_proof(code="valid-code", operation="unknown")
            exchange.assert_not_called()


if __name__ == "__main__":
    unittest.main()
