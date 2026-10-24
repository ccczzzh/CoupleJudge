"""Step 6.80.38: isolate actual FastAPI logout/token-revocation behaviour.

Run this in the existing CoupleJudge test suite. Every test uses a brand-new
SQLite in-memory database, synthetic users and synthetic bearer sessions.
No live network calls, WeChat authentication, production/dev SQLite files,
.env secrets, or real accounts are accessed or modified.
"""

import unittest
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import secrets
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.main import app
from app.models import AuthSession, Base, User


class TestLogoutRevocation(unittest.TestCase):
    def setUp(self):
        # StaticPool keeps the same isolated RAM database visible to threads
        # that FastAPI's synchronous TestClient may use.
        self.engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _):
            cursor = connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys=ON")
            finally:
                cursor.close()

        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(
            bind=self.engine, autoflush=False, expire_on_commit=False
        )

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        self.primary_token = secrets.token_urlsafe(32)
        self.other_token = secrets.token_urlsafe(32)
        with self.session_factory.begin() as db:
            user = User(user_name="BTWN isolated logout-test user")
            db.add(user)
            db.flush()
            self.user_id = user.user_id
            for token in (self.primary_token, self.other_token):
                db.add(
                    AuthSession(
                        user_id=user.user_id,
                        token_hash=sha256(token.encode("ascii")).hexdigest(),
                        created_at=now,
                        expires_at=now + timedelta(hours=2),
                        revoked_at=None,
                    )
                )

        # The endpoint get_db and the auth dependency's separate session factory
        # BOTH point to the isolated memory DB. Do not override authentication
        # itself, as that would make a revocation test meaningless.
        self.previous_overrides = dict(app.dependency_overrides)

        def isolated_get_db():
            with self.session_factory() as db:
                yield db

        app.dependency_overrides[get_db] = isolated_get_db
        self.auth_factory_patch = patch(
            "app.dependencies._session_factory", return_value=self.session_factory
        )
        self.auth_factory_patch.start()
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        self.auth_factory_patch.stop()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.previous_overrides)
        self.engine.dispose()

    @staticmethod
    def auth_header(token):
        return {"Authorization": f"Bearer {token}"}

    def protected_read(self, token):
        # Listing decisions is a real protected API; without a relationship,
        # a valid session simply sees an empty list (HTTP 200).
        return self.client.get(
            "/api/v1/decisions?limit=1", headers=self.auth_header(token)
        )

    def logout(self, token):
        return self.client.post(
            "/api/v1/auth/logout", headers=self.auth_header(token)
        )

    def test_logout_revokes_token_and_next_protected_request_is_401(self):
        self.assertEqual(self.protected_read(self.primary_token).status_code, 200)
        response = self.logout(self.primary_token)
        self.assertEqual(response.status_code, 204)

        with self.session_factory() as db:
            record = db.scalar(
                select(AuthSession).where(
                    AuthSession.token_hash
                    == sha256(self.primary_token.encode("ascii")).hexdigest()
                )
            )
            self.assertIsNotNone(record)
            self.assertIsNotNone(record.revoked_at)

        blocked = self.protected_read(self.primary_token)
        self.assertEqual(blocked.status_code, 401)
        self.assertEqual(blocked.headers.get("www-authenticate"), "Bearer")

    def test_logout_one_session_does_not_revoke_another(self):
        self.assertEqual(self.protected_read(self.primary_token).status_code, 200)
        self.assertEqual(self.protected_read(self.other_token).status_code, 200)
        self.assertEqual(self.logout(self.primary_token).status_code, 204)
        self.assertEqual(self.protected_read(self.primary_token).status_code, 401)
        self.assertEqual(self.protected_read(self.other_token).status_code, 200)

    def test_repeated_logout_with_revoked_token_returns_401(self):
        self.assertEqual(self.logout(self.primary_token).status_code, 204)
        self.assertEqual(self.logout(self.primary_token).status_code, 401)
        self.assertEqual(self.protected_read(self.primary_token).status_code, 401)


if __name__ == "__main__":
    unittest.main()
