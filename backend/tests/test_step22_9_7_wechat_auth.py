"""WeChat authentication regression tests. No real WeChat network calls."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import httpx
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.database import _session_factory
from app.main import app
from app.models import AuthSession, Base, User
from app.services.wechat_auth import exchange_wechat_code


class TestWechatAuthentication(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "wechat_auth.sqlite3"
        self.url = "sqlite+pysqlite:///" + self.path.as_posix()
        self.env = patch.dict(os.environ, {"COUPLEJUDGE_DATABASE_URL": self.url})
        self.env.start()
        _session_factory.cache_clear()
        engine = create_engine(self.url)
        Base.metadata.create_all(engine)
        engine.dispose()
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        # Windows keeps SQLite files locked while SQLAlchemy holds pooled
        # connections. Dispose the cached engine BEFORE deleting the temp DB.
        factory = _session_factory()
        factory.kw["bind"].dispose()
        _session_factory.cache_clear()
        self.env.stop()
        self.dir.cleanup()

    def login(self, openid="openid-user-123"):
        with patch("app.api.auth.exchange_wechat_code", return_value=openid):
            return self.client.post("/api/v1/auth/wechat/login", json={"code": "short-lived-wechat-code", "adult_confirmed": True})

    def test_missing_bearer_returns_401_and_no_x_user_id(self):
        r = self.client.get("/api/v1/couples/me")
        self.assertEqual(r.status_code, 401)
        r = self.client.get("/api/v1/couples/me", headers={"X-User-Id": "some-id"})
        self.assertEqual(r.status_code, 401)
        self.assertEqual(self.client.get("/api/v1/couples/me", headers={"Authorization": "Bearer fake"}).status_code, 401)

    def test_new_user_login_creates_hashed_session(self):
        r = self.login()
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json()
        self.assertEqual(body["token_type"], "bearer")
        self.assertEqual(body["expires_in"], 86400)
        self.assertEqual(len(body["access_token"]), 43)
        with _session_factory()() as db:
            user = db.scalar(select(User).where(User.wechat_openid == "openid-user-123"))
            self.assertEqual(str(user.user_id), body["user_id"])
            self.assertEqual(user.user_name, "微信用户")
            sess = db.scalar(select(AuthSession))
            self.assertNotEqual(sess.token_hash, body["access_token"])
            self.assertEqual(sess.token_hash, sha256(body["access_token"].encode("ascii")).hexdigest())
            self.assertGreater(sess.expires_at, sess.created_at)
        # Verified login now reaches the authenticated, empty-couple endpoint.
        response = self.client.get("/api/v1/couples/me", headers={"Authorization": "Bearer " + body["access_token"]})
        self.assertEqual(response.status_code, 404, response.text)

    def test_second_login_reuses_user_and_old_login_works(self):
        a = self.login().json()
        b = self.login().json()
        self.assertEqual(a["user_id"], b["user_id"])
        self.assertNotEqual(a["access_token"], b["access_token"])
        with _session_factory()() as db:
            self.assertEqual(len(db.scalars(select(User)).all()), 1)
            self.assertEqual(len(db.scalars(select(AuthSession)).all()), 2)

    def test_logout_revokes_only_current_token(self):
        a = self.login().json()["access_token"]
        b = self.login().json()["access_token"]
        response = self.client.post("/api/v1/auth/logout", headers={"Authorization": "Bearer " + a})
        self.assertEqual(response.status_code, 204, response.text)
        self.assertEqual(self.client.get("/api/v1/couples/me", headers={"Authorization": "Bearer " + a}).status_code, 401)
        self.assertEqual(self.client.get("/api/v1/couples/me", headers={"Authorization": "Bearer " + b}).status_code, 404)

    def test_expired_token_rejected(self):
        token = self.login().json()["access_token"]
        with _session_factory()() as db:
            with db.begin():
                sess = db.scalar(select(AuthSession))
                sess.created_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=2)
                sess.expires_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=1)
        self.assertEqual(self.client.get("/api/v1/couples/me", headers={"Authorization": "Bearer " + token}).status_code, 401)

    def test_invalid_payload_no_client_identifiers(self):
        self.assertEqual(self.client.post("/api/v1/auth/wechat/login", json={"code": "", "adult_confirmed": True}).status_code, 422)
        self.assertEqual(self.client.post("/api/v1/auth/wechat/login", json={"code": "test", "adult_confirmed": True, "openid": "spoofed"}).status_code, 422)
        self.assertEqual(self.client.post("/api/v1/auth/wechat/login", json={"code": "a b", "adult_confirmed": True}).status_code, 422)

    def test_failed_wechat_exchange_does_not_create_any_user(self):
        with patch("app.api.auth.exchange_wechat_code", side_effect=HTTPException(status_code=401, detail="无效的微信登录凭证")):
            r = self.client.post("/api/v1/auth/wechat/login", json={"code": "invalid-code", "adult_confirmed": True})
        self.assertEqual(r.status_code, 401)
        with _session_factory()() as db:
            self.assertEqual(len(db.scalars(select(User)).all()), 0)


class TestWechatCodeExchange(unittest.TestCase):
    def test_missing_secret_fails_closed_without_http(self):
        with patch.dict(os.environ, {"COUPLEJUDGE_WECHAT_APP_ID": "", "COUPLEJUDGE_WECHAT_APP_SECRET": ""}), \
             patch("app.services.wechat_auth.httpx.get") as get:
            with self.assertRaises(HTTPException) as e:
                exchange_wechat_code("code")
            self.assertEqual(e.exception.status_code, 503)
            get.assert_not_called()

    def test_success_reads_openid_only(self):
        result = Mock()
        result.json.return_value = {"openid": "wx-user-a", "session_key": "should-not-be-returned", "unionid": "X"}
        result.raise_for_status.return_value = None
        with patch.dict(os.environ, {"COUPLEJUDGE_WECHAT_APP_ID": "wx-app", "COUPLEJUDGE_WECHAT_APP_SECRET": "secret"}), \
             patch("app.services.wechat_auth.httpx.get", return_value=result) as get:
            self.assertEqual(exchange_wechat_code("one-time-code"), "wx-user-a")
            self.assertEqual(get.call_args.kwargs["params"]["grant_type"], "authorization_code")
            self.assertEqual(get.call_args.kwargs["params"]["js_code"], "one-time-code")

    def test_wechat_error_does_not_expose_secrets(self):
        result = Mock()
        result.json.return_value = {"errcode": 40029, "errmsg": "invalid code"}
        result.raise_for_status.return_value = None
        with patch.dict(os.environ, {"COUPLEJUDGE_WECHAT_APP_ID": "wx-app", "COUPLEJUDGE_WECHAT_APP_SECRET": "very-secret"}), \
             patch("app.services.wechat_auth.httpx.get", return_value=result):
            with self.assertRaises(HTTPException) as e:
                exchange_wechat_code("invalid-code")
            self.assertEqual(e.exception.status_code, 401)
            self.assertNotIn("very-secret", str(e.exception.detail))

    def test_network_error_sanitised(self):
        with patch.dict(os.environ, {"COUPLEJUDGE_WECHAT_APP_ID": "wx-app", "COUPLEJUDGE_WECHAT_APP_SECRET": "very-secret"}), \
             patch("app.services.wechat_auth.httpx.get", side_effect=httpx.ConnectError("failure")):
            with self.assertRaises(HTTPException) as e:
                exchange_wechat_code("invalid-code")
            self.assertEqual(e.exception.status_code, 502)
            self.assertNotIn("very-secret", str(e.exception.detail))
