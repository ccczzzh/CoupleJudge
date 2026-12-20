from dataclasses import replace
import unittest
from unittest.mock import Mock

from authorization import Hold
from transport import Generation
from ownership_fence import OfflineOwnershipFence, OwnershipEvidence

PIN = OwnershipEvidence(Generation("/run/cj-p026-test/engine.sock",1,2,3,4),
                        "a"*64, "7", "fixture-created", "fixture-owner")


class OwnershipFenceTests(unittest.TestCase):
    def test_receipt_only_after_exact_recheck(self):
        observe, act = Mock(side_effect=[PIN, PIN, PIN]), Mock(return_value="receipt")
        f = OfflineOwnershipFence(PIN)
        self.assertEqual(f.perform_fixture(observe, act), "receipt")
        self.assertEqual(observe.call_count, 3)
        act.assert_called_once_with(PIN.resource_id)

    def test_drift_before_action(self):
        act = Mock()
        with self.assertRaises(Hold):
            OfflineOwnershipFence(PIN).perform_fixture(
                Mock(side_effect=[PIN, replace(PIN, created="recreated")]), act)
        act.assert_not_called()

    def test_result_discarded_on_drift_and_never_retried(self):
        act, f = Mock(), OfflineOwnershipFence(PIN)
        with self.assertRaises(Hold):
            f.perform_fixture(Mock(side_effect=[PIN, PIN, replace(PIN, run_id="8")]), act)
        with self.assertRaises(Hold):
            f.perform_fixture(Mock(return_value=PIN), act)
        with self.assertRaises(Hold):
            f.activate_live()
        act.assert_called_once()

    def test_reentry_cannot_dispatch(self):
        f, o, second = OfflineOwnershipFence(PIN), Mock(return_value=PIN), Mock()
        def action(_):
            with self.assertRaises(Hold):
                f.perform_fixture(o, second)
        f.perform_fixture(o, action)
        second.assert_not_called()
