"""Step 16: read-only insights/history, privacy, threshold and time-window tests."""
from datetime import timedelta
import unittest
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.dependencies import get_current_user_id
from app.main import app
from app.models import Base, CompromiseRecord, Couple, Decision, OutcomeReview, User
from app.services.love_bank import _now


class TestStep16Insights(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite://", poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )

        @event.listens_for(self.engine, "connect")
        def enable_fk(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)
        with Session(self.engine) as db:
            users = [User(user_name=n) for n in ("A", "B", "Other")]
            db.add_all(users)
            db.flush()
            couple = Couple(partner_a_id=users[0].user_id, partner_b_id=users[1].user_id, status="active")
            db.add(couple)
            db.commit()
            self.a, self.b, self.other = [u.user_id for u in users]
            self.couple = couple.couple_id
        self.actor = self.a

        def fake_db():
            with Session(self.engine) as db:
                yield db
        app.dependency_overrides[get_db] = fake_db
        app.dependency_overrides[get_current_user_id] = lambda: self.actor
        self.client = TestClient(app)
        self.base = f"/api/v1/couples/{self.couple}/love-bank"

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        self.engine.dispose()

    def seed_event(self, *, supporter="A", age_days=0, confirmed=True, legacy=False,
                   wrong_direction=False, revision_mismatch=False, at=None):
        """Simulate existing mutually confirmed support without calling live WeChat auth."""
        with Session(self.engine) as db:
            choice = "option_b" if supporter == "A" else "option_a"
            d = Decision(created_by=self.a, couple_id=self.couple, title="测试决策",
                         option_a="火锅", option_b="烧烤", outcome_submitted=True,
                         final_choice=choice, outcome_revision=2 if revision_mismatch else 1,
                         status="completed", recommendation="无关的推荐结果")
            db.add(d)
            db.flush()
            if confirmed:
                db.add_all([
                    OutcomeReview(case_id=d.case_id, user_id=self.a, confirmation="confirmed", satisfaction_score=2),
                    OutcomeReview(case_id=d.case_id, user_id=self.b, confirmation="confirmed", satisfaction_score=5),
                ])
            else:
                db.add_all([
                    OutcomeReview(case_id=d.case_id, user_id=self.a, confirmation="confirmed"),
                    OutcomeReview(case_id=d.case_id, user_id=self.b, confirmation="disputed"),
                ])
            supporter_id = self.a if supporter == "A" else self.b
            supported_id = self.b if supporter == "A" else self.a
            if wrong_direction:
                supporter_id, supported_id = supported_id, supporter_id
            record = CompromiseRecord(
                case_id=d.case_id,
                compromising_user_id=supporter_id,
                supported_user_id=supported_id,
                confirmed_revision=None if legacy else 1,
                created_at=at or (_now() - timedelta(days=age_days, minutes=1)),
            )
            db.add(record)
            db.commit()
            return d.case_id

    def insights(self, query=""):
        return self.client.get(self.base + "/insights" + query)

    def history(self, query=""):
        return self.client.get(self.base + "/history" + query)

    def test_empty_insights_and_history(self):
        i = self.insights()
        self.assertEqual(i.status_code, 200, i.text)
        self.assertEqual(i.json()["window_verified_decisions"], 0)
        self.assertIsNone(i.json()["insight_text"])
        h = self.history()
        self.assertEqual(h.status_code, 200)
        self.assertEqual(h.json()["items"], [])

    def test_30_day_window_and_90_day_window(self):
        self.seed_event(supporter="A", age_days=3)
        self.seed_event(supporter="B", age_days=40)
        self.seed_event(supporter="A", age_days=88)
        x = self.insights().json()
        self.assertEqual(x["window_verified_decisions"], 1)
        self.assertEqual((x["window_partner_a_supported_b"],x["window_partner_b_supported_a"]),(1,0))
        y = self.insights("?days=90").json()
        self.assertEqual(y["window_verified_decisions"],3)
        self.assertEqual((y["window_partner_a_supported_b"],y["window_partner_b_supported_a"]),(2,1))
        # Existing all-time summary remains unchanged.
        self.assertEqual(self.client.get(self.base).json()["verified_decisions"],3)

    def test_history_order_limit_and_no_private_ratings(self):
        older = self.seed_event(supporter="A", age_days=4)
        newer = self.seed_event(supporter="B", age_days=1)
        data = self.history("?limit=1").json()
        self.assertEqual(data["total_verified"],2)
        self.assertEqual(len(data["items"]),1)
        self.assertEqual(data["items"][0]["case_id"],str(newer))
        self.assertEqual(data["items"][0]["supporter"],"B")
        self.assertEqual(data["items"][0]["supported_partner"],"A")
        self.assertNotEqual(str(older),data["items"][0]["case_id"])
        raw = self.history().text + self.insights().text
        for private in ("satisfaction_score", "would_repeat", "reason_a", "recommendation"):
            self.assertNotIn(private,raw)

    def test_gentle_insight_five_and_personalized_for_each_person(self):
        for days in (5,4,3,2,1):
            self.seed_event(supporter="A",age_days=days)
        sender = self.insights().json()
        self.assertEqual(sender["latest_supporter"],"A")
        self.assertEqual(sender["latest_consecutive_support_count"],5)
        self.assertEqual(sender["insight_level"],"gentle")
        self.assertIn("你支持了对方",sender["insight_text"])
        self.actor = self.b
        recipient = self.insights().json()
        self.assertEqual(recipient["insight_level"],"gentle")
        self.assertIn("对方支持了你",recipient["insight_text"])

    def test_eight_gives_continued_insight_and_can_turn_messages_off(self):
        for days in range(1,9):
            self.seed_event(supporter="B",age_days=days)
        result=self.insights().json()
        self.assertEqual(result["insight_level"],"continued")
        self.assertIn("8 次",result["insight_text"])
        hidden=self.insights("?include_message=false").json()
        self.assertIsNone(hidden["insight_text"])
        self.assertIsNone(hidden["insight_level"])
        self.assertEqual(hidden["window_verified_decisions"],8)

    def test_streak_broken_by_other_supporter(self):
        for days in (9,8,7,6,5):
            self.seed_event(supporter="A",age_days=days)
        self.seed_event(supporter="B",age_days=1)
        result = self.insights().json()
        self.assertEqual(result["latest_supporter"],"B")
        self.assertEqual(result["latest_consecutive_support_count"],1)
        self.assertIsNone(result["insight_text"])

    def test_outdated_streak_is_not_presented_as_recent(self):
        for days in range(40,46):
            self.seed_event(supporter="A",age_days=days)
        result=self.insights().json()
        self.assertEqual(result["window_verified_decisions"],0)
        self.assertIsNone(result["insight_text"])
        self.assertEqual(result["latest_consecutive_support_count"],0)
        self.assertEqual(self.client.get(self.base).json()["verified_decisions"],6)

    def test_unverified_legacy_wrong_direction_and_outdated_revision_excluded(self):
        self.seed_event(supporter="A",legacy=True)
        self.seed_event(supporter="A",confirmed=False)
        self.seed_event(supporter="A",wrong_direction=True)
        self.seed_event(supporter="A",revision_mismatch=True)
        self.assertEqual(self.insights().json()["window_verified_decisions"],0)
        self.assertEqual(self.history().json()["total_verified"],0)

    def test_privacy_and_paused_relationship(self):
        self.seed_event(supporter="A")
        self.actor=self.other
        for call in (self.insights,self.history):
            self.assertEqual(call().status_code,404)
        del app.dependency_overrides[get_current_user_id]
        for call in (self.insights,self.history):
            self.assertEqual(call().status_code,401)
        app.dependency_overrides[get_current_user_id]=lambda: self.a
        with Session(self.engine) as db:
            db.get(Couple,self.couple).status="paused"
            db.commit()
        for call in (self.insights,self.history):
            self.assertEqual(call().status_code,409)

    def test_invalid_query_parameters(self):
        for path in (self.base+"/insights?days=6",self.base+"/insights?days=91",
                     self.base+"/history?limit=0",self.base+"/history?limit=21"):
            self.assertEqual(self.client.get(path).status_code,422)

    def test_read_only_requests_do_not_write_or_change_recommendation(self):
        cid=self.seed_event(supporter="A")
        with Session(self.engine) as db:
            count_before=db.query(CompromiseRecord).count()
            recommendation_before=db.get(Decision,cid).recommendation
        for _ in range(3):
            self.insights(); self.history(); self.client.get(self.base)
        with Session(self.engine) as db:
            self.assertEqual(db.query(CompromiseRecord).count(),count_before)
            self.assertEqual(db.get(Decision,cid).recommendation,recommendation_before)


if __name__ == "__main__":
    unittest.main()
