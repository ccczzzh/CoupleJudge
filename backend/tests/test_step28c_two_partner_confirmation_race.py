"""Step 28C: two-partner concurrent confirmation regression.

Uses two synthetic users, actual FastAPI TestClient HTTP calls,
and a fresh temporary SQLite database. No live service access.
"""

import sys
import threading
import unittest

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.models import (
    Couple,
    Decision,
    OutcomeReview,
    CompromiseRecord,
)
from app.services import outcome_reviews as review_service

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_http_concurrency_revision as revision_fixtures


class TestStep28CTwoPartnerConfirmationRace(unittest.TestCase):

    def setUp(self):
        self.fixture = revision_fixtures.TestConcurrentOutcomeRevision(
            "test_simultaneous_v1_revisions_only_one_wins"
        )

        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)

        response = self.fixture.post(
            "",
            {"final_choice": "option_a"},
            "A",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.text,
        )

    def authenticated_get(self, url, side):
        with TestClient(
            app,
            raise_server_exceptions=False,
        ) as client:
            return client.get(
                url,
                headers={
                    "Authorization": (
                        f"Bearer {self.fixture.tokens[side]}"
                    )
                },
            )

    def test_simultaneous_partners_create_one_love_bank_record(self):

        barrier = threading.Barrier(2, timeout=8)
        arrivals = []
        lock = threading.Lock()

        original_now = review_service._utc_naive

        def synchronized_now():
            with lock:
                arrivals.append(threading.current_thread().name)

            barrier.wait()
            return original_now()

        def submit(side):
            try:
                response = self.fixture.post(
                    "/confirmation",
                    {"confirmation": "confirmed"},
                    side,
                )

                return (
                    side,
                    response.status_code,
                    response.text[:150],
                )

            except BaseException as exc:
                return (
                    side,
                    "EXCEPTION",
                    f"{type(exc).__name__}: {exc}",
                )

        with patch.object(
            review_service,
            "_utc_naive",
            synchronized_now,
        ):
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(submit, "A")
                second = pool.submit(submit, "B")

                results = [
                    first.result(timeout=20),
                    second.result(timeout=20),
                ]

        print("\nCONCURRENT_RESULTS:", results, flush=True)
        print("SYNC_ARRIVALS:", len(arrivals), flush=True)

        self.assertEqual(
            len(arrivals), 2,
            "Both requests must reach the synchronization point",
        )

        self.assertEqual(
            [r[1] for r in results],
            [201, 201],
            "Both distinct partners must be able to confirm",
        )

        with self.fixture.factory() as db:

            decision = db.get(
                Decision,
                self.fixture.case_id,
            )

            self.assertIsNotNone(decision)

            couple = db.get(
                Couple,
                decision.couple_id,
            )

            self.assertIsNotNone(couple)

            reviews = db.query(OutcomeReview).filter(
                OutcomeReview.case_id == self.fixture.case_id
            ).all()

            bank = db.query(CompromiseRecord).filter(
                CompromiseRecord.case_id == self.fixture.case_id
            ).all()

            self.assertEqual(len(reviews), 2)
            self.assertEqual(
                {r.user_id for r in reviews},
                {couple.partner_a_id, couple.partner_b_id},
            )

            self.assertTrue(all(
                r.confirmation == "confirmed"
                and r.confirmation_at is not None
                for r in reviews
            ))

            self.assertTrue(all(
                r.feedback_at is None
                and r.satisfaction_score is None
                for r in reviews
            ))

            self.assertEqual(decision.status, "completed")
            self.assertTrue(decision.outcome_submitted)
            self.assertEqual(decision.final_choice, "option_a")
            self.assertEqual(decision.outcome_revision, 1)

            self.assertEqual(
                len(bank),
                1,
                "Love Bank must contain exactly one record",
            )

            self.assertEqual(
                bank[0].compromising_user_id,
                couple.partner_b_id,
            )

            self.assertEqual(
                bank[0].supported_user_id,
                couple.partner_a_id,
            )

            self.assertEqual(bank[0].confirmed_revision, 1)

            couple_id = couple.couple_id

        review_url = self.fixture.url + "/reviews"
        bank_url = (
            f"/api/v1/couples/{couple_id}/love-bank"
        )

        for side in ("A", "B"):

            review_response = self.authenticated_get(
                review_url, side
            )

            bank_response = self.authenticated_get(
                bank_url, side
            )

            self.assertEqual(review_response.status_code, 200)
            self.assertEqual(bank_response.status_code, 200)

            review_data = review_response.json()
            bank_data = bank_response.json()

            self.assertEqual(review_data["confirmation_count"], 2)
            self.assertEqual(review_data["disputed_count"], 0)
            self.assertEqual(review_data["feedback_count"], 0)
            self.assertTrue(review_data["mutually_confirmed"])
            self.assertEqual(
                review_data["my_confirmation"],
                "confirmed",
            )
            self.assertIsNone(review_data["my_feedback"])

            self.assertEqual(bank_data["verified_decisions"], 1)
            self.assertEqual(bank_data["partner_b_supported_a"], 1)
            self.assertEqual(bank_data["partner_a_supported_b"], 0)

        print("REVIEW_ROWS: 2", flush=True)
        print("CONFIRMATIONS: 2/2", flush=True)
        print("LOVE_BANK_ROWS: 1", flush=True)
        print("BOTH_PARTNERS_GET: PASS", flush=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)