"""Exercise only the new wiring with synthetic API and local fixture files."""
from dataclasses import replace
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import authorization as auth
import hosted_engine_scope as scope
import hosted_specialty_entry as entry
import hosted_specialty_preflight as preflight
from mutation_recipe import HostedAllocationRecipe
from controller_helper import PLAN
from transport import plan_hash
import test_offline as upstream
import test_hosted_tool_lock as tool_fixture


class HostedSpecialtyEntryTests(unittest.TestCase):
    def setUp(self):
        self.env, self.pins, self.data, _, _, _ = upstream.fixture(plan=plan_hash(PLAN))
        self.env.update(RUNNER_ENVIRONMENT="github-hosted", RUNNER_OS="Linux")
        self.pins.update(source_sha=tool_fixture.SOURCE_SHA,
                         dependency_lock_sha256=auth.digest(tool_fixture.LOCK))
        self.recipe = HostedAllocationRecipe(self.pins, tool_fixture.BODY)
        self.pins["mutation_recipe_sha256"] = self.recipe.sha256
        self.lease, _ = tool_fixture.bound_fixture()
        self.lease.update(run_id=self.env["GITHUB_RUN_ID"], workflow_sha=self.pins["workflow_sha"],
                          execution_sha=self.pins["execution_sha"], plan_sha256=self.pins["plan_sha256"],
                          pins_hash=auth.digest(auth.canonical(self.pins)),
                          mutation_recipe_sha256=self.recipe.sha256)
        self.endpoint = "/actions/runs/" + self.lease["run_id"]
        self.seen = []
        self.enterContext(patch.object(entry, "monotonic_ns", return_value=1))
        self.enterContext(patch.object(preflight, "monotonic_ns", return_value=1))
        self.marker = self.enterContext(patch.object(scope, "_marker_check"))
        self.launch = self.enterContext(patch.object(scope, "_launch_hosted_child"))

    def read(self, path):
        self.seen.append(path)
        return self.data[path]

    def run_entry(self, fd=7, **kwargs):
        args = dict(read_api=self.read, observed_pins=self.pins, lease=self.lease,
                    directory_fd=fd, basename="payload", dependency_lock=tool_fixture.LOCK,
                    recipe=self.recipe)
        args.update(kwargs)
        return entry.run_hosted_specialty_preflight(self.env, **args)

    def test_real_preflight_composes_under_same_run_without_launch(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        path = Path(folder) / "payload"
        path.write_bytes(tool_fixture.BODY)
        fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, fd)
        stat = path.stat()
        with patch.object(scope, "_root_executable_identity", return_value=scope._file_signature(stat)) as tool, \
                patch.object(preflight, "lstat", return_value=stat):
            evidence = self.run_entry(fd)
        self.assertEqual(tool.call_count, 5)
        self.assertEqual(evidence.run_id, self.lease["run_id"])
        self.assertEqual(evidence.payload_sha256, auth.digest(tool_fixture.BODY))
        self.assertEqual(evidence.execution_status, "NOT_EXECUTED")
        self.assertEqual(self.seen, ["/contents/" + auth.WORKFLOW_PATH + "?ref=" + self.pins["workflow_sha"],
                                     self.endpoint, self.endpoint])
        self.launch.assert_not_called()

    def test_different_run_or_runner_stops_before_reads(self):
        for key, value in (("GITHUB_RUN_ID", "7"), ("RUNNER_ENVIRONMENT", "self-hosted"), ("GITHUB_RUN_ATTEMPT", "2")):
            old = self.env[key]
            self.env[key] = value
            try:
                with self.subTest(key=key), patch.object(entry, "verify_specialty_inputs") as inner, self.assertRaises(auth.Hold):
                    self.run_entry()
                inner.assert_not_called()
            finally:
                self.env[key] = old
        self.assertEqual(self.seen, [])

    def test_remote_execution_drift_stops_before_preflight(self):
        self.data[self.endpoint]["head_sha"] = "e" * 40
        with patch.object(entry, "verify_specialty_inputs") as inner, self.assertRaises(auth.Hold):
            self.run_entry()
        inner.assert_not_called()

    def test_wrong_workflow_blob_stops_before_preflight(self):
        key = "/contents/" + auth.WORKFLOW_PATH + "?ref=" + self.pins["workflow_sha"]
        self.data[key]["sha"] = "a" * 40
        with patch.object(entry, "verify_specialty_inputs") as inner, self.assertRaises(auth.Hold):
            self.run_entry()
        inner.assert_not_called()

    def fixture_evidence(self):
        p = self.pins
        return entry.HostedInputEvidence(self.lease["run_id"], 1, p["workflow_sha"], p["execution_sha"],
                                        p["source_sha"], p["dependency_lock_sha256"],
                                        auth.digest(tool_fixture.BODY), tuple(sorted(tool_fixture.TOOLS.items())))

    def test_terminal_run_after_preflight_discards_evidence(self):
        def complete(*_a, **_k):
            self.data[self.endpoint]["status"] = "completed"
            return self.fixture_evidence()
        with patch.object(entry, "verify_specialty_inputs", side_effect=complete) as inner, self.assertRaises(auth.Hold):
            self.run_entry()
        inner.assert_called_once()

    def test_mismatched_output_is_not_forwarded(self):
        bad = replace(self.fixture_evidence(), execution_status="EXECUTED")
        with patch.object(entry, "verify_specialty_inputs", return_value=bad), self.assertRaisesRegex(auth.Hold, "result mismatch"):
            self.run_entry()
