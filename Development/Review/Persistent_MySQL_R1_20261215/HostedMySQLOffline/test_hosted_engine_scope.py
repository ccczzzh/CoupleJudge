"""New boundary tests only; every privileged filesystem/mount action mocked."""
from contextlib import ExitStack, contextmanager
import os
from pathlib import PurePosixPath
import unittest
from unittest.mock import Mock, patch

import hosted_engine_scope as scope
from authorization import Hold, STAGE
from test_hosted_tool_lock import bound_fixture, LOCK, MOUNT_DIGEST, BODY


G = dict(stage=STAGE, run_id="7", attempt=1, consumed=True, issued=1, expires=20,
         deadline_ns=10_000_000_000, deadline=10.0, grant_hash="a"*64,
         pins_hash="b"*64, plan_sha256="c"*64)
G, PINS = bound_fixture(G)
TARGET = "/run/cj-p026-7"
OUTSIDE = "/proc/17/root" + TARGET
ROOT = "10 1 0:1 / / rw - ext4 /dev/root rw"
PRIVATE = "11 10 0:2 / /run rw,nosuid,nodev - tmpfs tmpfs rw"
MOUNT = "12 11 0:3 / /run/cj-p026-7 rw,nosuid,nodev,noexec - tmpfs cj-p026-7 rw"


class MountChecks(unittest.TestCase):
    def test_exact_private_mount(self):
        scope._verify_mount(scope._mounts("\n".join((ROOT, PRIVATE, MOUNT))), TARGET, "cj-p026-7")

    def test_shared_or_slave_propagation_rejected(self):
        for prop in ("shared:3", "master:4"):
            with self.subTest(prop=prop), self.assertRaises(Hold):
                scope._private_cover(scope._mounts(ROOT + "\n" + PRIVATE.replace(" - ", " " + prop + " - ")), TARGET)

    def test_missing_noexec_wrong_source_or_ambiguous_mount(self):
        for row in (MOUNT.replace(",noexec", ""), MOUNT.replace("tmpfs cj-p026-7", "tmpfs another"), MOUNT + "\n" + MOUNT):
            with self.subTest(row=row), self.assertRaises(Hold):
                scope._verify_mount(scope._mounts(ROOT + "\n" + PRIVATE + "\n" + row), TARGET, "cj-p026-7")

    def test_lease_exact_consumed_stage_and_deadline(self):
        self.assertEqual(scope._lease_record(G), {k: v for k, v in G.items() if k not in ("consumed", "deadline")})
        for key, value in (("attempt", True), ("consumed", False), ("stage", "wrong"), ("deadline", 11.0), ("run_id", "../7"), ("grant_hash", "wrong")):
            with self.subTest(key=key), self.assertRaises(Hold):
                scope._lease_record({**G, key: value})

    def test_nonroot_stops_before_any_marker_or_mount(self):
        with patch.object(scope.os, "geteuid", return_value=1000), \
             patch.object(scope, "_marker_check") as marker, patch.object(scope.subprocess, "run") as mount:
            with self.assertRaises(Hold):
                with scope._prepare_private_endpoint(G, pins=PINS, dependency_lock=LOCK, backend_bytes=BODY):
                    self.fail("nonroot entered")
            marker.assert_not_called()
            mount.assert_not_called()


class SetupChecks(unittest.TestCase):
    def setUp(self):
        self.mounted = False
        self.outer_entries = []
        self.outer_ns = (1, 2)
        self.mkdir = Mock()
        self.marker = Mock()
        self.live = Mock()
        self.mount = Mock(side_effect=self.do_mount)
        self.identity = Mock(return_value=("mount-id",))
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)

        fixture = self

        class FakePath(PurePosixPath):
            def mkdir(self, *args, **kwargs):
                fixture.mkdir(str(self), *args, **kwargs)

            def iterdir(self):
                return iter(fixture.outer_entries if str(self) == OUTSIDE else [])

        @contextmanager
        def pinned(pid, start):
            self.assertEqual((pid, start), (17, 21))
            yield self.live

        def cookie(path):
            return {"/proc/self/ns/mnt": (1, 3), "/proc/17/ns/mnt": self.outer_ns,
                    "/proc/1/ns/mnt": (1, 1)}[str(path)]

        def root_dir(path, mode=None):
            return (2, 5) if str(path) == TARGET and self.mounted else (1, 4)

        for obj, attr, val in ((scope.os, "geteuid", lambda: 0), (scope.os, "getppid", lambda: 17),
                                (scope.time, "time", lambda: 2), (scope.time, "monotonic_ns", lambda: 2_000_000_000),
                                (scope, "Path", FakePath), (scope, "_cookie", cookie),
                                (scope, "_root_dir", root_dir), (scope, "process_start", lambda _: 21),
                                (scope, "_pinned_linux_process", pinned), (scope, "_marker_check", self.marker),
                                (scope, "_root_executable_identity", self.identity), (scope, "_mountinfo", self.rows), (scope.subprocess, "run", self.mount)):
            self.stack.enter_context(patch.object(obj, attr, val))

    def rows(self):
        return scope._mounts("\n".join((ROOT, PRIVATE, MOUNT) if self.mounted else (ROOT, PRIVATE)))

    def do_mount(self, *_args, **_kwargs):
        self.mounted = True

    def test_one_fixed_mount_and_retired_scope(self):
        with scope._prepare_private_endpoint(G, pins=PINS, dependency_lock=LOCK, backend_bytes=BODY) as (path, check):
            self.assertEqual(path, TARGET + "/e.sock")
            check()
        self.mkdir.assert_called_once_with(TARGET, mode=0o700, exist_ok=False)
        self.assertEqual(self.identity.call_count, 3)
        self.identity.assert_called_with("/usr/bin/mount", MOUNT_DIGEST)
        self.mount.assert_called_once_with(["/usr/bin/mount", "-t", "tmpfs", "-o",
            "mode=0700,uid=0,gid=0,nosuid,nodev,noexec,size=64k", "cj-p026-7", TARGET],
            check=True, timeout=5, stdin=scope.subprocess.DEVNULL, env={})
        with self.assertRaises(Hold):
            check()

    def test_mount_tool_drift_before_command(self):
        self.identity.side_effect = [("mount-id",), ("different",)]
        with self.assertRaises(Hold), scope._prepare_private_endpoint(G, pins=PINS, dependency_lock=LOCK, backend_bytes=BODY):
            self.fail()
        self.mount.assert_not_called()

    def test_mount_tool_drift_after_command_preserves_scope(self):
        self.identity.side_effect = [("mount-id",), ("mount-id",), ("different",)]
        with self.assertRaises(Hold), scope._prepare_private_endpoint(G, pins=PINS, dependency_lock=LOCK, backend_bytes=BODY):
            self.fail()
        self.mount.assert_called_once()

    def test_same_namespace_rejected_before_mutation(self):
        self.outer_ns = (1, 3)
        with self.assertRaises(Hold):
            with scope._prepare_private_endpoint(G, pins=PINS, dependency_lock=LOCK, backend_bytes=BODY):
                self.fail("shared namespace entered")
        self.mkdir.assert_not_called()
        self.mount.assert_not_called()

    def test_marker_failure_rejected_before_mutation(self):
        self.marker.side_effect = Hold("marker rejected")
        with self.assertRaises(Hold):
            with scope._prepare_private_endpoint(G, pins=PINS, dependency_lock=LOCK, backend_bytes=BODY):
                self.fail("bad marker")
        self.mkdir.assert_not_called()
        self.mount.assert_not_called()

    def test_outside_entry_invalidates_scope(self):
        with self.assertRaises(Hold):
            with scope._prepare_private_endpoint(G, pins=PINS, dependency_lock=LOCK, backend_bytes=BODY):
                self.outer_entries.append("unexpected.sock")
        self.mount.assert_called_once()

    def test_mount_failure_does_not_retry_or_cleanup(self):
        self.mount.side_effect = scope.subprocess.TimeoutExpired("mount", 5)
        with self.assertRaises(Hold):
            with scope._prepare_private_endpoint(G, pins=PINS, dependency_lock=LOCK, backend_bytes=BODY):
                self.fail("mount unknown")
        self.mount.assert_called_once()
        self.mkdir.assert_called_once()
