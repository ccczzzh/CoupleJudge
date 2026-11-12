"""Step 28C: revision archive consistency under concurrent V1 writes.

Synthetic authentication, actual FastAPI TestClient requests and fresh
temporary SQLite per test. No existing database is accessed.
"""

import sys
import threading
import unittest

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from app.models import (
    Decision,
    OutcomeReview,
    OutcomeReviewArchive,
    OutcomeRevision,
    CompromiseRecord,
)
from app.services import outcome_revisions as revision_service

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_http_concurrency_revision import TestConcurrentOutcomeRevision


class TestStep28CRevisionArchiveRace(unittest.TestCase):

    def setUp(self):
        self.fixture = TestConcurrentOutcomeRevision(
            "test_simultaneous_v1_revisions_only_one_wins"
        )
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)

        response = self.fixture.post(
            "",
            {"final_choice": "option_a"},
            "A",
        )

        self.assertEqual(response.status_code, 201, response.text)

    def run_archive_race(self, kind):

        if kind == "feedback":
            prior = self.fixture.post(
                "/confirmation",
                {"confirmation": "confirmed"},
                "A",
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

        original_now = revision_service.utc_now

        def pause_revision():
            entered.set()

            if not release.wait(timeout=15):
                raise TimeoutError(
                    "Revision was not released"
                )

            return original_now()

        def revision_request():
            try:
                response = self.fixture.post(
                    "/revision",
                    {
                        "expected_revision": 1,
                        "final_choice": "option_b",
                        "reason": "Archive race regression",
                    },
                    "A",
                )

                return response.status_code, response.text[:180]

            except BaseException as exc:
                return (
                    "EXCEPTION",
                    f"{type(exc).__name__}: {exc}",
                )

        if kind == "confirmation":
            suffix = "/confirmation"
            payload = {"confirmation": "confirmed"}
        else:
            suffix = "/feedback"
            payload = {"satisfaction_score": 4}

        intervening = None

        with patch.object(
            revision_service,
            "utc_now",
            pause_revision,
        ):
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(revision_request)

                try:
                    self.assertTrue(
                        entered.wait(timeout=8),
                        "Revision did not reach read/write gap",
                    )

                    # Commit this V1 submission while the
                    # revision is paused before its atomic claim.
                    intervening = self.fixture.post(
                        suffix,
                        payload,
                        "A",
                    )

                finally:
                    release.set()

                revision_status, revision_detail = future.result(
                    timeout=20
                )

        with self.fixture.factory() as db:

            decision = db.get(
                Decision,
                self.fixture.case_id,
            )

            self.assertIsNotNone(decision)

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

            archived_a = next(
                (
                    row for row in archives
                    if row.user_id == decision.created_by
                ),
                None,
            )

            if kind == "confirmation":
                archived_submission = (
                    archived_a is not None
                    and archived_a.revision == 1
                    and archived_a.confirmation == "confirmed"
                    and archived_a.confirmation_at is not None
                )
            else:
                archived_submission = (
                    archived_a is not None
                    and archived_a.revision == 1
                    and archived_a.satisfaction_score == 4
                    and archived_a.feedback_at is not None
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

            revision_valid = (
                decision.outcome_revision == 2
                and decision.final_choice == "option_b"
                and len(revisions) == 1
                and revisions[0].revision == 2
                and len(archives) == 2
            )

            final_revision = decision.outcome_revision

        print("\nRACE_KIND:", kind, flush=True)
        print(
            "INTERVENING_V1_HTTP:",
            intervening.status_code if intervening is not None else None,
            flush=True,
        )
        print("REVISION_HTTP:", revision_status, flush=True)

        if revision_status != 200:
            print("REVISION_DETAIL:", revision_detail, flush=True)

        print("FINAL_REVISION:", final_revision, flush=True)
        print("V1_ARCHIVE_ROWS:", len(archives), flush=True)
        print(
            "LATEST_V1_SUBMISSION_ARCHIVED:",
            archived_submission,
            flush=True,
        )
        print("V2_REVIEWS_CLEAN:", clean_v2, flush=True)
        print("LOVE_BANK_ROWS:", bank_count, flush=True)

        self.assertIsNotNone(intervening)

        self.assertEqual(
            intervening.status_code,
            201,
            "V1 submission must commit before the revision",
        )

        self.assertEqual(
            revision_status,
            200,
            "Revision should succeed after V1 submission",
        )

        self.assertTrue(revision_valid)

        self.assertTrue(
            archived_submission,
            "Latest V1 submission must be included in V1 archive",
        )

        self.assertTrue(
            clean_v2,
            "V2 must not retain V1 confirmation or private feedback",
        )

        self.assertEqual(bank_count, 0)

    def test_revision_archive_after_confirmation(self):
        self.run_archive_race("confirmation")

    def test_revision_archive_after_feedback(self):
        self.run_archive_race("feedback")


if __name__ == "__main__":
    unittest.main(verbosity=2)