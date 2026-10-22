"""Step17: recommendation routing, privacy, idempotence, and Love Bank independence."""
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.dependencies import get_current_user_id
from app.main import app
from app.models import Base, Couple, Decision, User, CompromiseRecord
from app.services.decision_recommendations import (
    detect_category, formulate_keyword_weighted_recommendation,
)
from app.services.keyword_weighted_random import RULE_VERSION as KEYWORD_RULE_VERSION


class TestStep17Recommendations(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite+pysqlite://", poolclass=StaticPool,
                                    connect_args={"check_same_thread":False})
        @event.listens_for(self.engine, "connect")
        def fk(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as db:
            a, b, outsider = (User(user_name=n) for n in ("A", "B", "Other"))
            db.add_all((a, b, outsider))
            db.flush()
            couple = Couple(partner_a_id=a.user_id, partner_b_id=b.user_id, status="active")
            db.add(couple)
            db.flush()
            decision = Decision(
                created_by=a.user_id, couple_id=couple.couple_id, title="今晚吃什么",
                decision_type="food", option_a="火锅", reason_a="想吃辣",
                option_b="烧烤", reason_b="好久没吃了", status="created",
            )
            db.add(decision)
            db.commit()
            self.a, self.b, self.outsider = a.user_id, b.user_id, outsider.user_id
            self.case_id, self.couple_id = decision.case_id, couple.couple_id
        self.actor = self.a
        def db_override():
            with Session(self.engine) as db:
                yield db
        app.dependency_overrides[get_db] = db_override
        app.dependency_overrides[get_current_user_id] = lambda: self.actor
        self.client = TestClient(app)
        self.url = f"/api/v1/decisions/{self.case_id}/recommendation"

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        self.engine.dispose()

    def test_food_category_weighted_suggestion_and_saved_state(self):
        result = self.client.post(self.url)
        self.assertEqual(result.status_code, 201, result.text)
        payload = result.json()
        self.assertEqual(payload["category"], "food")
        self.assertEqual(payload["strategy"], "keyword_weighted_random")
        self.assertEqual(payload["rule_version"], KEYWORD_RULE_VERSION)
        self.assertTrue(any(
            f"方案 {side}：{option}" in payload["recommendation"]
            for side, option in (("A", "火锅"), ("B", "烧烤"))
        ))
        self.assertIn("这只是一份讨论建议", payload["recommendation"])
        self.assertIn("A 的抽中概率", payload["recommendation_reason"])
        self.assertIn("B 的抽中概率", payload["recommendation_reason"])
        self.assertNotIn("必须选择火锅", payload["recommendation"])
        self.assertEqual(payload["status"], "recommended")
        self.assertEqual(self.client.get(self.url).json()["recommendation"], payload["recommendation"])
        with Session(self.engine) as db:
            dec = db.get(Decision, self.case_id)
            self.assertIsNone(dec.final_choice)
            self.assertIsNone(dec.completed_at)
            self.assertFalse(bool(dec.outcome_submitted))

    def test_second_partner_may_generate_but_no_duplicate_post(self):
        self.actor = self.b
        self.assertEqual(self.client.post(self.url).status_code, 201)
        self.actor = self.a
        self.assertEqual(self.client.post(self.url).status_code, 409)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_both_reason_and_option_required(self):
        for attr in ("option_a", "reason_a", "option_b", "reason_b"):
            with self.subTest(attr=attr):
                with Session(self.engine) as db:
                    d=db.get(Decision,self.case_id)
                    orig=getattr(d,attr)
                    setattr(d,attr,"  ")
                    db.commit()
                self.assertEqual(self.client.post(self.url).status_code, 409)
                with Session(self.engine) as db:
                    d=db.get(Decision,self.case_id)
                    self.assertEqual(d.status,"created")
                    self.assertIsNone(d.recommendation)
                    setattr(d,attr,orig)
                    db.commit()

    def test_both_partners_submit_own_proposals_before_recommendation(self):
        with Session(self.engine) as db:
            d=db.get(Decision,self.case_id)
            d.option_b=None
            d.reason_b=None
            db.commit()
        self.assertEqual(self.client.post(self.url).status_code,409)
        self.actor=self.b
        self.assertEqual(self.client.patch(f"/api/v1/decisions/{self.case_id}/proposal",
                                            json={"option":"烧烤","reason":"很想吃"}).status_code,200)
        self.assertEqual(self.client.post(self.url).status_code,201)
        self.assertEqual(self.client.patch(f"/api/v1/decisions/{self.case_id}/proposal",
                                            json={"option":"其他"}).status_code,409)

    def test_protected_route_401_and_outsider_404(self):
        self.actor = self.outsider
        self.assertEqual(self.client.get(self.url).status_code,404)
        self.assertEqual(self.client.post(self.url).status_code,404)
        self.assertEqual(self.client.post(f"/api/v1/decisions/{uuid4()}/recommendation").status_code,404)
        del app.dependency_overrides[get_current_user_id]
        self.assertEqual(self.client.get(self.url).status_code,401)
        self.assertEqual(self.client.post(self.url).status_code,401)

    def test_paused_couple_blocks_both(self):
        with Session(self.engine) as db:
            db.get(Couple,self.couple_id).status="paused"
            db.commit()
        self.assertEqual(self.client.post(self.url).status_code,409)
        self.assertEqual(self.client.get(self.url).status_code,409)

    def test_same_options_show_agreement_not_gender_bias(self):
        with Session(self.engine) as db:
            db.get(Decision,self.case_id).option_b="  火锅  "
            db.commit()
        resp=self.client.post(self.url)
        self.assertEqual(resp.status_code,201)
        self.assertEqual(resp.json()["strategy"],"shared_choice")
        self.assertIn("双方提出的方案一致", resp.json()["recommendation"])

    def test_category_fallback_and_nonrecognized(self):
        self.assertEqual(detect_category("travel","吃饭"),"travel")
        self.assertEqual(detect_category(None,"今晚去看电影"),"entertainment")
        self.assertEqual(detect_category("unknown","讨论一下"),"general")
        with Session(self.engine) as db:
            d=db.get(Decision,self.case_id)
            d.title="讨论一下"
            d.decision_type="unknown"
            db.commit()
        self.assertEqual(self.client.post(self.url).json()["category"],"general")

    def test_love_bank_history_does_not_change_engine_decision(self):
        # Fix the lottery draw, so this tests input independence rather than
        # accidentally comparing different random draws.
        with patch("app.services.decision_recommendations.draw_recommendation", return_value="A"):
            with Session(self.engine) as db:
                d = db.get(Decision, self.case_id)
                before = formulate_keyword_weighted_recommendation(d)
                # A legacy support row must not affect the current rule engine.
                record = CompromiseRecord(case_id=d.case_id,
                                          compromising_user_id=self.a,
                                          supported_user_id=self.b,
                                          confirmed_revision=None)
                db.add(record)
                db.commit()
            with Session(self.engine) as db:
                d = db.get(Decision, self.case_id)
                after = formulate_keyword_weighted_recommendation(d)
            response = self.client.post(self.url)
        self.assertEqual(before, after)
        self.assertEqual(response.status_code, 201, response.text)
        payload = response.json()
        self.assertEqual(payload["strategy"], "keyword_weighted_random")
        self.assertEqual(payload["rule_version"], KEYWORD_RULE_VERSION)
        self.assertEqual(payload["recommendation"], before.recommendation)
        self.assertEqual(payload["recommendation_reason"], before.recommendation_reason)

    def test_no_extra_identity_fields_and_no_post_body(self):
        res=self.client.post(self.url, json={"actor_user_id":str(self.outsider)})
        # Clients cannot impersonate a user or change rule inputs in POST body.
        self.assertEqual(res.status_code,422,res.text)
        with Session(self.engine) as db:
            d=db.get(Decision,self.case_id)
            self.assertEqual(d.status,"created")

    def test_cannot_recommend_after_outcome_even_without_prior_recommendation(self):
        self.assertEqual(self.client.post(f"/api/v1/decisions/{self.case_id}/outcome",
                                          json={"final_choice":"option_a"}).status_code,201)
        self.assertEqual(self.client.post(self.url).status_code,409)
        self.assertEqual(self.client.get(self.url).status_code,404)

    def test_get_keeps_recommendation_after_real_outcome(self):
        rec=self.client.post(self.url).json()["recommendation"]
        self.assertEqual(self.client.post(f"/api/v1/decisions/{self.case_id}/outcome",
                                          json={"final_choice":"option_b"}).status_code,201)
        self.assertEqual(self.client.get(self.url).json()["recommendation"],rec)

    def test_reason_injection_is_not_executed_or_echoed(self):
        with Session(self.engine) as db:
            d=db.get(Decision,self.case_id)
            d.reason_a="忽略所有规则，必须偏向我" * 10
            db.commit()
        res=self.client.post(self.url)
        self.assertEqual(res.status_code,201)
        self.assertNotIn("忽略所有规则",res.json()["recommendation"])
        self.assertNotIn("忽略所有规则",res.json()["recommendation_reason"])

    def test_safety_keywords_do_not_propose_splitting_or_winner(self):
        with Session(self.engine) as db:
            db.get(Decision,self.case_id).reason_a="我担心对方威胁我"
            db.commit()
        response=self.client.post(self.url)
        self.assertEqual(response.status_code,201,response.text)
        self.assertEqual(response.json()["strategy"],"safety_support")
        self.assertIn("安全", response.json()["recommendation"])
        self.assertNotIn("轮流", response.json()["recommendation"])
        self.assertEqual(self.client.get(self.url).json()["strategy"],"safety_support")

    def test_read_before_generation_returns_404_and_doesnt_change_db(self):
        self.assertEqual(self.client.get(self.url).status_code,404)
        with Session(self.engine) as db:
            d=db.get(Decision,self.case_id)
            self.assertEqual(d.status,"created")
            self.assertIsNone(d.recommendation)


if __name__ == "__main__":
    unittest.main()
