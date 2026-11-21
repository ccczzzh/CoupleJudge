"""G01-B3: isolated HTTP integration using ORIGINAL auth dependencies.

Security boundary:
- No dependency_overrides[get_current_user_id] / override bearer resolver.
- Original login, logout and token-hash session lookup run unchanged.
- Only network WeChat code exchange is replaced by a deterministic one-use stub.
- A brand-new SQLite in-memory schema per test; no Alembic/0009, no disk DB.
- Draft G01 routers mounted ONLY in this test-created FastAPI app.
- NO proof/actor/bearer authorization guard is monkeypatched.

Passing does NOT prove a real Tencent WeChat exchange, multi-worker races,
MySQL support, original production router registration or release safety.
"""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from unittest.mock import patch
import unittest
from uuid import UUID

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.auth import router as auth_router
from app.api.couples import router as couples_router
from app.api.g01_unlink_draft import draft_router
from app.api.g01_unlink_actions_draft import actions_draft_router
from app.models import (
    AuthSession, Base, Couple, CoupleUnlinkRequest, CurrentCoupleMembership, User,
)


class G01B3OriginalAuthHTTPTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite://", poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )

        @event.listens_for(self.engine, "connect")
        def enable_fk(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)  # NEW memory DB only; NO Alembic.
        self.factory = sessionmaker(bind=self.engine, autoflush=False, expire_on_commit=False)
        self.used_codes = set()
        self.code_calls = []
        self.patchers = [
            patch("app.database._session_factory", return_value=self.factory),
            patch("app.dependencies._session_factory", return_value=self.factory),
            patch("app.api.auth.exchange_wechat_code", side_effect=self._fake_wechat_exchange),
            patch("app.services.g01_recent_auth.exchange_wechat_code", side_effect=self._fake_wechat_exchange),
        ]
        for p in self.patchers:
            p.start()
        self.addCleanup(self._stop_patchers)
        self.addCleanup(self.engine.dispose)

        self.app = FastAPI()
        self.app.include_router(auth_router, prefix="/api/v1")
        self.app.include_router(couples_router, prefix="/api/v1")
        self.app.include_router(draft_router, prefix="/api/v1")
        self.app.include_router(actions_draft_router, prefix="/api/v1")
        self.assertFalse(self.app.dependency_overrides)
        self.client = TestClient(self.app)
        self.addCleanup(self.client.close)

        self.tokens = {}
        self.ids = {}
        for alias in ("a", "b", "x"):
            result = self.client.post("/api/v1/auth/wechat/login", json={"code": f"{alias}:login"})
            self.assertEqual(result.status_code, 200, result.text)
            body = result.json()
            self.tokens[alias] = body["access_token"]
            self.assertEqual(len(self.tokens[alias]), 43)
            self.ids[alias] = UUID(body["user_id"])

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        with self.factory() as db:
            with db.begin():
                a = db.get(User, self.ids["a"])
                b = db.get(User, self.ids["b"])
                a.is_couple_linked = True
                b.is_couple_linked = True
                couple = Couple(partner_a_id=a.user_id, partner_b_id=b.user_id, status="active")
                db.add(couple)
                db.flush()
                self.couple_id = couple.couple_id
                db.add_all([
                    CurrentCoupleMembership(user_id=a.user_id, couple_id=couple.couple_id,
                                            side="A", created_at=now),
                    CurrentCoupleMembership(user_id=b.user_id, couple_id=couple.couple_id,
                                            side="B", created_at=now),
                ])

    def _stop_patchers(self):
        for p in reversed(self.patchers):
            p.stop()

    def _fake_wechat_exchange(self, code):
        """Stub ONLY Tencent jscode2session, simulating one-use wx.login codes."""
        self.code_calls.append(code)
        if not isinstance(code, str) or code in self.used_codes:
            raise HTTPException(status_code=401, detail="无效或已使用的微信临时凭证")
        alias, sep, purpose = code.partition(":")
        if sep != ":" or alias not in ("a", "b", "x") or not purpose:
            raise HTTPException(status_code=401, detail="无效的微信临时凭证")
        self.used_codes.add(code)
        return {"a": "wx_g01_b3_a", "b": "wx_g01_b3_b", "x": "wx_g01_b3_x"}[alias]

    def _headers(self, alias, *, key=None):
        headers = {"Authorization": "Bearer " + self.tokens[alias]}
        if key is not None:
            headers["Idempotency-Key"] = key
        return headers

    def _create(self, *, actor="a", proof_alias=None, key="g01-b3-create-123456789"):
        proof_alias = actor if proof_alias is None else proof_alias
        return self.client.post(
            "/api/v1/couples/unlink/requests",
            headers=self._headers(actor, key=key),
            json={"confirm": True, "wechat_code": f"{proof_alias}:create"},
        )

    def _pending(self, alias, *, token=True):
        return self.client.get(
            "/api/v1/couples/unlink/requests/pending",
            headers=self._headers(alias) if token else {},
        )

    def _respond(self, request_id, *, actor="b", proof_alias=None, action="accept"):
        proof_alias = actor if proof_alias is None else proof_alias
        return self.client.post(
            f"/api/v1/couples/unlink/requests/{request_id}/respond",
            headers=self._headers(actor, key="g01-b3-respond-123456789"),
            json={"action": action, "confirm": True, "wechat_code": f"{proof_alias}:respond"},
        )

    def _count(self):
        with self.factory() as db:
            return db.scalar(select(func.count()).select_from(CoupleUnlinkRequest))

    def test_original_login_issued_distinct_valid_sessions(self):
        self.assertEqual(len(set(self.tokens.values())), 3)
        self.assertEqual(self._pending("a").status_code, 200)
        self.assertIsNone(self._pending("a").json())
        self.assertEqual(self.client.get("/api/v1/couples/me", headers=self._headers("a")).status_code, 200)
        self.assertEqual(self.client.get("/api/v1/couples/me", headers=self._headers("x")).status_code, 404)
        with self.factory() as db:
            hashes = set(db.scalars(select(AuthSession.token_hash)).all())
        self.assertEqual(len(hashes), 3)
        self.assertIn(sha256(self.tokens["a"].encode("ascii")).hexdigest(), hashes)
        self.assertNotIn(self.tokens["a"], hashes)

    def test_original_bearer_resolution_for_both_pending_roles(self):
        created = self._create()
        self.assertEqual(created.status_code, 201, created.text)
        a = self._pending("a")
        b = self._pending("b")
        self.assertEqual((a.status_code, b.status_code), (200, 200))
        self.assertEqual(a.json()["request_id"], created.json()["request_id"])
        self.assertTrue(a.json()["requester_is_me"])
        self.assertFalse(a.json()["can_respond"])
        self.assertFalse(b.json()["requester_is_me"])
        self.assertTrue(b.json()["can_respond"])
        self.assertEqual(self._count(), 1)
        self.assertNotIn("a:create", created.text)

    def test_original_auth_full_mutual_unlink(self):
        created = self._create()
        self.assertEqual(created.status_code, 201, created.text)
        result = self._respond(created.json()["request_id"])
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["status"], "unlinked")
        self.assertEqual(result.json()["method"], "mutual")
        with self.factory() as db:
            self.assertEqual(db.get(Couple, self.couple_id).status, "unlinked")
            self.assertEqual(db.scalar(select(func.count()).select_from(CurrentCoupleMembership)), 0)
            self.assertFalse(db.get(User, self.ids["a"]).is_couple_linked)
            self.assertFalse(db.get(User, self.ids["b"]).is_couple_linked)
        for alias in ("a", "b"):
            self.assertEqual(self._pending(alias).status_code, 404)
            self.assertEqual(self.client.get("/api/v1/couples/me", headers=self._headers(alias)).status_code, 404)

    def test_original_logout_revokes_access_before_pending_read_or_mutation(self):
        created = self._create()
        self.assertEqual(created.status_code, 201, created.text)
        out = self.client.post("/api/v1/auth/logout", headers=self._headers("b"))
        self.assertEqual(out.status_code, 204, out.text)
        self.assertEqual(self._pending("b").status_code, 401)
        used_before = set(self.used_codes)
        attempt = self._respond(created.json()["request_id"])
        self.assertEqual(attempt.status_code, 401, attempt.text)
        self.assertEqual(self.used_codes, used_before)
        self.assertEqual(self._pending("a").status_code, 200)
        with self.factory() as db:
            self.assertEqual(db.get(Couple, self.couple_id).status, "active")

    def test_original_expired_session_does_not_authorize_pending_read(self):
        created = self._create()
        self.assertEqual(created.status_code, 201, created.text)
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        digest = sha256(self.tokens["b"].encode("ascii")).hexdigest()
        with self.factory() as db:
            with db.begin():
                row = db.scalar(select(AuthSession).where(AuthSession.token_hash == digest))
                row.created_at = now - timedelta(days=2)
                row.expires_at = now - timedelta(days=1)
        self.assertEqual(self._pending("b").status_code, 401)
        self.assertEqual(self._pending("a").status_code, 200)

    def test_original_auth_requires_valid_bearer_for_read_and_create(self):
        self.assertEqual(self._pending("a", token=False).status_code, 401)
        self.assertEqual(self.client.post(
            "/api/v1/couples/unlink/requests",
            headers={"Idempotency-Key": "g01-b3-no-bearer-123456789"},
            json={"confirm": True, "wechat_code": "a:no-bearer"},
        ).status_code, 401)
        self.assertNotIn("a:no-bearer", self.used_codes)
        self.assertEqual(self._count(), 0)

    def test_valid_bearer_wrong_wechat_identity_cannot_create(self):
        r = self._create(actor="a", proof_alias="b")
        self.assertEqual(r.status_code, 401, r.text)
        self.assertEqual(self._count(), 0)
        self.assertEqual(self._pending("a").status_code, 200)
        self.assertIsNone(self._pending("a").json())

    def test_valid_bearer_wrong_wechat_identity_cannot_accept(self):
        created = self._create()
        self.assertEqual(created.status_code, 201, created.text)
        bad = self._respond(created.json()["request_id"], actor="b", proof_alias="a")
        self.assertEqual(bad.status_code, 401, bad.text)
        self.assertEqual(self._pending("b").status_code, 200)
        with self.factory() as db:
            self.assertEqual(db.get(Couple, self.couple_id).status, "active")

    def test_outsider_real_bearer_never_sees_unlink_request(self):
        created = self._create()
        self.assertEqual(created.status_code, 201, created.text)
        outsider = self._pending("x")
        self.assertEqual(outsider.status_code, 404, outsider.text)
        self.assertNotIn(created.json()["request_id"], outsider.text)

    def test_requester_cannot_accept_their_own_unlink_request(self):
        created = self._create()
        self.assertEqual(created.status_code, 201, created.text)
        response = self._respond(created.json()["request_id"], actor="a")
        self.assertEqual(response.status_code, 404, response.text)
        with self.factory() as db:
            self.assertEqual(db.get(Couple, self.couple_id).status, "active")

    def test_original_auth_safety_exit_revokes_both_memberships(self):
        response = self.client.post(
            "/api/v1/couples/unlink/safety-exit",
            headers=self._headers("a", key="g01-b3-safety-123456789"),
            json={"confirm": True, "wechat_code": "a:safety"},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["method"], "safety")
        self.assertEqual(self._pending("b").status_code, 404)
        with self.factory() as db:
            self.assertEqual(db.get(Couple, self.couple_id).status, "unlinked")
            self.assertEqual(db.scalar(select(func.count()).select_from(CurrentCoupleMembership)), 0)

    def test_wechat_code_reuse_rejected_by_network_stub_before_new_operation(self):
        created = self._create()
        self.assertEqual(created.status_code, 201, created.text)
        repeated = self._create(key="g01-b3-new-key-123456789")
        self.assertEqual(repeated.status_code, 401, repeated.text)
        self.assertEqual(self._count(), 1)

    def test_g01_draft_router_remains_unregistered_in_original_main(self):
        from app.main import app as production_app
        original = {getattr(r, "path", "") for r in production_app.routes}
        self.assertFalse(any(path.startswith("/api/v1/couples/unlink/") for path in original))
        self.assertEqual(self._pending("a").status_code, 200)
        with TestClient(production_app) as prod_client:
            self.assertEqual(prod_client.get("/api/v1/couples/unlink/requests/pending").status_code, 404)
            self.assertEqual(prod_client.post("/api/v1/couples/unlink/requests").status_code, 404)
            self.assertEqual(prod_client.post("/api/v1/couples/unlink/safety-exit").status_code, 404)
        self.assertFalse(self.app.dependency_overrides)


if __name__ == "__main__":
    unittest.main()
