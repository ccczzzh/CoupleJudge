"""Step 28C: concurrent confirmation HTTP regression.

Uses synthetic users and a newly created temporary SQLite database.
Never connects to the live server or original test database.
"""

import sys
import threading
import unittest

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from app.models import Decision, OutcomeReview, CompromiseRecord
from app.services import outcome_reviews as review_service

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_http_concurrency_revision import TestConcurrentOutcomeRevision


class TestStep28CConfirmationRace(unittest.TestCase):

    def setUp(self):
        self.fixture = TestConcurrentOutcomeRevision(
            "test_simultaneous_v1_revisions_only_one_wins"
        )
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)

        response = self.fixture.post(
            "",
            {"final_choice": "option_a"},
            "A"
        )
        self.assertEqual(response.status_code, 201, response.text)

    def run_race(self, existing_review):
        if existing_review:
            response = self.fixture.post(
                "/feedback",
                {
                    "satisfaction_score": 3,
                    "would_repeat": "maybe",
                    "resolved": True
                },
                "A"
            )
            self.assertEqual(response.status_code, 201, response.text)

        barrier = threading.Barrier(2, timeout=8)
        lock = threading.Lock()
        arrivals = []
        import re
        from sqlalchemy import event

        def synchronized_pre_lock(_conn, _cursor, statement, _parameters, _context, _executemany):
            if re.fullmatch(r"\s*BEGIN\s+IMMEDIATE\s*;?\s*", statement, re.IGNORECASE):
                with lock:
                    arrivals.append(threading.current_thread().name)
                barrier.wait()

        def submit(value):
            try:
                response = self.fixture.post(
                    "/confirmation",
                    {"confirmation": value},
                    "A"
                )
                return value, response.status_code, response.text[:150]
            except BaseException as exc:
                return (
                    value,
                    "EXCEPTION",
                    f"{type(exc).__name__}: {exc}"
                )

        event.listen(self.fixture.engine, "before_cursor_execute", synchronized_pre_lock)
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                f1 = pool.submit(submit, "confirmed")
                f2 = pool.submit(submit, "disputed")
                results = [
                    f1.result(timeout=20),
                    f2.result(timeout=20)
                ]
        finally:
            event.remove(self.fixture.engine, "before_cursor_execute", synchronized_pre_lock)

        with self.fixture.factory() as db:
            rows = db.query(OutcomeReview).filter(
                OutcomeReview.case_id == self.fixture.case_id
            ).all()

            decision = db.get(Decision, self.fixture.case_id)

            bank_count = db.query(CompromiseRecord).filter(
                CompromiseRecord.case_id == self.fixture.case_id
            ).count()

            saved_confirmation = (
                rows[0].confirmation
                if len(rows) == 1 else None
            )

            saved_score = (
                rows[0].satisfaction_score
                if len(rows) == 1 else None
            )

            outcome_ok = (
                decision is not None
                and decision.status == "completed"
                and decision.final_choice == "option_a"
                and decision.outcome_revision == 1
            )

        print("\nCONCURRENT_RESULTS:", results, flush=True)
        print("SYNC_ARRIVALS:", len(arrivals), flush=True)
        print("REVIEW_ROWS:", len(rows), flush=True)
        print("SAVED_CONFIRMATION:", saved_confirmation, flush=True)
        print("SAVED_SCORE:", saved_score, flush=True)
        print("LOVE_BANK_ROWS:", bank_count, flush=True)

        codes = [item[1] for item in results]
        winners = [
            item[0] for item in results
            if item[1] == 201
        ]

        self.assertEqual(len(arrivals), 2)
        self.assertEqual(
            sorted(codes, key=str),
            sorted([201, 409], key=str),
            "Exactly one HTTP 201 and one HTTP 409 required"
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(winners), 1)
        self.assertEqual(saved_confirmation, winners[0])
        self.assertEqual(
            saved_score,
            3 if existing_review else None
        )
        self.assertTrue(outcome_ok)
        self.assertEqual(bank_count, 0)

    def test_existing_review_race(self):
        self.run_race(existing_review=True)

    def test_missing_review_race(self):
        self.run_race(existing_review=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)