"""BTWN Step 6.80.47 -- permanent regression for atomic concurrent HTTP writes.

Place this file in backend/tests/test_http_concurrency_atomic.py.
The previously diagnosed races passed with the 6.80.45 CAS fix and
the complete existing 213-test suite passed after that fix.

Run this module on its own before running full unittest discovery.

This invokes real FastAPI endpoints + real bearer-token authentication against a
fresh *temporary* file-backed SQLite database. Each HTTP request obtains its
own SQLAlchemy session/connection, unlike in-memory StaticPool simulations.

A two-party Barrier at the API pre-lock boundary lets both requests compete
for BEGIN IMMEDIATE; the database serializes writes before state checks. The tests
assert exactly one HTTP 201 and one HTTP 409, and a single durable result.
Do not weaken the assertions if a race is reintroduced; investigate instead.

No running FastAPI server, WeChat account, .env, development SQLite database,
production database, or actual saved recommendation is accessed.
"""

import secrets
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import sessionmaker

from app.database import get_db
from app.main import app
from app.models import AuthSession, Base, CompromiseRecord, Couple, CurrentCoupleMembership, Decision, OutcomeReview, User


class TestHttpConcurrentWrites(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="btwn_concurrency_")
        dbfile = Path(self.tmp.name) / "probe.sqlite3"
        self.engine = create_engine(
            f"sqlite+pysqlite:///{dbfile.as_posix()}",
            connect_args={"check_same_thread": False, "timeout": 5},
            pool_pre_ping=True,
        )

        @event.listens_for(self.engine, "connect")
        def sqlite_settings(connection, _):
            cursor = connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.execute("PRAGMA busy_timeout=5000")
            finally:
                cursor.close()

        Base.metadata.create_all(self.engine)
        self.factory = sessionmaker(bind=self.engine, autoflush=False, expire_on_commit=False)
        self.tokens = {side: secrets.token_urlsafe(32) for side in ("A", "B")}
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        with self.factory.begin() as db:
            a, b = User(user_name="probe A"), User(user_name="probe B")
            db.add_all((a, b))
            db.flush()
            a.is_couple_linked = True
            b.is_couple_linked = True
            couple = Couple(partner_a_id=a.user_id, partner_b_id=b.user_id, status="active")
            db.add(couple)
            db.flush()
            self.couple_id = couple.couple_id
            db.add_all([
                CurrentCoupleMembership(user_id=a.user_id, couple_id=couple.couple_id, side="A", created_at=now),
                CurrentCoupleMembership(user_id=b.user_id, couple_id=couple.couple_id, side="B", created_at=now),
            ])
            case = Decision(
                couple_id=couple.couple_id, created_by=a.user_id,
                title="并发测试：周末活动", description="普通日常选择，没有安全风险",
                option_a="去公园散步", reason_a="喜欢户外活动",
                option_b="在家看电影", reason_b="想休息一下",
                status="created", invitation_status="accepted", outcome_submitted=False,
            )
            db.add(case)
            db.flush()
            self.case_id = case.case_id
            for side, user in (("A", a), ("B", b)):
                db.add(AuthSession(
                    user_id=user.user_id,
                    token_hash=sha256(self.tokens[side].encode("ascii")).hexdigest(),
                    created_at=now, expires_at=now + timedelta(hours=2), revoked_at=None,
                ))

        self.original_overrides = dict(app.dependency_overrides)

        def isolated_db():
            with self.factory() as db:
                yield db

        app.dependency_overrides[get_db] = isolated_db
        self.auth_patch = patch("app.dependencies._session_factory", return_value=self.factory)
        self.auth_patch.start()

    def tearDown(self):
        self.auth_patch.stop()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.original_overrides)
        self.engine.dispose()
        self.tmp.cleanup()

    def headers(self, side):
        return {"Authorization": f"Bearer {self.tokens[side]}"}

    def race(self, *, path, payloads, critical_module, critical_name):
        """Synchronize both requests immediately before the G01 writer lock."""
        from importlib import import_module
        module = import_module(critical_module)
        real_fn = getattr(module, critical_name)
        barrier = threading.Barrier(2, timeout=8)
        encountered = []
        guard = threading.Lock()

        def synchronized(*args, **kwargs):
            with guard:
                encountered.append(threading.current_thread().name)
            barrier.wait()
            return real_fn(*args, **kwargs)

        def do_post(side):
            # Separate client and database session per parallel HTTP request.
            # Avoid raise_server_exceptions so SQL error/500 is visible in test.
            try:
                with TestClient(app, raise_server_exceptions=False) as client:
                    r = client.post(path, json=payloads.get(side), headers=self.headers(side))
                    return side, r.status_code, r.text[:350]
            except BaseException as exc:
                return side, "EXCEPTION", f"{type(exc).__name__}: {exc}"

        with patch.object(module, critical_name, synchronized):
            with ThreadPoolExecutor(max_workers=2, thread_name_prefix="btwn") as pool:
                f_a = pool.submit(do_post, "A")
                f_b = pool.submit(do_post, "B")
                results = (f_a.result(timeout=20), f_b.result(timeout=20))

        print("\n  Concurrent HTTP results:", results)
        print("  Requests at synchronized pre-lock boundary:", len(encountered))
        with self.factory() as diagnostic_db:
            state = diagnostic_db.get(Decision, self.case_id)
            print("  Persisted state:", {
                "status": state.status,
                "recommendation_strategy": state.recommendation_strategy,
                "outcome_submitted": state.outcome_submitted,
                "final_choice": state.final_choice,
            })
        self.assertEqual(len(encountered), 2, "未证明两条请求在业务关键点重叠")
        statuses = sorted(r[1] for r in results if isinstance(r[1], int))
        self.assertEqual(
            statuses, [201, 409],
            "并发写入应恰好一次成功(201)、一次冲突(409)；"
            "出现两个201、500或异常表示可能存在竞态/数据库锁问题。详见上面输出。",
        )
        return results

    def assert_no_reviews_or_bank(self):
        with self.factory() as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(OutcomeReview)), 0)
            self.assertEqual(db.scalar(select(func.count()).select_from(CompromiseRecord)), 0)

    def test_simultaneous_recommendations_only_one_wins(self):
        self.race(
            path=f"/api/v1/decisions/{self.case_id}/recommendation",
            payloads={"A": None, "B": None},
            critical_module="app.api.recommendations",
            critical_name="lock_g01_sqlite_transaction",
        )
        with self.factory() as db:
            case = db.get(Decision, self.case_id)
            self.assertEqual(case.status, "recommended")
            self.assertTrue(case.recommendation)
            saved_text = case.recommendation
        with TestClient(app) as client:
            for side in ("A", "B"):
                r = client.get(
                    f"/api/v1/decisions/{self.case_id}/recommendation",
                    headers=self.headers(side),
                )
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json()["recommendation"], saved_text)
        self.assert_no_reviews_or_bank()

    def test_simultaneous_outcomes_only_one_wins(self):
        # Independent clean case in 'recommended' state. Recommendation text
        # itself is not generated here; this test measures outcome-write races.
        with self.factory.begin() as db:
            case = db.get(Decision, self.case_id)
            case.status = "recommended"
            case.recommendation = "建议双方讨论自己的选择"
            case.recommendation_reason = "测试用已保存建议"
            case.recommendation_strategy = "keyword_weighted_random"
            case.recommendation_rule_version = "probe"
            case.recommendation_category = "general"
        self.race(
            path=f"/api/v1/decisions/{self.case_id}/outcome",
            payloads={"A": {"final_choice": "option_a"},
                      "B": {"final_choice": "option_b"}},
            critical_module="app.api.outcomes",
            critical_name="lock_g01_sqlite_transaction",
        )
        with self.factory() as db:
            case = db.get(Decision, self.case_id)
            self.assertEqual(case.status, "completed")
            self.assertTrue(case.outcome_submitted)
            self.assertIn(case.final_choice, {"option_a", "option_b"})
            winner_choice = case.final_choice
        with TestClient(app) as client:
            for side in ("A", "B"):
                r = client.get(
                    f"/api/v1/decisions/{self.case_id}/outcome",
                    headers=self.headers(side),
                )
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json()["final_choice"], winner_choice)
                self.assertFalse(r.json()["mutually_confirmed"])
        self.assert_no_reviews_or_bank()


if __name__ == "__main__":
    unittest.main(verbosity=2)
