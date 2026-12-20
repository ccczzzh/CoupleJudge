"""Synthetic local payload only, with no actual grant, Docker or source execution."""
import os
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import hosted_engine_scope as scope
from authorization import Hold, canonical, digest
from mutation_recipe import HostedAllocationRecipe
from source_input import stage_hosted_source_at
from test_engine_lifecycle import Scenario
from test_hosted_tool_lock import BODY, LOCK, SOURCE_SHA, bound_fixture


class HostedSourceTests(unittest.TestCase):
    def setUp(self):
        self.pins = Scenario().pins
        self.pins.update(source_sha=SOURCE_SHA, dependency_lock_sha256=digest(LOCK))
        self.recipe = HostedAllocationRecipe(self.pins, BODY)
        self.pins["mutation_recipe_sha256"] = self.recipe.sha256
        self.lease, _ = bound_fixture()
        self.lease.update(workflow_sha=self.pins["workflow_sha"], execution_sha=self.pins["execution_sha"],
                          plan_sha256=self.pins["plan_sha256"], pins_hash=digest(canonical(self.pins)),
                          mutation_recipe_sha256=self.recipe.sha256)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        (self.path/"payload").write_bytes(BODY)
        self.fd = os.open(self.path, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, self.fd)
        marker = patch.object(scope, "_marker_check")
        self.marker = marker.start()
        self.addCleanup(marker.stop)

    def stage(self, basename="payload", **overrides):
        args = dict(lease=self.lease, pins=self.pins, dependency_lock=LOCK, recipe=self.recipe)
        args.update(overrides)
        return stage_hosted_source_at(self.fd, basename, **args)

    def test_immutable_payload_and_same_consumed_lock(self):
        got = self.stage()
        self.assertIs(type(got), bytes)
        self.assertEqual(got, BODY)
        self.assertEqual(self.marker.call_count, 2)
        (self.path/"payload").write_bytes(b"changed")
        self.assertEqual(scope._bound_runner_tools(scope._lease_record(self.lease), self.pins, LOCK, got),
                         scope._bound_runner_lock(scope._lease_record(self.lease), self.pins, LOCK)["tools"])
        with self.assertRaises(Hold):
            self.stage()

    def test_recipe_mismatch_before_file_read(self):
        other = HostedAllocationRecipe(self.pins, b"other")
        with patch("source_input.stage_source_at") as read, self.assertRaises(Hold):
            self.stage(recipe=other)
        read.assert_not_called()

    def test_symlink_rejected_by_existing_adapter(self):
        (self.path/"link").symlink_to("payload")
        with self.assertRaises(Hold):
            self.stage("link")

    def test_marker_drift_after_read_no_payload_returned(self):
        self.marker.side_effect = [None, Hold("marker drift")]
        with self.assertRaises(Hold):
            self.stage()

    def test_wrong_lock_before_read(self):
        with patch("source_input.stage_source_at") as read, self.assertRaises(Hold):
            self.stage(dependency_lock=b"wrong")
        read.assert_not_called()

    def test_lock_and_recipe_digest_both_required(self):
        # A separately pinned inconsistent payload must not satisfy recipe.
        bad = b"other"
        from test_hosted_tool_lock import TOOLS
        lock = canonical({"schema": "CJ_P026_HOSTED_RUNNER_INPUTS_V2", "tools": TOOLS,
                          "source": {"commit": SOURCE_SHA, "sha256": digest(bad)}})
        pins = {**self.pins, "dependency_lock_sha256": digest(lock)}
        recipe = HostedAllocationRecipe(pins, BODY)
        pins["mutation_recipe_sha256"] = recipe.sha256
        lease = {**self.lease, "pins_hash": digest(canonical(pins)), "mutation_recipe_sha256": recipe.sha256}
        (self.path/"payload").write_bytes(bad)
        with self.assertRaises(Hold):
            self.stage(pins=pins, lease=lease, dependency_lock=lock, recipe=recipe)
