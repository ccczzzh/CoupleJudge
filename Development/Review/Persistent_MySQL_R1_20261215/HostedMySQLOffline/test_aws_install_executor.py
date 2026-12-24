"""Targeted offline executor tests; no host command or guard write executed."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import aws_install_executor as e
import aws_install_no_start as n
from authorization import Hold, digest
from test_aws_install_no_start import preflight_fixture, guard_fixture, post_fixture


class FakeHost:
    """Only test adapter. No command execution; calls recorded in memory."""

    def __init__(self, preflight, fail=None):
        self.events = []
        self.preflight = preflight
        self.fail = fail
        self.stage = None

    def capture_preflight(self, plan):
        self.events.append("preflight")
        if self.fail == "preflight":
            return preflight_fixture("8" * 64, "9" * 64)
        return self.preflight

    def require_original_window(self, plan):
        self.events.append("deadline")

    def create_stage_exclusive(self, path, bundle):
        self.events.append(("stage", path))
        self.stage = bundle

    def read_stage(self, path):
        self.events.append(("read_stage", path))
        if self.fail == "stage":
            return e.Bundle((b"bad", *self.stage.contents[1:]))
        return self.stage

    def create_regular_exclusive(self, path, data, mode):
        self.events.append(("file", path, data, mode))
        if self.fail == "existing":
            raise Hold("existing exact path")

    def create_directory_exclusive(self, path, mode):
        self.events.append(("directory", path, mode))

    def create_symlink_exclusive(self, path, target):
        self.events.append(("mask", path, target))

    def reassert_owned_mask_or_create_absent(self, path, target):
        self.events.append(("remask", path, target))

    def before_command(self, phase, command):
        self.events.append(("before", phase))

    def run_fixed(self, command):
        self.events.append(("run", command.argv))
        if self.fail == "simulation" and "--simulate" in command.argv:
            return e.CommandResult(1, b"partial", b"failure")
        if self.fail == "install" and command.argv[:2] == ("/usr/bin/dpkg", "--install"):
            return e.CommandResult(3, b"partial install", b"failure")
        return e.CommandResult(command.expected_exit, b"output", b"")

    def preserve(self, phase, command, result):
        self.events.append(("preserve", phase, result.exit_code, result.original_stdout))

    def after_command(self, phase, command):
        self.events.append(("after", phase))

    def capture_guard(self, plan):
        self.events.append("guard")
        result = guard_fixture(plan)
        if self.fail == "guard":
            result["paths"][n.MARKER_PATH]["mode"] = 0o777
        return result

    def require_exact_simulation(self, plan, result):
        self.events.append("simulation-check")
        if self.fail == "extra":
            raise Hold("unexpected simulation package")

    def consume_install_approval(self, plan):
        self.events.append("consume")
        if self.fail == "approval":
            raise Hold("installation approval missing")

    def begin_interval_capture(self, plan):
        self.events.append("begin")

    def require_interval_no_start(self, plan):
        self.events.append("interval")
        if self.fail == "interval":
            raise Hold("observed start")

    def require_same_guard_protection(self, plan):
        self.events.append("protection")
        if self.fail == "protection":
            raise Hold("guard changed during installation")

    def capture_post(self, plan):
        self.events.append("post")
        return post_fixture(plan)

    def preserve_final(self, plan, post):
        self.events.append(("final", post.kind, post.installation_status))


class ExecutorTests(unittest.TestCase):
    def setUp(self):
        # Public tests use synthetic harmless short bytes, not real debs.
        # Exact real fixed package literals exercised by separate local
        # original-bundle verification recorded in developer evidence.
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "bundle"
        self.path.mkdir(mode=0o700)
        self.addCleanup(self._make_writable)
        self.data = tuple((p.package + "\n").encode() for p in n.PACKAGES)
        pins = tuple(replace(p, size=len(d), sha256=digest(d))
                     for p, d in zip(n.PACKAGES, self.data))
        self.patch = patch.object(n, "PACKAGES", pins)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        for pin, data in zip(pins, self.data):
            path = self.path / pin.filename
            path.write_bytes(data)
            path.chmod(0o400)
        self.path.chmod(0o500)
        self.preflight = preflight_fixture()

    def _make_writable(self):
        self.path.chmod(0o700)

    def _run(self, failure=None):
        host = FakeHost(self.preflight, failure)
        with patch.object(e, "_trusted_ingress", return_value=host):
            with self.assertRaises(Hold):
                e.execute_installation(self.preflight, self.path)
        return host.events

    def test_public_real_entry_and_direct_filesystem_always_hold(self):
        with patch.object(e, "verify_bundle") as verify:
            with self.assertRaisesRegex(Hold, "trusted actual installer"):
                e.execute_installation(object(), object())
            verify.assert_not_called()
        with self.assertRaisesRegex(Hold, "trusted root filesystem"):
            e._FixedRootFiles()
        with patch.object(e.os, "open") as opening:
            with self.assertRaisesRegex(Hold, "trusted root filesystem"):
                e._write_exclusive(-1, "forbidden", b"x", 0o400)
            opening.assert_not_called()

    def test_actual_bundle_reads_exact_bytes_and_denies_writable_extra(self):
        self.assertEqual(e.verify_bundle(self.path).contents, self.data)
        first = self.path / n.PACKAGES[0].filename
        first.chmod(0o600)
        with self.assertRaises(Hold):
            e.verify_bundle(self.path)
        first.chmod(0o400)
        self.path.chmod(0o700)
        (self.path / "unapproved.deb").touch()
        self.path.chmod(0o500)
        with self.assertRaises(Hold):
            e.verify_bundle(self.path)

    def test_bundle_denies_symlink_and_same_size_tamper(self):
        first = self.path / n.PACKAGES[0].filename
        self.path.chmod(0o700)
        first.unlink()
        target = Path(self.temp.name) / "replacement"
        target.write_bytes(self.data[0])
        target.chmod(0o400)
        first.symlink_to(target)
        self.path.chmod(0o500)
        with self.assertRaises(Hold):
            e.verify_bundle(self.path)
        self.path.chmod(0o700)
        first.unlink()
        first.write_bytes(b"x" * len(self.data[0]))
        first.chmod(0o400)
        self.path.chmod(0o500)
        with self.assertRaises(Hold):
            e.verify_bundle(self.path)

    def test_bundle_directory_symlink_and_hardlink_rejected(self):
        link = Path(self.temp.name) / "alias"
        link.symlink_to(self.path, target_is_directory=True)
        with self.assertRaises(Hold):
            e.verify_bundle(link)
        first = self.path / n.PACKAGES[0].filename
        hard = Path(self.temp.name) / "hard"
        hard.hardlink_to(first)
        with self.assertRaises(Hold):
            e.verify_bundle(self.path)

    def test_transaction_exact_guard_order_and_commands(self):
        events = self._run()
        runs = [x[1] for x in events if isinstance(x, tuple) and x[0] == "run"]
        self.assertEqual(runs, [c.argv for c in e._fixed_commands()])
        self.assertEqual(len(runs), 65)
        self.assertEqual([x for x in events if isinstance(x, tuple) and x[0] == "mask"],
                         [("mask", path, "/dev/null") for path in n.MASK_PATHS])
        self.assertEqual([x for x in events if isinstance(x, tuple) and x[0] == "remask"],
                         [("remask", path, "/dev/null") for path in n.MASK_PATHS])
        self.assertLess(events.index("consume"), events.index("begin"))
        self.assertLess(events.index("interval"), events.index(("run", runs[-2])))
        self.assertEqual(events[-1], ("final", "POST_SHAPE_ONLY", "HOLD"))
        for cmd in e._fixed_commands():
            self.assertEqual(cmd.environment, e.ENVIRONMENT)
            self.assertLessEqual(cmd.timeout_seconds, 60)
            self.assertNotIn("DPKG_ROOT", dict(cmd.environment))
            self.assertFalse(set(cmd.argv) & {"--force", "--now", "stop", "restart"}
                             and cmd.argv[0] == "/usr/bin/systemctl")

    def test_drift_and_existing_guard_stop_before_install(self):
        for fail in ("preflight", "stage", "existing", "guard"):
            with self.subTest(fail=fail):
                events = self._run(fail)
                self.assertNotIn("consume", events)
                self.assertNotIn("begin", events)
                self.assertFalse(any(isinstance(x, tuple) and x[0] == "run"
                                     and x[1][:2] == ("/usr/bin/dpkg", "--install")
                                     for x in events))

    def test_simulation_or_authorization_failure_no_install(self):
        for fail in ("simulation", "extra", "approval"):
            with self.subTest(fail=fail):
                events = self._run(fail)
                self.assertNotIn("begin", events)
                self.assertNotIn("interval", events)
                self.assertFalse(any(isinstance(x, tuple) and x[0] == "run"
                                     and x[1][:2] == ("/usr/bin/dpkg", "--install")
                                     for x in events))
                if fail == "simulation":
                    self.assertIn(("preserve", "simulation", 1, b"partial"), events)

    def test_install_or_interval_failure_preserves_no_cleanup_or_retry(self):
        for fail in ("install", "interval", "protection"):
            with self.subTest(fail=fail):
                events = self._run(fail)
                self.assertIn("consume", events)
                self.assertEqual(sum(isinstance(x, tuple) and x[0] == "run"
                                     and x[1][:2] == ("/usr/bin/dpkg", "--install")
                                     for x in events), 1)
                self.assertFalse(any(isinstance(x, tuple) and x[0] == "remask"
                                     for x in events))
                self.assertNotIn("post", events)
                if fail == "install":
                    self.assertIn(("preserve", "install", 3, b"partial install"), events)

    def test_no_generic_command_dispatch(self):
        host = FakeHost(self.preflight)
        unknown = e.Command(("/bin/sh", "-c", "echo unknown"), 0)
        with self.assertRaisesRegex(Hold, "unknown command"):
            e._command(host, unknown, "test")
        self.assertEqual(host.events, [])
