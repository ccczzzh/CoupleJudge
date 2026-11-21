"""G01 unregistered action drafts: isolated synthetic SQLite, fake WeChat only.

Never loads user/developer databases or runs Alembic.  Own FastAPI test app
mounts only the draft router, NOT the production app.
"""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import uuid4
import unittest
from unittest.mock import patch

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.g01_unlink_actions_draft import actions_draft_router
from app.database import get_db
from app.dependencies import get_current_user_id
from app.models import (
    AuthSession, Base, Couple, CoupleUnlinkRequest,
    CurrentCoupleMembership, User,
)
from app.services.couple_access import lock_g01_sqlite_transaction
from app.services.couple_unlink import create_unlink_request
from app.services.g01_recent_auth import G01WechatProof


class G01UnlinkActionsDraftHTTPTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite://", poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )

        @event.listens_for(self.engine, "connect")
        def enable_fk(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)  # Brand new synthetic schema only.
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        self.keys = {
            "respond": "respond_" + "R" * 24,
            "cancel": "cancel_" + "C" * 24,
            "safety": "safety_" + "S" * 24,
        }
        self.tokens = {"a": "A" * 43, "b": "B" * 43, "x": "X" * 43}
        self.openids = {"a": "wx_test_a", "b": "wx_test_b", "x": "wx_test_outsider"}
        with Session(self.engine) as db:
            with db.begin():
                a = User(user_name="Synthetic A", wechat_openid=self.openids["a"], is_couple_linked=True)
                b = User(user_name="Synthetic B", wechat_openid=self.openids["b"], is_couple_linked=True)
                x = User(user_name="Synthetic outsider", wechat_openid=self.openids["x"], is_couple_linked=False)
                db.add_all((a, b, x))
                db.flush()
                couple = Couple(partner_a_id=a.user_id, partner_b_id=b.user_id, status="active")
                db.add(couple)
                db.flush()
                self.user_ids = {"a": a.user_id, "b": b.user_id, "x": x.user_id}
                self.couple_id = couple.couple_id
                db.add_all([
                    CurrentCoupleMembership(user_id=a.user_id, couple_id=couple.couple_id, side="A", created_at=now),
                    CurrentCoupleMembership(user_id=b.user_id, couple_id=couple.couple_id, side="B", created_at=now),
                ])
                for alias in ("a", "b", "x"):
                    db.add(AuthSession(
                        user_id=self.user_ids[alias],
                        token_hash=sha256(self.tokens[alias].encode("ascii")).hexdigest(),
                        created_at=now, expires_at=now + timedelta(hours=1),
                    ))

        self.actor_alias = "a"
        self.app = FastAPI()
        self.app.include_router(actions_draft_router, prefix="/api/v1")
        self.app.dependency_overrides[get_current_user_id] = lambda: self.user_ids[self.actor_alias]

        def isolated_db():
            with Session(self.engine) as db:
                yield db

        self.app.dependency_overrides[get_db] = isolated_db
        self.client = TestClient(self.app)
        self.pending_id = None

    def tearDown(self):
        self.client.close()
        self.app.dependency_overrides.clear()
        self.engine.dispose()

    def setup_pending(self):
        with Session(self.engine) as db:
            with db.begin():
                lock_g01_sqlite_transaction(db)
                r = create_unlink_request(
                    db, actor=self.user_ids["a"],
                    idempotency_key="request_" + "Q" * 24, confirm=True,
                )
                self.pending_id = r.request_id
        return str(self.pending_id)

    def send(self, path, *, alias="a", key=None, payload=None, bearer=True):
        self.actor_alias = alias
        headers = {"Idempotency-Key": key if key is not None else self.keys["respond"]}
        if bearer:
            headers["Authorization"] = "Bearer " + self.tokens[alias]
        return self.client.post(path, headers=headers, json=payload if payload is not None else {"wechat_code": "fresh-code"})

    def patch_proof(self, operation, alias=None):
        return patch(
            "app.api.g01_unlink_actions_draft.exchange_g01_wechat_proof",
            return_value=G01WechatProof(operation=operation, openid=self.openids[alias or self.actor_alias]),
        )

    def respond(self, *, alias="b", action="accept", confirm=True, request_id=None, key=None, bearer=True, code="fresh-code"):
        rid = request_id or str(self.pending_id)
        with self.patch_proof("unlink_request_accept" if action == "accept" else "unlink_request_reject", alias):
            return self.send(
                f"/api/v1/couples/unlink/requests/{rid}/respond",
                alias=alias, key=key,
                payload={"action": action, "confirm": confirm, "wechat_code": code},
                bearer=bearer,
            )

    def cancel(self, *, alias="a", request_id=None, key=None):
        rid = request_id or str(self.pending_id)
        with self.patch_proof("unlink_request_cancel", alias):
            return self.send(
                f"/api/v1/couples/unlink/requests/{rid}/cancel",
                alias=alias, key=key or self.keys["cancel"],
                payload={"wechat_code": "fresh-code"},
            )

    def safety(self, *, alias="a", confirm=True, key=None):
        with self.patch_proof("unlink_safety_exit", alias):
            return self.send(
                "/api/v1/couples/unlink/safety-exit", alias=alias,
                key=key or self.keys["safety"],
                payload={"wechat_code": "fresh-code", "confirm": confirm},
            )

    def assert_relationship(self, status, expected_members, linked):
        with Session(self.engine) as db:
            self.assertEqual(db.get(Couple, self.couple_id).status, status)
            self.assertEqual(db.scalar(select(func.count()).select_from(CurrentCoupleMembership)), expected_members)
            for alias in ("a", "b"):
                self.assertIs(db.get(User, self.user_ids[alias]).is_couple_linked, linked)

    def test_actions_not_registered_in_production_app(self):
        from app.main import app as prod
        paths = {getattr(route, "path", "") for route in prod.routes}
        self.assertFalse(any(path.startswith("/api/v1/couples/unlink/") for path in paths))

    def test_accept_unlinks_both_and_minimal_response(self):
        self.setup_pending()
        r = self.respond()
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["status"], "unlinked")
        self.assertEqual(r.json()["method"], "mutual")
        self.assertIsNotNone(r.json()["unlinked_at"])
        self.assertEqual(set(r.json()), {"status", "request_id", "method", "unlinked_at", "replayed"})
        self.assert_relationship("unlinked", 0, False)

    def test_accept_replay_after_unlink(self):
        self.setup_pending()
        first = self.respond()
        second = self.respond()
        self.assertEqual((first.status_code, second.status_code), (200, 200), (first.text, second.text))
        self.assertTrue(second.json()["replayed"])
        self.assertEqual(first.json()["unlinked_at"], second.json()["unlinked_at"])
        self.assert_relationship("unlinked", 0, False)

    def test_reject_maintains_relationship_and_frees_pending_slot(self):
        self.setup_pending()
        r = self.respond(action="reject", confirm=None)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["status"], "rejected")
        self.assertIsNone(r.json()["unlinked_at"])
        self.assert_relationship("active", 2, True)
        with Session(self.engine) as db:
            row = db.get(CoupleUnlinkRequest, self.pending_id)
            self.assertEqual((row.status, row.pending_slot), ("rejected", None))

    def test_reject_replay(self):
        self.setup_pending()
        first = self.respond(action="reject", confirm=None)
        second = self.respond(action="reject", confirm=None)
        self.assertEqual((first.status_code, second.status_code), (200, 200))
        self.assertTrue(second.json()["replayed"])

    def test_cancel_only_by_requester(self):
        self.setup_pending()
        invalid = self.cancel(alias="b")
        self.assertEqual(invalid.status_code, 404, invalid.text)
        valid = self.cancel(alias="a")
        self.assertEqual(valid.status_code, 200, valid.text)
        self.assertEqual(valid.json()["status"], "cancelled")
        self.assert_relationship("active", 2, True)

    def test_cancel_replay(self):
        self.setup_pending()
        first = self.cancel()
        second = self.cancel()
        self.assertEqual((first.status_code, second.status_code), (200, 200))
        self.assertTrue(second.json()["replayed"])

    def test_only_responder_can_accept(self):
        self.setup_pending()
        r = self.respond(alias="a")
        self.assertEqual(r.status_code, 404, r.text)
        self.assert_relationship("active", 2, True)

    def test_unknown_request_denied(self):
        self.setup_pending()
        r = self.respond(request_id=str(uuid4()))
        self.assertEqual(r.status_code, 404, r.text)
        self.assert_relationship("active", 2, True)

    def test_outsider_denied(self):
        self.setup_pending()
        r = self.respond(alias="x")
        self.assertIn(r.status_code, (404, 409), r.text)
        self.assert_relationship("active", 2, True)

    def test_accept_missing_confirm_422_no_mutation(self):
        self.setup_pending()
        r = self.respond(confirm=False)
        self.assertEqual(r.status_code, 422, r.text)
        self.assert_relationship("active", 2, True)

    def test_safety_exit_unlinks_without_partner_approval(self):
        r = self.safety()
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["method"], "safety")
        self.assert_relationship("unlinked", 0, False)

    def test_safety_exit_replay_idempotent(self):
        first = self.safety()
        second = self.safety()
        self.assertEqual((first.status_code, second.status_code), (200, 200), (first.text, second.text))
        self.assertTrue(second.json()["replayed"])
        self.assert_relationship("unlinked", 0, False)

    def test_safety_supersedes_pending(self):
        self.setup_pending()
        r = self.safety()
        self.assertEqual(r.status_code, 200, r.text)
        with Session(self.engine) as db:
            row = db.get(CoupleUnlinkRequest, self.pending_id)
            self.assertEqual((row.status, row.pending_slot), ("superseded", None))
        self.assert_relationship("unlinked", 0, False)

    def test_safety_exit_paused_relationship_allowed(self):
        with Session(self.engine) as db:
            with db.begin():
                db.get(Couple, self.couple_id).status = "paused"
        r = self.safety()
        self.assertEqual(r.status_code, 200, r.text)
        self.assert_relationship("unlinked", 0, False)

    def test_safety_exit_requires_confirmation(self):
        r = self.safety(confirm=False)
        self.assertEqual(r.status_code, 422, r.text)
        self.assert_relationship("active", 2, True)

    def test_wrong_wechat_identity_does_not_unlink(self):
        self.setup_pending()
        with self.patch_proof("unlink_request_accept", "a"):
            r = self.send(
                f"/api/v1/couples/unlink/requests/{self.pending_id}/respond",
                alias="b", payload={"action": "accept", "confirm": True, "wechat_code": "fresh-code"},
            )
        self.assertEqual(r.status_code, 401, r.text)
        self.assert_relationship("active", 2, True)

    def test_missing_bearer_rejected_before_exchange(self):
        self.setup_pending()
        with self.patch_proof("unlink_request_accept") as exchange:
            r = self.send(
                f"/api/v1/couples/unlink/requests/{self.pending_id}/respond", alias="b", bearer=False,
                payload={"action": "accept", "confirm": True, "wechat_code": "fresh-code"},
            )
            exchange.assert_not_called()
        self.assertEqual(r.status_code, 401, r.text)
        self.assert_relationship("active", 2, True)

    def test_invalid_key_rejected_before_exchange(self):
        with self.patch_proof("unlink_safety_exit") as exchange:
            r = self.send(
                "/api/v1/couples/unlink/safety-exit", key="short",
                payload={"confirm": True, "wechat_code": "fresh-code"},
            )
            exchange.assert_not_called()
        self.assertEqual(r.status_code, 400, r.text)
        self.assert_relationship("active", 2, True)

    def test_wechat_exchange_error_does_not_unlink(self):
        with patch("app.api.g01_unlink_actions_draft.exchange_g01_wechat_proof",
                   side_effect=HTTPException(status_code=401, detail="bad code")):
            r = self.send(
                "/api/v1/couples/unlink/safety-exit",
                payload={"confirm": True, "wechat_code": "bad"},
            )
        self.assertEqual(r.status_code, 401, r.text)
        self.assert_relationship("active", 2, True)

    def test_reused_key_for_other_response_is_conflict(self):
        self.setup_pending()
        r = self.respond(action="reject", confirm=None)
        self.assertEqual(r.status_code, 200, r.text)
        conflict = self.respond(action="accept", confirm=True)
        self.assertEqual(conflict.status_code, 409, conflict.text)
        self.assert_relationship("active", 2, True)

    def test_invalid_request_uuid_is_422(self):
        r = self.respond(request_id="not-a-uuid")
        self.assertEqual(r.status_code, 422, r.text)


if __name__ == "__main__":
    unittest.main()
