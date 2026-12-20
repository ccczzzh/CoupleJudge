"""Evidence for the scope of the #179 timer integrity correction."""
import signal
import unittest
from contextlib import ExitStack
from unittest.mock import patch

import hosted_specialty_bootstrap as boot
from authorization import Hold, PINS


class DeadlineDeltaTests(unittest.TestCase):
    def setUp(self):
        stack = self.enterContext(ExitStack())
        self.clock = stack.enter_context(patch.object(boot, "monotonic_ns", return_value=1_000))
        stack.enter_context(patch.object(boot.signal, "getsignal", return_value=signal.SIG_DFL))
        stack.enter_context(patch.object(boot.signal, "pthread_sigmask", return_value=set()))
        self.timer = stack.enter_context(patch.object(boot.signal, "getitimer", return_value=(20.0, 0.0)))
        self.deadline = 1_000 + boot._BUDGET_NS
        self.record = {"deadline_ns": self.deadline + boot._BUDGET_NS}
        self.lease = {"consumed": True}
        stack.enter_context(patch.object(boot, "_started", False))
        stack.enter_context(patch.object(boot, "time", return_value=2))
        self.arm = stack.enter_context(patch.object(boot, "_arm_terminal_deadline"))
        self.authorize = stack.enter_context(patch.object(boot.auth, "authorize", return_value=self.record))
        self.consume = stack.enter_context(patch.object(boot.auth, "consume_verified", return_value=self.lease))
        self.step = stack.enter_context(patch.object(boot, "post_consumption_specialty_step"))

    def invoke(self):
        return boot.run_specialty_bootstrap(
            b"fixture", {}, observed_pins=dict.fromkeys(PINS | {"mutation_recipe_sha256"}),
            review_pr=1, read_api=None, marker_root=object(), directory_fd=-1,
            basename="fixture", dependency_lock=b"", recipe=object(),
        )

    def test_late_timer_observed_after_authorization_stops_before_consume(self):
        self.clock.side_effect = [1_000, 10_000_001_000]
        self.timer.return_value = (21.0, 0.0)
        with self.assertRaisesRegex(Hold, "original deadline"):
            self.invoke()
        self.authorize.assert_called_once()
        self.consume.assert_not_called()
        self.step.assert_not_called()

    def test_late_timer_observed_after_consume_stops_before_step(self):
        self.clock.side_effect = [1_000, 5_000_001_000, 10_000_001_000, 10_000_001_000]
        self.timer.side_effect = [(24.0, 0.0), (21.0, 0.0)]
        with self.assertRaisesRegex(Hold, "original deadline"):
            self.invoke()
        self.consume.assert_called_once()
        self.step.assert_not_called()

    def test_sample_on_safe_side_and_no_precision_slack(self):
        self.clock.return_value = self.deadline - 1_000_000_000
        self.timer.return_value = (0.999, 0.0)
        boot._check_deadline(self.deadline)
        self.timer.return_value = (1.0, 0.0)
        with self.assertRaisesRegex(Hold, "original deadline"):
            boot._check_deadline(self.deadline)

    def test_cleared_or_periodic_timer_cannot_continue(self):
        for state in ((0.0, 0.0), (1.0, 0.25)):
            with self.subTest(state=state):
                self.timer.return_value = state
                with self.assertRaisesRegex(Hold, "original deadline"):
                    boot._check_deadline(self.deadline)
