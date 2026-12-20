"""Targeted offline tests. Real children are inert local interpreter fixtures."""
import signal
import subprocess
import sys
import unittest
from time import monotonic_ns
from unittest.mock import patch

from authorization import Hold
import hosted_worker_deadline as guard


class ParentDeadlineTests(unittest.TestCase):
    def start(self, program):
        child = subprocess.Popen(
            [sys.executable, "-I", "-S", "-B", "-c", program],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            close_fds=True, env={},
        )
        self.addCleanup(self.clean, child)
        return child

    @staticmethod
    def clean(child):
        if child.poll() is None:
            child.kill()
            child.wait(timeout=2)

    def test_timely_zero_exit_is_not_an_evidence_object(self):
        deadline = guard.start_worker_budget()
        self.assertIsNone(guard.await_worker_exit(self.start("pass"), deadline_ns=deadline))

    def test_nonzero_exit_is_hold(self):
        deadline = guard.start_worker_budget()
        with self.assertRaisesRegex(Hold, "did not finish successfully"):
            guard.await_worker_exit(self.start("raise SystemExit(3)"), deadline_ns=deadline)

    def test_timeout_kills_and_reaps_own_child(self):
        deadline = monotonic_ns() + 300_000_000
        child = self.start("import time; time.sleep(10)")
        with self.assertRaisesRegex(Hold, "no evidence"):
            guard.await_worker_exit(child, deadline_ns=deadline)
        self.assertEqual(child.returncode, -signal.SIGKILL)

    def test_zero_exit_observed_at_cutoff_is_hold(self):
        child = self.start("pass")
        child.wait(timeout=2)
        with patch.object(guard, "monotonic_ns", side_effect=[1_000, 2_000]):
            with self.assertRaisesRegex(Hold, "within budget"):
                guard.await_worker_exit(child, deadline_ns=2_000)

    def test_unconfirmed_reap_is_terminal(self):
        child = self.start("import time; time.sleep(10)")
        with patch.object(child, "wait", side_effect=subprocess.TimeoutExpired("fixture", 0.1)) as wait:
            with self.assertRaisesRegex(Hold, "termination unconfirmed"):
                guard.await_worker_exit(child, deadline_ns=monotonic_ns()+300_000_000)
        self.assertEqual(wait.call_count, 2)
        self.assertEqual(wait.call_args.kwargs["timeout"], 0.5)
