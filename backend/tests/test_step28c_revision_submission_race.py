"""Step 28C: reject V1 submissions overtaken by V2 revision.

Only uses synthetic HTTP sessions and fresh temporary SQLite databases.
"""

import json
import sys
import threading
import unittest

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from app.models import (
    CompromiseRecord,
    Decision,
    OutcomeReview,
    OutcomeReviewArchive,
    OutcomeRevision,
)
from app.services import outcome_reviews as review_service

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_http_concurrency_revision import TestConcurrentOutcomeRevision


class TestStep28CRevisionSubmissionRace(unittest.TestCase):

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

    def run_version_race(self, kind):

        if kind == "confirmation":
            prior_suffix = "/feedback"
            prior_payload = {"satisfaction_score": 3}
            late_suffix = "/confirmation"
            late_payload = {"confirmation": "confirmed"}
        else:
            prior_suffix = "/confirmation"
            prior_payload = {"confirmation": "confirmed"}
            late_suffix = "/feedback"
            late_payload = {"satisfaction_score": 4}

        prior = self.fixture.post(
            prior_suffix, prior_payload, "A"
        )
        self.assertEqual(prior.status_code, 201, prior.text)

        dispute = self.fixture.post(
            "/confirmation",
            {"confirmation": "disputed"},
            "B",
        )
        self.assertEqual(dispute.status_code, 201, dispute.text)

        entered = threading.Event()
        release = threading.Event()
        original_now = review_service._utc_naive

        def pause_before_write():
            entered.set()
            if not release.wait(timeout=15):
                raise TimeoutError("Paused request was not released")
            return original_now()

        def submit_late_request():
            return self.fixture.post(
                late_suffix, late_payload, "A"
            )

        revision_response = None

        with patch.object(
            review_service, "_utc_naive", pause_before_write
        ):
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(submit_late_request)

                try:
                    self.assertTrue(
                        entered.wait(timeout=8),
                        "V1 request did not reach synchronization point",
                    )

                    revision_response = self.fixture.post(
                        "/revision",
                        {
                            "expected_revision": 1,
                            "final_choice": "option_b",
                            "reason": "Controlled version race regression",
                        },
                        "A",
                    )
                finally:
                    release.set()

                late_response = future.result(timeout=20)

        with self.fixture.factory() as db:
            decision = db.get(
                Decision, self.fixture.case_id
            )

            active = db.query(OutcomeReview).filter(
                OutcomeReview.case_id == self.fixture.case_id
            ).all()

            archives = db.query(OutcomeReviewArchive).filter(
                OutcomeReviewArchive.case_id == self.fixture.case_id
            ).all()

            revisions = db.query(OutcomeRevision).filter(
                OutcomeRevision.case_id == self.fixture.case_id
            ).all()

            bank_count = db.query(CompromiseRecord).filter(
                CompromiseRecord.case_id == self.fixture.case_id
            ).count()

            archive_a = next(
                (
                    row for row in archives
                    if row.user_id == decision.created_by
                ),
                None,
            )

            archive_ok = (
                archive_a is not None
                and archive_a.revision == 1
                and (
                    (
                        archive_a.satisfaction_score == 3
                        and archive_a.feedback_at is not None
                    )
                    if kind == "confirmation"
                    else archive_a.confirmation == "confirmed"
                )
            )

            clean_v2 = (
                len(active) == 2
                and all(
                    row.confirmation is None
                    and row.confirmation_at is None
                    and row.satisfaction_score is None
                    and row.feedback_at is None
                    for row in active
                )
            )

            version_ok = (
                decision.outcome_revision == 2
                and decision.final_choice == "option_b"
                and len(revisions) == 1
                and revisions[0].revision == 2
                and len(archives) == 2
            )

            final_revision = decision.outcome_revision

        detail = ""
        if late_response.status_code == 409:
            detail = late_response.json().get("detail", "")

        print("\nRACE_KIND:", kind, flush=True)
        print("REVISION_HTTP:", revision_response.status_code, flush=True)
        print("STALE_HTTP:", late_response.status_code, flush=True)
        print(
            "STALE_DETAIL_ASCII:",
            json.dumps(detail, ensure_ascii=True),
            flush=True,
        )
        print("FINAL_REVISION:", final_revision, flush=True)
        print("ARCHIVE_ROWS:", len(archives), flush=True)
        print("ACTIVE_REVIEW_ROWS:", len(active), flush=True)
        print("V2_CLEAN:", clean_v2, flush=True)
        print("LOVE_BANK_ROWS:", bank_count, flush=True)

        self.assertEqual(revision_response.status_code, 200)
        self.assertTrue(version_ok)
        self.assertTrue(archive_ok)

        # Old in-flight V1 requests must never write to V2.
        self.assertEqual(
            late_response.status_code,
            409,
            "A V1 submission overtaken by V2 must return HTTP 409",
        )

        # Unicode escapes avoid PowerShell stdin encoding problems.
        expected_message = (
            "\u7ed3\u679c\u7248\u672c\u5df2\u53d8\u5316"
        )
        self.assertIn(expected_message, detail)

        self.assertTrue(
            clean_v2,
            "V2 reviews must not contain V1 submission data",
        )
        self.assertEqual(bank_count, 0)

    def test_revision_overtakes_confirmation(self):
        self.run_version_race("confirmation")

    def test_revision_overtakes_feedback(self):
        self.run_version_race("feedback")


if __name__ == "__main__":
    unittest.main(verbosity=2)