"""Isolated HTTP race regression for concurrent V1 -> V2 revisions."""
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
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.database import get_db
from app.main import app
from app.models import (
    AuthSession, Base, CompromiseRecord, Couple, CurrentCoupleMembership, Decision, OutcomeReview,
    OutcomeReviewArchive, OutcomeRevision, User,
)
from app.services import outcome_revisions as revision_service


class TestConcurrentOutcomeRevision(unittest.TestCase):
    def setUp(self):
        self.original_overrides = dict(app.dependency_overrides)
        self.tmp = tempfile.TemporaryDirectory(prefix="btwn_revision_race_")
        dbfile = Path(self.tmp.name) / "revision_race.sqlite3"
        self.engine = create_engine(
            f"sqlite+pysqlite:///{dbfile.as_posix()}",
            connect_args={"check_same_thread": False, "timeout": 5},
            pool_pre_ping=True,
        )

        @event.listens_for(self.engine, "connect")
        def sqlite_settings(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA busy_timeout=5000")

        Base.metadata.create_all(self.engine)
        self.factory = sessionmaker(bind=self.engine, autoflush=False, expire_on_commit=False)
        self.tokens = {side: secrets.token_urlsafe(32) for side in ("A", "B")}
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        with self.factory.begin() as db:
            a, b = User(user_name="revision A"), User(user_name="revision B")
            db.add_all((a, b))
            db.flush()
            a.is_couple_linked = True
            b.is_couple_linked = True
            couple = Couple(partner_a_id=a.user_id, partner_b_id=b.user_id, status="active")
            db.add(couple)
            db.flush()
            db.add_all([
                CurrentCoupleMembership(user_id=a.user_id, couple_id=couple.couple_id, side="A", created_at=now),
                CurrentCoupleMembership(user_id=b.user_id, couple_id=couple.couple_id, side="B", created_at=now),
            ])
            decision = Decision(
                couple_id=couple.couple_id, created_by=a.user_id,
                title="测试修订并发", option_a="去公园", reason_a="散步",
                option_b="看电影", reason_b="休息", status="created",
                invitation_status="accepted", outcome_submitted=False,
            )
            db.add(decision)
            db.flush()
            self.case_id = decision.case_id
            for side, user in (("A", a), ("B", b)):
                db.add(AuthSession(
                    user_id=user.user_id,
                    token_hash=sha256(self.tokens[side].encode("ascii")).hexdigest(),
                    created_at=now, expires_at=now + timedelta(hours=2), revoked_at=None,
                ))

        def isolated_db():
            with self.factory() as db:
                yield db

        app.dependency_overrides[get_db] = isolated_db
        self.auth_patch = patch("app.dependencies._session_factory", return_value=self.factory)
        self.auth_patch.start()
        self.url = f"/api/v1/decisions/{self.case_id}/outcome"

    def tearDown(self):
        self.auth_patch.stop()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.original_overrides)
        self.engine.dispose()
        self.tmp.cleanup()

    def post(self, suffix, payload, side):
        with TestClient(app, raise_server_exceptions=False) as client:
            return client.post(
                self.url + suffix, json=payload,
                headers={"Authorization": f"Bearer {self.tokens[side]}"},
            )

    def test_simultaneous_v1_revisions_only_one_wins(self):
        initial = [
            ("", {"final_choice": "option_a"}, "A", 201),
            ("/confirmation", {"confirmation": "confirmed"}, "A", 201),
            ("/feedback", {"satisfaction_score": 2}, "A", 201),
            ("/confirmation", {"confirmation": "disputed"}, "B", 201),
            ("/feedback", {"satisfaction_score": 5}, "B", 201),
        ]
        for suffix, payload, side, expected in initial:
            response = self.post(suffix, payload, side)
            self.assertEqual(response.status_code, expected, response.text)

        barrier = threading.Barrier(2, timeout=8)
        arrivals = []
        guard = threading.Lock()
        import re

        def synchronized_pre_lock(_conn, _cursor, statement, _parameters, _context, _executemany):
            if re.fullmatch(r"\s*BEGIN\s+IMMEDIATE\s*;?\s*", statement, re.IGNORECASE):
                with guard:
                    arrivals.append(threading.current_thread().name)
                barrier.wait()

        payloads = [
            {"expected_revision": 1, "final_choice": "option_b", "reason": "更正为方案 B"},
            {"expected_revision": 1, "final_choice": "other", "other_detail": "折中方案", "reason": "更正为折中方案"},
        ]

        def concurrent_post(payload):
            try:
                response = self.post("/revision", payload, "A")
                return response.status_code, response.text[:200]
            except BaseException as exc:
                return "EXCEPTION", f"{type(exc).__name__}: {exc}"

        event.listen(self.engine, "before_cursor_execute", synchronized_pre_lock)
        try:
            with ThreadPoolExecutor(max_workers=2, thread_name_prefix="btwn-revision") as pool:
                futures = [pool.submit(concurrent_post, payload) for payload in payloads]
                results = [future.result(timeout=20) for future in futures]
        finally:
            event.remove(self.engine, "before_cursor_execute", synchronized_pre_lock)

        with self.factory() as db:
            decision = db.get(Decision, self.case_id)
            revisions = db.query(OutcomeRevision).filter_by(case_id=self.case_id).all()
            archives = db.query(OutcomeReviewArchive).filter_by(case_id=self.case_id).all()
            active = db.query(OutcomeReview).filter_by(case_id=self.case_id).all()
            bank_count = db.query(CompromiseRecord).count()
            print("\nRevision HTTP race:", results)
            print("Arrivals:", len(arrivals), "revision:", decision.outcome_revision,
                  "history:", len(revisions), "archives:", len(archives),
                  "bank:", bank_count)
            self.assertEqual(len(arrivals), 2, "Both requests must reach G01 pre-lock sync point")
            self.assertEqual(sorted(code for code, _ in results if isinstance(code, int)),
                             [200, 409], "Expected one successful revision and one HTTP 409")
            self.assertEqual(decision.outcome_revision, 2)
            self.assertIn(decision.final_choice, {"option_b", "other"})
            self.assertEqual(len(revisions), 1)
            self.assertEqual(revisions[0].revision, 2)
            self.assertEqual(len(archives), 2)
            self.assertTrue(all(row.revision == 1 for row in archives))
            self.assertEqual(len(active), 2)
            self.assertTrue(all(row.confirmation is None and row.feedback_at is None for row in active))
            self.assertEqual(bank_count, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
