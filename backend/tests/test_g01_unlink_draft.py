"""Isolated G01 HTTP draft tests. Synthetic in-memory SQLite, mock WeChat only.

The production FastAPI app is NEVER imported/modified here. The G01 router is
mounted only inside a new FastAPI() instance created by each test.
"""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.g01_unlink_draft import draft_router
from app.database import get_db
from app.dependencies import get_current_user_id
from app.models import (
    AuthSession, Base, Couple, CoupleUnlinkRequest,
    CurrentCoupleMembership, User,
)
from app.services.g01_recent_auth import G01WechatProof


class G01UnlinkDraftHTTPTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite://", poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )

        @event.listens_for(self.engine, "connect")
        def foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)  # Synthetic only; NO Alembic.
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        self.bearer = "A" * 43
        self.key = "test-key-" + "X" * 20
        with Session(self.engine) as db:
            with db.begin():
                a = User(user_name="synthetic A", wechat_openid="wx_synthetic_a", is_couple_linked=True)
                b = User(user_name="synthetic B", wechat_openid="wx_synthetic_b", is_couple_linked=True)
                db.add_all([a, b])
                db.flush()
                c = Couple(partner_a_id=a.user_id, partner_b_id=b.user_id, status="active")
                db.add(c)
                db.flush()
                self.a, self.b, self.couple = a.user_id, b.user_id, c.couple_id
                db.add_all([
                    CurrentCoupleMembership(user_id=self.a, couple_id=self.couple, side="A", created_at=now),
                    CurrentCoupleMembership(user_id=self.b, couple_id=self.couple, side="B", created_at=now),
                    AuthSession(user_id=self.a, token_hash=sha256(self.bearer.encode("ascii")).hexdigest(),
                                created_at=now, expires_at=now + timedelta(hours=1)),
                ])

        self.actor = self.a
        self.app = FastAPI()
        self.app.include_router(draft_router, prefix="/api/v1")
        self.app.dependency_overrides[get_current_user_id] = lambda: self.actor

        def override_db():
            with Session(self.engine) as db:
                yield db

        self.app.dependency_overrides[get_db] = override_db
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.app.dependency_overrides.clear()
        self.engine.dispose()

    def count(self):
        with Session(self.engine) as db:
            return db.scalar(select(func.count()).select_from(CoupleUnlinkRequest))

    def post(self, *, key=None, code="synthetic-one-time-code", confirm=True, bearer=True):
        headers = {"Idempotency-Key": self.key if key is None else key}
        if bearer:
            headers["Authorization"] = "Bearer " + self.bearer
        return self.client.post(
            "/api/v1/couples/unlink/requests",
            headers=headers, json={"confirm": confirm, "wechat_code": code},
        )

    def proof_patch(self, openid="wx_synthetic_a"):
        return patch(
            "app.api.g01_unlink_draft.exchange_g01_wechat_proof",
            return_value=G01WechatProof(operation="unlink_request_create", openid=openid),
        )

    def test_draft_not_registered_in_production_app(self):
        from app.main import app as production_app
        paths = {getattr(route, "path", "") for route in production_app.routes}
        self.assertNotIn("/api/v1/couples/unlink/requests", paths)

    def test_create_201_and_one_pending_request(self):
        with self.proof_patch() as exchange:
            r = self.post()
            exchange.assert_called_once_with(code="synthetic-one-time-code", operation="unlink_request_create")
        self.assertEqual(r.status_code, 201, r.text)
        body = r.json()
        self.assertEqual(body["status"], "pending")
        self.assertTrue(body["requester_is_me"])
        self.assertFalse(body["can_respond"])
        self.assertEqual(self.count(), 1)

    def test_repeated_key_does_not_create_second_request(self):
        with self.proof_patch():
            a, b = self.post(), self.post()
        self.assertEqual((a.status_code, b.status_code), (201, 201), (a.text, b.text))
        self.assertEqual(a.json()["request_id"], b.json()["request_id"])
        self.assertEqual(self.count(), 1)

    def test_wrong_wechat_identity_rejected_without_write(self):
        with self.proof_patch(openid="wx_someone_else"):
            r = self.post()
        self.assertEqual(r.status_code, 401, r.text)
        self.assertEqual(self.count(), 0)

    def test_missing_bearer_rejected_before_wechat_exchange(self):
        with self.proof_patch() as exchange:
            r = self.post(bearer=False)
            exchange.assert_not_called()
        self.assertEqual(r.status_code, 401, r.text)
        self.assertEqual(self.count(), 0)

    def test_invalid_key_rejected_before_wechat_exchange(self):
        with self.proof_patch() as exchange:
            r = self.post(key="short")
            exchange.assert_not_called()
        self.assertEqual(r.status_code, 400, r.text)
        self.assertEqual(self.count(), 0)

    def test_unconfirmed_request_rejected_without_write(self):
        with self.proof_patch() as exchange:
            r = self.post(confirm=False)
            exchange.assert_not_called()
        self.assertEqual(r.status_code, 422, r.text)
        self.assertEqual(self.count(), 0)

    def test_wechat_exchange_failure_rejected_without_write(self):
        from fastapi import HTTPException
        with patch("app.api.g01_unlink_draft.exchange_g01_wechat_proof",
                   side_effect=HTTPException(status_code=401, detail="无效微信 Code")):
            r = self.post()
        self.assertEqual(r.status_code, 401, r.text)
        self.assertEqual(self.count(), 0)

    def test_unlinked_actor_cannot_start_request(self):
        with Session(self.engine) as db:
            with db.begin():
                db.get(Couple, self.couple).status = "unlinked"
        with self.proof_patch():
            r = self.post()
        self.assertIn(r.status_code, (404, 409), r.text)
        self.assertEqual(self.count(), 0)

    def test_unknown_actor_session_rejected(self):
        self.actor = self.b  # Auth dependency synthetic; no valid Bearer for B.
        with self.proof_patch(openid="wx_synthetic_b"):
            r = self.post()
        self.assertEqual(r.status_code, 401, r.text)
        self.assertEqual(self.count(), 0)


if __name__ == "__main__":
    unittest.main()
