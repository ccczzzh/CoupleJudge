import os
import signal
import subprocess
import sys
import unittest
from contextlib import ExitStack
from dataclasses import replace
from unittest.mock import Mock, patch

import hosted_specialty_bootstrap as boot
from authorization import Hold, PINS
from hosted_specialty_preflight import HostedInputEvidence


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        stack = self.enterContext(ExitStack())
        stack.enter_context(patch.object(boot, "_started", False))
        stack.enter_context(patch.object(boot, "monotonic_ns", return_value=1_000))
        stack.enter_context(patch.object(boot, "time", return_value=2))
        self.ops = Mock()
        for name, owner, attr in (
            ("arm", boot, "_arm_terminal_deadline"), ("check", boot, "_check_deadline"),
            ("authorize", boot.auth, "authorize"), ("consume", boot.auth, "consume_verified"),
            ("step", boot, "post_consumption_specialty_step"),
        ):
            self.ops.attach_mock(stack.enter_context(patch.object(owner, attr)), name)
        self.record = {"deadline_ns": 1_000 + 2 * boot._BUDGET_NS}
        self.lease = {"consumed": True}
        self.ops.authorize.return_value = self.record
        self.ops.consume.return_value = self.lease
        self.evidence = HostedInputEvidence("1", 1, "w", "e", "s", "l", "p", ())
        self.ops.step.return_value = self.evidence
        self.pins = dict.fromkeys(PINS | {"mutation_recipe_sha256"}, "synthetic")
        self.reader = Mock(side_effect=AssertionError("must not contact metadata API"))

    def invoke(self):
        return boot.run_specialty_bootstrap(
            b"fixture", {"GITHUB_RUN_ID": "1"}, observed_pins=self.pins, review_pr=1,
            read_api=self.reader, marker_root=object(), directory_fd=-1,
            basename="fixture", dependency_lock=b"fixture", recipe=object(),
        )

    def test_single_worker_authorizes_consumes_then_calls_fixed_step(self):
        self.assertIs(self.invoke(), self.evidence)
        self.assertEqual([c[0] for c in self.ops.mock_calls],
                         ["arm", "authorize", "check", "consume", "check", "step", "check"])
        self.assertIs(self.ops.consume.call_args.args[0], self.record)
        self.assertIs(self.ops.step.call_args.kwargs["lease"], self.lease)
        self.assertIsNot(self.ops.authorize.call_args.kwargs["observed_pins"], self.pins)
        with self.assertRaisesRegex(Hold, "already used"):
            self.invoke()
        self.ops.step.assert_called_once()
        self.reader.assert_not_called()

    def test_identity_hold_stops_before_consuming(self):
        self.ops.authorize.side_effect = Hold("observed workflow identity")
        with self.assertRaisesRegex(Hold, "observed workflow identity"):
            self.invoke()
        self.ops.consume.assert_not_called()
        self.ops.step.assert_not_called()

    def test_short_grant_stops_before_consuming(self):
        self.record["deadline_ns"] = 1_000 + boot._BUDGET_NS
        with self.assertRaisesRegex(Hold, "exceeds grant budget"):
            self.invoke()
        self.ops.consume.assert_not_called()
        self.ops.step.assert_not_called()

    def test_watchdog_setup_error_stops_before_authorizing(self):
        self.ops.arm.side_effect = OSError("synthetic timer failure")
        with self.assertRaises(Hold):
            self.invoke()
        self.ops.authorize.assert_not_called()
        self.ops.step.assert_not_called()

    def test_consumption_hold_stops_before_step(self):
        self.ops.consume.side_effect = Hold("marker")
        with self.assertRaisesRegex(Hold, "marker"):
            self.invoke()
        self.ops.step.assert_not_called()

    def test_expiry_after_step_cannot_publish_evidence(self):
        self.ops.check.side_effect = [None, None, Hold("expired")]
        with self.assertRaisesRegex(Hold, "expired"):
            self.invoke()
        self.ops.step.assert_called_once()

    def test_executed_receipt_is_not_accepted(self):
        self.ops.step.return_value = replace(self.evidence, execution_status="EXECUTED")
        with self.assertRaisesRegex(Hold, "non-preflight"):
            self.invoke()


class LinuxWatchdogTests(unittest.TestCase):
    @staticmethod
    def child(body):
        code = "import os, sys, signal, time; sys.path.insert(0, os.getcwd()); import hosted_specialty_bootstrap as b; " + body
        return subprocess.run([sys.executable, "-I", "-S", "-B", "-c", code],
                              capture_output=True, text=True, timeout=5)

    def test_default_kernel_signal_terminates_blocked_worker(self):
        result = self.child("b._arm_terminal_deadline(time.monotonic_ns()+300_000_000); "
                            "print('armed', flush=True); time.sleep(3); print('late evidence')")
        self.assertEqual(result.returncode, -signal.SIGALRM, result.stderr)
        self.assertEqual(result.stdout, "armed\n")

    def test_inherited_timer_is_rejected_without_rearming(self):
        result = self.child("signal.setitimer(signal.ITIMER_REAL, 2); "
                            "b._arm_terminal_deadline(time.monotonic_ns()+300_000_000)")
        self.assertEqual(result.returncode, 1)
        self.assertIn("specialty deadline signal unavailable", result.stderr)

    def test_blocked_watchdog_signal_is_rejected(self):
        result = self.child("signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM}); "
                            "b._arm_terminal_deadline(time.monotonic_ns()+300_000_000)")
        self.assertEqual(result.returncode, 1)
        self.assertIn("specialty deadline signal unavailable", result.stderr)
