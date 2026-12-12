"""Step 09 integration tests. Synthetic principal provided only in tests."""
import os
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import get_db, _session_factory
from app.dependencies import get_current_user_id
from app.main import app
from app.models import Base, Couple, CoupleInvite, Decision, User


class TestStep09API(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite://", connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as session:
            users = [User(user_name=n) for n in ("A", "B", "outsider")]
            session.add_all(users)
            session.commit()
            self.a, self.b, self.outsider = [x.user_id for x in users]
        self.actor = self.a

        def override_db():
            with Session(self.engine) as session:
                yield session

        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_current_user_id] = lambda: self.actor
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        self.engine.dispose()

    def _link(self):
        code_response = self.client.post("/api/v1/couples/invites", json={})
        self.assertEqual(code_response.status_code, 201, code_response.text)
        code = code_response.json()["code"]
        self.actor = self.b
        linked = self.client.post("/api/v1/couples/invites/accept", json={"code": code})
        self.assertEqual(linked.status_code, 200, linked.text)
        return linked.json()

    def test_health_is_public_and_noauth_is_closed(self):
        self.assertEqual(self.client.get("/health").json()["status"], "ok")
        del app.dependency_overrides[get_current_user_id]
        self.assertEqual(self.client.get("/api/v1/couples/me").status_code, 401)
        self.assertEqual(self.client.post("/api/v1/couples/invites", json={}).status_code, 401)
        self.assertEqual(self.client.post("/api/v1/decisions", json={"couple_id": str(uuid4()), "title": "test"}).status_code, 401)

    def test_invite_and_couple_flow_and_no_self_linking(self):
        response = self.client.post("/api/v1/couples/invites", json={})
        self.assertEqual(response.status_code, 201)
        code = response.json()["code"]
        self.assertEqual(len(code), 12)
        self.assertEqual(self.client.post("/api/v1/couples/invites/accept", json={"code": code}).status_code, 400)
        self.actor = self.b
        couple = self.client.post("/api/v1/couples/invites/accept", json={"code": code})
        self.assertEqual(couple.status_code, 200, couple.text)
        self.assertEqual(couple.json()["partner_a_id"], str(self.a))
        self.assertEqual(couple.json()["partner_b_id"], str(self.b))
        self.assertEqual(self.client.get("/api/v1/couples/me").json()["couple_id"], couple.json()["couple_id"])
                # 验证邀请人 A 也能查询到同一个情侣关系
        self.actor = self.a
        a_view = self.client.get("/api/v1/couples/me")
        self.assertEqual(a_view.status_code, 200, a_view.text)
        self.assertEqual(
            a_view.json()["couple_id"],
            couple.json()["couple_id"]
        )

        # 恢复 B 身份，继续原有测试
        self.actor = self.b
        self.assertEqual(self.client.post("/api/v1/couples/invites/accept", json={"code": code}).status_code, 400)
        self.actor = self.outsider
        self.assertEqual(self.client.get("/api/v1/couples/me").status_code, 404)
        with Session(self.engine) as s:
            self.assertEqual(s.query(Couple).count(), 1)
            self.assertNotEqual(s.scalar(select(CoupleInvite)).code_hash, code)

    def test_revoke_requires_inviter_and_prevents_use(self):
        code = self.client.post("/api/v1/couples/invites", json={}).json()["code"]
        self.actor = self.b
        self.assertEqual(self.client.post("/api/v1/couples/invites/revoke", json={"code": code}).status_code, 403)
        self.actor = self.a
        self.assertEqual(self.client.post("/api/v1/couples/invites/revoke", json={"code": code}).status_code, 204)
        self.actor = self.b
        self.assertEqual(self.client.post("/api/v1/couples/invites/accept", json={"code": code}).status_code, 400)

    def test_decision_flow_a_and_b_fixed_proposal_ownership(self):
        couple = self._link()
        self.actor = self.a
        created = self.client.post("/api/v1/decisions", json={"couple_id": couple["couple_id"], "title": "今晚吃什么"})
        self.assertEqual(created.status_code, 201, created.text)
        case_id = created.json()["case_id"]
        self.assertEqual(created.json()["option_a"], None)
        self.assertEqual(created.json()["invitation_status"], "pending")
        self.assertEqual(self.client.patch(f"/api/v1/decisions/{case_id}/proposal", json={"option": "火锅", "reason": "想吃辣"}).status_code, 409)
        self.actor = self.b
        accepted = self.client.post(f"/api/v1/decisions/{case_id}/invitation/respond", json={"action":"accept"})
        self.assertEqual(accepted.status_code, 200, accepted.text)
        self.actor = self.a
        a = self.client.patch(f"/api/v1/decisions/{case_id}/proposal", json={"option": "火锅", "reason": "想吃辣"})
        self.assertEqual(a.status_code, 200, a.text)
        self.assertEqual(a.json()["side"], "A")
        self.assertEqual(a.json()["decision"]["option_a"], "火锅")
        self.assertIsNone(a.json()["decision"]["option_b"])
        self.actor = self.b
        before = self.client.get(f"/api/v1/decisions/{case_id}")
        self.assertEqual(before.status_code, 200, before.text)
        self.assertIsNone(before.json()["option_a"])
        self.assertIsNone(before.json()["reason_a"])
        self.assertTrue(before.json()["partner_proposal_submitted"])
        self.assertFalse(before.json()["my_proposal_submitted"])
        b = self.client.patch(f"/api/v1/decisions/{case_id}/proposal", json={"option": "烧烤", "reason": "想吃烤肉"})
        self.assertEqual(b.status_code, 200, b.text)
        self.assertEqual(b.json()["side"], "B")
        self.assertEqual(b.json()["decision"]["option_a"], "火锅")
        self.assertEqual(b.json()["decision"]["option_b"], "烧烤")
        self.assertEqual(self.client.get(f"/api/v1/decisions/{case_id}").json()["reason_a"], "想吃辣")
        with Session(self.engine) as db:
            self.assertEqual(db.query(Decision).count(), 1)

    def test_stranger_can_neither_create_read_nor_update(self):
        couple = self._link()
        self.actor = self.a
        case_id = self.client.post("/api/v1/decisions", json={"couple_id": couple["couple_id"], "title": "去哪"}).json()["case_id"]
        self.actor = self.outsider
        self.assertEqual(self.client.post("/api/v1/decisions", json={"couple_id": couple["couple_id"], "title": "非法"}).status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/decisions/{case_id}").status_code, 404)
        self.assertEqual(self.client.patch(f"/api/v1/decisions/{case_id}/proposal", json={"option": "无权修改"}).status_code, 404)

    def test_client_supplied_actor_is_rejected(self):
        code = self.client.post("/api/v1/couples/invites", json={"ttl_minutes":30, "actor_user_id": str(self.outsider)})
        self.assertEqual(code.status_code, 422, code.text)
        couple = self._link()
        response = self.client.post("/api/v1/decisions", json={"couple_id": couple["couple_id"], "title": "诱导", "created_by": str(self.outsider)})
        self.assertEqual(response.status_code, 422, response.text)

    def test_proposal_locked_after_recommendation_and_invalid_payload_rejected(self):
        couple = self._link()
        case_id = self.client.post("/api/v1/decisions", json={"couple_id": couple["couple_id"], "title": "玩什么"}).json()["case_id"]
        self.assertEqual(self.client.patch(f"/api/v1/decisions/{case_id}/proposal", json={"option": " "}).status_code, 409)
        with Session(self.engine) as db:
            d = db.get(Decision, UUID(case_id))
            d.status = "recommended"
            db.commit()
        self.assertEqual(self.client.patch(f"/api/v1/decisions/{case_id}/proposal", json={"option": "新方案"}).status_code, 409)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(Decision, UUID(case_id)).option_b)

    def test_db_requires_explicit_configuration(self):
        del app.dependency_overrides[get_db]
        _session_factory.cache_clear()
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(self.client.get("/api/v1/couples/me").status_code, 503)
        _session_factory.cache_clear()


if __name__ == "__main__":
    unittest.main()
