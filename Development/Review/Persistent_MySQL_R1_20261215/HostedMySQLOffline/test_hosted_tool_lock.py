"""Synthetic lock hashes only; no runner tool is read or executed."""
import unittest
from unittest.mock import Mock, patch
import hosted_engine_scope as scope
from authorization import PINS, Hold, canonical, digest
from test_scoped_observation import LEASE as ORIGINAL_LEASE, PIN

DIGEST = "f" * 64
MOUNT_DIGEST = "e" * 64
BODY = b"synthetic backend"
SOURCE_SHA = "3"*40
TOOLS = {"/usr/bin/dockerd": DIGEST, "/usr/bin/mount": MOUNT_DIGEST,
         "/usr/bin/containerd": "a"*64, "/usr/bin/containerd-shim-runc-v2": "b"*64,
         "/usr/bin/runc": "c"*64}
LOCK = canonical({"schema": "CJ_P026_HOSTED_RUNNER_INPUTS_V2", "tools": TOOLS,
                  "source": {"commit": SOURCE_SHA, "sha256": digest(BODY)}})


def bound_fixture(lease=ORIGINAL_LEASE, lock=LOCK):
    pins = dict.fromkeys(PINS, "synthetic")
    pins.update(workflow_sha="1"*40, execution_sha="2"*40, source_sha=SOURCE_SHA,
                plan_sha256=lease["plan_sha256"], stage=lease["stage"],
                dependency_lock_sha256=digest(lock))
    return {**lease, "pins_hash": digest(canonical(pins)),
            "workflow_sha": pins["workflow_sha"], "execution_sha": pins["execution_sha"]}, pins


class ToolLockTests(unittest.TestCase):
    def verify(self, lease, pins, lock):
        return scope._bound_runner_lock(scope._lease_record(lease), pins, lock)["tools"]

    def test_exact_consumed_pin_binding(self):
        lease, pins = bound_fixture()
        self.assertEqual(self.verify(lease, pins, LOCK),
                         TOOLS)

    def test_substituted_lock_or_pins_fail(self):
        lease, pins = bound_fixture()
        with self.assertRaises(Hold):
            self.verify(lease, pins, LOCK.replace(b"f"*64, b"a"*64))
        with self.assertRaises(Hold):
            self.verify(lease, {**pins, "actor": "replacement"}, LOCK)

    def test_receipt_workflow_execution_plan_and_recipe_drift_fail(self):
        lease, pins = bound_fixture()
        for field in ("workflow_sha", "execution_sha", "plan_sha256", "mutation_recipe_sha256"):
            with self.subTest(field=field), self.assertRaises(Hold):
                self.verify({**lease, field: "d"*64}, pins, LOCK)

    def test_malformed_even_if_hash_pinned(self):
        for lock in (LOCK+b"\n", b"opaque-historical-lock",
                     LOCK.replace(b"/usr/bin/mount", b"/tmp/mount"),
                     LOCK.replace(b'"schema":', b'"schema":"duplicate","schema":'),
                     LOCK.replace(b"e"*64, b"E"*64),
                     canonical({"schema": "CJ_P026_HOSTED_DIRECT_TOOLS_V1",
                                "tools": {"/usr/bin/dockerd": DIGEST}})):
            lease, pins = bound_fixture(lock=lock)
            with self.subTest(lock=lock), self.assertRaises(Hold):
                self.verify(lease, pins, lock)

    def test_optional_recipe_binding(self):
        lease, pins = bound_fixture()
        pins["mutation_recipe_sha256"] = "a"*64
        lease.update(pins_hash=digest(canonical(pins)), mutation_recipe_sha256="a"*64)
        self.assertEqual(self.verify(lease, pins, LOCK)["/usr/bin/dockerd"], DIGEST)

    def test_bad_lock_before_privileged_scope_or_launch(self):
        lease, pins = bound_fixture()
        with patch.object(scope.os, "geteuid", return_value=0), \
             patch.object(scope, "_marker_check") as marker, \
             patch.object(scope.Path, "mkdir") as mkdir, \
             patch.object(scope.subprocess, "run") as mount, \
             patch.object(scope.subprocess, "Popen") as popen:
            with self.assertRaises(Hold), scope._prepare_private_endpoint(
                    lease, pins=pins, dependency_lock=b"wrong", backend_bytes=BODY):
                self.fail()
            with self.assertRaises(Hold), scope._launch_hosted_child(
                    lease, PIN.path, Mock(), pins=pins, dependency_lock=b"wrong", backend_bytes=BODY):
                self.fail()
            for action in (marker, mkdir, mount, popen):
                action.assert_not_called()

    def test_source_payload_wrong_even_with_valid_lock(self):
        lease, pins = bound_fixture()
        for payload in (b"wrong", b"", bytearray(BODY)):
            with self.subTest(payload=payload), self.assertRaises(Hold):
                scope._bound_runner_tools(scope._lease_record(lease), pins, LOCK, payload)
        self.assertEqual(scope._bound_runner_tools(scope._lease_record(lease), pins, LOCK, BODY), TOOLS)

    def test_legacy_direct_lock_and_missing_transitive_fail(self):
        for lock in (canonical({"schema": "CJ_P026_HOSTED_DIRECT_TOOLS_V1",
                                "tools": {"/usr/bin/dockerd": DIGEST, "/usr/bin/mount": MOUNT_DIGEST}}),
                     canonical({"schema": "CJ_P026_HOSTED_RUNNER_INPUTS_V2",
                                "tools": {k:v for k,v in TOOLS.items() if k!="/usr/bin/runc"},
                                "source": {"commit": SOURCE_SHA, "sha256": digest(BODY)}})):
            lease, pins = bound_fixture(lock=lock)
            with self.assertRaises(Hold):
                self.verify(lease, pins, lock)

    def test_source_commit_mismatch_even_if_lock_hash_matches(self):
        lock = LOCK.replace(SOURCE_SHA.encode(), b"4"*40)
        lease, pins = bound_fixture(lock=lock)
        with self.assertRaises(Hold):
            self.verify(lease, pins, lock)

    def test_unlisted_tool_rejected_before_open(self):
        with patch("builtins.open") as opened, self.assertRaises(Hold):
            scope._root_executable_identity("/tmp/dockerd", DIGEST)
        opened.assert_not_called()
