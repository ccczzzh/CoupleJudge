"""Step 28C: confirmation and feedback mixed-operation concurrency.

Synthetic HTTP authentication and fresh temporary SQLite per test.
No live service or existing database is accessed.
"""

import sys
import threading
import unittest

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.models import Decision, OutcomeReview, CompromiseRecord
from app.services import outcome_reviews as service

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_http_concurrency_revision as revision_fixtures


class TestStep28CMixedOperationRace(unittest.TestCase):

    def setUp(self):
        self.fixture = revision_fixtures.TestConcurrentOutcomeRevision(
            "test_simultaneous_v1_revisions_only_one_wins"
        )
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)

        response = self.fixture.post(
            "", {"final_choice": "option_a"}, "A"
        )
        self.assertEqual(response.status_code, 201, response.text)

    def get_reviews(self, side):
        with TestClient(app, raise_server_exceptions=False) as client:
            return client.get(
                self.fixture.url + "/reviews",
                headers={
                    "Authorization": (
                        f"Bearer {self.fixture.tokens[side]}"
                    )
                },
            )

    def run_mixed_race(self, confirmation_value):
        barrier = threading.Barrier(2, timeout=8)
        arrivals = []
        lock = threading.Lock()
        original_now = service._utc_naive

        def synchronized_now():
            with lock:
                arrivals.append(threading.current_thread().name)
            barrier.wait()
            return original_now()

        def submit(kind):
            if kind == "confirmation":
                suffix = "/confirmation"
                payload = {"confirmation": confirmation_value}
            else:
                suffix = "/feedback"
                payload = {
                    "satisfaction_score": 4,
                    "would_repeat": "maybe",
                    "resolved": False,
                }

            try:
                response = self.fixture.post(suffix, payload, "A")
                return kind, response.status_code, response.text[:150]
            except BaseException as exc:
                return kind, "EXCEPTION", (
                    f"{type(exc).__name__}: {exc}"
                )

        with patch.object(service, "_utc_naive", synchronized_now):
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(submit, "confirmation")
                second = pool.submit(submit, "feedback")
                results = [
                    first.result(timeout=20),
                    second.result(timeout=20),
                ]

        print(
            "\nMIXED_SCENARIO:",
            confirmation_value,
            flush=True,
        )
        print("CONCURRENT_RESULTS:", results, flush=True)
        print("SYNC_ARRIVALS:", len(arrivals), flush=True)

        self.assertEqual(len(arrivals), 2)
        self.assertEqual(
            [item[1] for item in results],
            [201, 201],
            "Both different operations should succeed",
        )

        with self.fixture.factory() as db:
            rows = db.query(OutcomeReview).filter(
                OutcomeReview.case_id == self.fixture.case_id
            ).all()

            decision = db.get(Decision, self.fixture.case_id)

            bank_count = db.query(CompromiseRecord).filter(
                CompromiseRecord.case_id == self.fixture.case_id
            ).count()

            self.assertEqual(
                len(rows), 1,
                "Both operations must use the same review row",
            )

            row = rows[0]

            self.assertEqual(
                row.confirmation, confirmation_value
            )
            self.assertIsNotNone(row.confirmation_at)
            self.assertEqual(row.satisfaction_score, 4)
            self.assertEqual(row.would_repeat, "maybe")
            self.assertIs(row.resolved, False)
            self.assertIsNotNone(row.feedback_at)

            self.assertIsNotNone(decision)
            self.assertEqual(decision.status, "completed")
            self.assertEqual(decision.final_choice, "option_a")
            self.assertEqual(decision.outcome_revision, 1)
            self.assertEqual(bank_count, 0)

        response_a = self.get_reviews("A")
        response_b = self.get_reviews("B")

        self.assertEqual(response_a.status_code, 200)
        self.assertEqual(response_b.status_code, 200)

        data_a = response_a.json()
        data_b = response_b.json()

        self.assertEqual(
            data_a["my_confirmation"], confirmation_value
        )
        self.assertEqual(
            data_a["my_feedback"]["satisfaction_score"], 4
        )
        self.assertEqual(
            data_a["my_feedback"]["would_repeat"], "maybe"
        )
        self.assertIs(
            data_a["my_feedback"]["resolved"], False
        )

        self.assertIsNone(data_b["my_confirmation"])
        self.assertIsNone(data_b["my_feedback"])

        self.assertEqual(data_a["feedback_count"], 1)
        self.assertEqual(data_b["feedback_count"], 1)

        expected_confirmations = (
            1 if confirmation_value == "confirmed" else 0
        )
        expected_disputes = (
            1 if confirmation_value == "disputed" else 0
        )

        for data in (data_a, data_b):
            self.assertEqual(
                data["confirmation_count"],
                expected_confirmations,
            )
            self.assertEqual(
                data["disputed_count"],
                expected_disputes,
            )
            self.assertFalse(data["mutually_confirmed"])

        print("REVIEW_ROWS: 1", flush=True)
        print("CONFIRMATION_AND_FEEDBACK: PRESERVED", flush=True)
        print("PARTNER_B_PRIVATE_FEEDBACK: HIDDEN", flush=True)
        print("LOVE_BANK_ROWS: 0", flush=True)

    def test_confirmed_and_feedback_same_actor(self):
        self.run_mixed_race("confirmed")

    def test_disputed_and_feedback_same_actor(self):
        self.run_mixed_race("disputed")


if __name__ == "__main__":
    unittest.main(verbosity=2)