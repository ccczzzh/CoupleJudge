"""Step 28D: expected_revision HTTP contract regression tests."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_http_concurrency_revision import TestConcurrentOutcomeRevision


class TestStep28DExpectedRevision(unittest.TestCase):

    def setUp(self):
        self.fixture = TestConcurrentOutcomeRevision(
            "test_simultaneous_v1_revisions_only_one_wins"
        )
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)

        initial = self.fixture.post(
            "",
            {"final_choice": "option_a"},
            "A",
        )
        self.assertEqual(initial.status_code, 201, initial.text)

        dispute = self.fixture.post(
            "/confirmation",
            {"expected_revision": 1, "confirmation": "disputed"},
            "B",
        )
        self.assertEqual(dispute.status_code, 201, dispute.text)

        revision = self.fixture.post(
            "/revision",
            {
                "expected_revision": 1,
                "final_choice": "option_b",
                "reason": "Version contract test",
            },
            "A",
        )
        self.assertEqual(revision.status_code, 200, revision.text)
        self.assertEqual(
            revision.json()["outcome_revision"], 2
        )

    def verify_submission(self, kind, version, expected_status):
        if kind == "confirmation":
            suffix = "/confirmation"
            payload = {
                "confirmation": "confirmed",
                "expected_revision": version,
            }
        else:
            suffix = "/feedback"
            payload = {
                "satisfaction_score": 4,
                "expected_revision": version,
            }

        response = self.fixture.post(suffix, payload, "A")

        print(
            f"\nSCENARIO: {kind} expected_revision={version}",
            flush=True,
        )
        print("ACTUAL_HTTP:", response.status_code, flush=True)
        print("EXPECTED_HTTP:", expected_status, flush=True)

        self.assertEqual(
            response.status_code,
            expected_status,
            response.text[:300],
        )

        if response.status_code == 201:
            self.assertEqual(
                response.json()["outcome_revision"], 2
            )

    def test_stale_v1_confirmation_rejected(self):
        self.verify_submission("confirmation", 1, 409)

    def test_current_v2_confirmation_accepted(self):
        self.verify_submission("confirmation", 2, 201)

    def test_stale_v1_feedback_rejected(self):
        self.verify_submission("feedback", 1, 409)

    def test_current_v2_feedback_accepted(self):
        self.verify_submission("feedback", 2, 201)


if __name__ == "__main__":
    unittest.main(verbosity=2)