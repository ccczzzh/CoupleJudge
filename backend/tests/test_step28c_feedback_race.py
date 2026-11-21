"""Step 28C: isolated concurrent personal feedback regression."""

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


class TestStep28CFeedbackRace(unittest.TestCase):

    def setUp(self):
        self.fixture = TestConcurrentOutcomeRevision(
            "test_simultaneous_v1_revisions_only_one_wins"
        )
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)

        response = self.fixture.post(
            "", {"final_choice": "option_a"}, "A"
        )
        self.assertEqual(response.status_code, 201, response.text)

    def run_race(self, existing_review):
        if existing_review:
            response = self.fixture.post(
                "/confirmation",
                {"confirmation": "confirmed"},
                "A"
            )
            self.assertEqual(response.status_code, 201, response.text)

        barrier = threading.Barrier(2, timeout=8)
        arrivals = []
        lock = threading.Lock()
        import re
        from sqlalchemy import event

        def synchronized_pre_lock(_conn, _cursor, statement, _parameters, _context, _executemany):
            if re.fullmatch(r"\s*BEGIN\s+IMMEDIATE\s*;?\s*", statement, re.IGNORECASE):
                with lock:
                    arrivals.append(threading.current_thread().name)
                barrier.wait()

        payloads = (
            {
                "satisfaction_score": 1,
                "would_repeat": "no",
                "resolved": False,
            },
            {
                "satisfaction_score": 5,
                "would_repeat": "yes",
                "resolved": True,
            },
        )

        def submit(payload):
            try:
                response = self.fixture.post(
                    "/feedback", payload, "A"
                )
                return (
                    payload["satisfaction_score"],
                    response.status_code,
                    response.text[:120],
                )
            except BaseException as exc:
                return (
                    payload["satisfaction_score"],
                    "EXCEPTION",
                    f"{type(exc).__name__}: {exc}",
                )

        event.listen(self.fixture.engine, "before_cursor_execute", synchronized_pre_lock)
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(submit, payloads[0])
                second = pool.submit(submit, payloads[1])
                results = [
                    first.result(timeout=20),
                    second.result(timeout=20),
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

            row = rows[0] if len(rows) == 1 else None

            saved_score = row.satisfaction_score if row else None
            saved_repeat = row.would_repeat if row else None
            saved_resolved = row.resolved if row else None
            saved_confirmation = row.confirmation if row else None
            feedback_saved = (
                row.feedback_at is not None if row else False
            )

            outcome_ok = (
                decision is not None
                and decision.status == "completed"
                and decision.final_choice == "option_a"
                and decision.outcome_revision == 1
            )

        codes = [item[1] for item in results]
        winners = [
            item[0] for item in results if item[1] == 201
        ]

        print("\nCONCURRENT_RESULTS:", results, flush=True)
        print("SYNC_ARRIVALS:", len(arrivals), flush=True)
        print("REVIEW_ROWS:", len(rows), flush=True)
        print("SAVED_SCORE:", saved_score, flush=True)
        print("SAVED_CONFIRMATION:", saved_confirmation, flush=True)
        print("LOVE_BANK_ROWS:", bank_count, flush=True)

        self.assertEqual(len(arrivals), 2)
        self.assertTrue(
            all(isinstance(code, int) for code in codes),
            "Unexpected non-HTTP result",
        )
        self.assertEqual(
            sorted(codes),
            [201, 409],
            "Exactly one HTTP 201 and one HTTP 409 required",
        )

        self.assertEqual(len(rows), 1)
        self.assertTrue(feedback_saved)
        self.assertEqual(len(winners), 1)
        self.assertEqual(saved_score, winners[0])
        self.assertEqual(
            saved_repeat,
            "yes" if winners[0] == 5 else "no",
        )
        self.assertEqual(saved_resolved, winners[0] == 5)
        self.assertEqual(
            saved_confirmation,
            "confirmed" if existing_review else None,
        )
        self.assertTrue(outcome_ok)
        self.assertEqual(bank_count, 0)

    def test_existing_review_feedback_race(self):
        self.run_race(existing_review=True)

    def test_missing_review_feedback_race(self):
        self.run_race(existing_review=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)