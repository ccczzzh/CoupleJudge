"""Only fixture inputs and local temporary bytes; no privileged or Engine I/O."""
from dataclasses import FrozenInstanceError
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import call, patch

from authorization import Hold, canonical, digest
import hosted_engine_scope as scope
import hosted_specialty_preflight as entry
from mutation_recipe import HostedAllocationRecipe
from test_engine_lifecycle import Scenario
from test_hosted_tool_lock import BODY, LOCK, SOURCE_SHA, TOOLS, bound_fixture


class HostedSpecialtyPreflightTests(unittest.TestCase):
    def setUp(self):
        self.pins = Scenario().pins
        self.pins.update(source_sha=SOURCE_SHA, dependency_lock_sha256=digest(LOCK))
        self.recipe = HostedAllocationRecipe(self.pins, BODY)
        self.pins["mutation_recipe_sha256"] = self.recipe.sha256
        self.lease, _ = bound_fixture()
        self.lease.update(workflow_sha=self.pins["workflow_sha"], execution_sha=self.pins["execution_sha"],
                          plan_sha256=self.pins["plan_sha256"], pins_hash=digest(canonical(self.pins)),
                          mutation_recipe_sha256=self.recipe.sha256)
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.payload = Path(folder) / "payload"
        self.payload.write_bytes(BODY)
        self.fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, self.fd)
        self.clock = self.enterContext(patch.object(entry, "monotonic_ns", return_value=1))
        self.marker = self.enterContext(patch.object(scope, "_marker_check"))
        self.identity = scope._file_signature(self.payload.stat())
        self.tool = self.enterContext(patch.object(scope, "_root_executable_identity", return_value=self.identity))
        # Patch only the entry's view, not shared os/lstat used by the source reader.
        self.enterContext(patch.object(entry, "lstat", return_value=self.payload.stat()))
        self.launch = self.enterContext(patch.object(scope, "_launch_hosted_child"))

    def check(self):
        return entry.verify_specialty_inputs(self.fd, "payload", lease=self.lease,
            pins=self.pins, dependency_lock=LOCK, recipe=self.recipe)

    def test_existing_pins_and_actual_payload_are_combined_without_launch(self):
        result = self.check()
        self.assertEqual((result.run_id, result.attempt), (self.lease["run_id"], 1))
        self.assertEqual(result.workflow_sha, self.pins["workflow_sha"])
        self.assertEqual(result.execution_sha, self.pins["execution_sha"])
        self.assertEqual(result.source_sha, self.pins["source_sha"])
        self.assertEqual(result.dependency_lock_sha256, digest(LOCK))
        self.assertEqual(result.payload_sha256, digest(BODY))
        self.assertEqual(result.tools, tuple(sorted(TOOLS.items())))
        self.assertCountEqual(self.tool.call_args_list, [call(p, s) for p, s in TOOLS.items()])
        self.assertEqual(result.execution_status, "NOT_EXECUTED")
        with self.assertRaises(FrozenInstanceError):
            result.execution_status = "EXECUTED"
        self.launch.assert_not_called()

    def test_payload_drift_stops_before_tool_checks(self):
        self.payload.write_bytes(b"wrong")
        with self.assertRaises(Hold):
            self.check()
        self.tool.assert_not_called()

    def test_unconsumed_run_stops_before_reads(self):
        self.lease["consumed"] = False
        with self.assertRaises(Hold):
            self.check()
        self.marker.assert_not_called()
        self.tool.assert_not_called()

    def test_tool_drift_prevents_evidence(self):
        self.tool.return_value = ("stale",)
        with self.assertRaisesRegex(Hold, "tool drift"):
            self.check()
        self.launch.assert_not_called()

    def test_expiry_in_tool_check_fails_closed(self):
        def expire(*_):
            self.clock.return_value = self.lease["deadline_ns"]
            return self.identity
        self.tool.side_effect = expire
        with self.assertRaisesRegex(Hold, "expired"):
            self.check()
        self.tool.assert_called_once()

    def test_final_marker_failure_prevents_evidence(self):
        self.marker.side_effect = [None, None, None, None, Hold("marker drift")]
        with self.assertRaisesRegex(Hold, "marker drift"):
            self.check()
        self.assertEqual(self.tool.call_count, len(TOOLS))

    def test_filesystem_failure_is_sanitized(self):
        self.tool.side_effect = OSError("raw fixture path")
        with self.assertRaisesRegex(Hold, "^hosted preflight evidence unavailable$"):
            self.check()
