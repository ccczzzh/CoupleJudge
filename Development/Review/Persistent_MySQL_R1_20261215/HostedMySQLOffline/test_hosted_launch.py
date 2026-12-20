"""Launch adapter tests: all privileged actions and Engine connections mocked."""
from contextlib import contextmanager, ExitStack
from types import SimpleNamespace
import stat
import unittest
from unittest.mock import Mock, patch, mock_open

import hosted_engine_scope as scope
from authorization import Hold
from test_scoped_observation import PIN
from test_hosted_tool_lock import bound_fixture, LOCK, DIGEST, BODY, TOOLS

LEASE, PINS = bound_fixture()
FILE = SimpleNamespace(st_dev=11, st_ino=12, st_mode=stat.S_IFREG | 0o755,
                       st_uid=0, st_size=42, st_mtime_ns=31, st_ctime_ns=32)
SIG = scope._file_signature(FILE)
SOCKET = SimpleNamespace(st_dev=1, st_ino=2, st_mode=stat.S_IFSOCK | 0o600, st_uid=0)


class LaunchTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.child = Mock(pid=3)
        self.child.poll.return_value = None
        self.guard = Mock()
        self.launch = Mock(return_value=self.child)
        self.dir = Mock(return_value=(6, 7))
        self.marker = Mock()
        self.no_daemon = Mock()
        self.identity = Mock(return_value=SIG)
        self.chmod = Mock()
        self.mkdir = Mock()
        self.lstat = Mock(side_effect=lambda p: FILE if str(p) in TOOLS else SOCKET)
        self.transitive_identity = Mock(return_value=SIG)
        self.stat = Mock(return_value=FILE)
        self.cookie = Mock(return_value=(8, 9))
        self.probe = Mock()
        self.live = Mock()

        @contextmanager
        def pinned(pid, start):
            self.assertEqual((pid, start), (3, 4))
            yield self.live

        @contextmanager
        def peer(pin, child, deadline, check):
            self.probe(pin, child, deadline)
            check()
            yield object()
            check()

        for obj, attr, value in (
            (scope.os, "geteuid", lambda: 0), (scope, "_marker_check", self.marker),
            (scope, "_no_existing_daemon", self.no_daemon), (scope, "_dockerd_identity", self.identity),
            (scope, "_root_executable_identity", self.transitive_identity), (scope, "_root_dir", self.dir), (scope.Path, "mkdir", self.mkdir),
            (scope.Path, "open", mock_open()), (scope.os.path, "lexists", lambda _: False),
            (scope.subprocess, "Popen", self.launch), (scope, "process_start", lambda _: 4),
            (scope, "_pinned_linux_process", pinned), (scope, "_connect_hosted_peer", peer),
            (scope.os, "lstat", self.lstat), (scope.os, "stat", self.stat),
            (scope.os, "chmod", self.chmod), (scope, "_cookie", self.cookie),
            (scope.time, "monotonic", lambda: 1)
        ):
            self.stack.enter_context(patch.object(obj, attr, value))

    def candidate(self, endpoint=PIN.path):
        return scope._launch_hosted_child(LEASE, endpoint, self.guard, pins=PINS, dependency_lock=LOCK, backend_bytes=BODY)

    def test_fixed_launch_and_pre_api_peer_handoff(self):
        with self.candidate() as (pin, child, check):
            self.assertEqual(pin, PIN)
            self.assertIs(child, self.child)
            check()
        with self.assertRaises(Hold):
            check()
        self.launch.assert_called_once()
        argv, = self.launch.call_args.args
        self.assertEqual(argv, [
            "/usr/bin/dockerd", "--config-file", "/run/cj-p026-engine-7/daemon.json",
            "--host", "unix:///run/cj-p026-7/e.sock", "--pidfile", "/run/cj-p026-engine-7/engine.pid",
            "--data-root", "/run/cj-p026-engine-7/data", "--exec-root", "/run/cj-p026-engine-7/run",
            "--storage-driver", "vfs", "--bridge", "none", "--iptables=false",
            "--ip6tables=false", "--ip-forward=false", "--ip-masq=false",
            "--userland-proxy=false", "--group", "root"])
        self.assertEqual(self.launch.call_args.kwargs["umask"], 0o077)
        self.probe.assert_called_once_with(PIN, self.child, 10.0)
        self.mkdir.assert_called_once_with(mode=0o700, exist_ok=False)
        self.child.terminate.assert_not_called()

    def test_wrong_endpoint_never_launches(self):
        with self.assertRaises(Hold), self.candidate("/run/docker.sock"):
            self.fail()
        self.launch.assert_not_called()
        self.mkdir.assert_not_called()

    def test_existing_daemon_stops_before_allocation(self):
        self.no_daemon.side_effect = Hold("existing")
        with self.assertRaises(Hold), self.candidate():
            self.fail()
        self.mkdir.assert_not_called()
        self.launch.assert_not_called()

    def test_duplicate_work_dir_stops_before_launch(self):
        self.mkdir.side_effect = FileExistsError()
        with self.assertRaises(Hold), self.candidate():
            self.fail()
        self.launch.assert_not_called()

    def test_executable_pin_drift_stops_before_launch(self):
        self.identity.side_effect = [SIG, ("other",)]
        with self.assertRaises(Hold), self.candidate():
            self.fail()
        self.launch.assert_not_called()

    def test_transitive_digest_drift_stops_before_launch(self):
        self.transitive_identity.side_effect = [SIG, SIG, SIG, ("changed",)]
        with self.assertRaises(Hold), self.candidate():
            self.fail()
        self.launch.assert_not_called()

    def test_transitive_node_drift_after_launch_stops_before_dial(self):
        self.lstat.side_effect = lambda p: (
            SimpleNamespace(**{**vars(FILE), "st_ino":99}) if str(p)=="/usr/bin/runc"
            else FILE if str(p) in TOOLS else SOCKET)
        with self.assertRaises(Hold), self.candidate():
            self.fail()
        self.probe.assert_not_called()

    def test_process_executable_mismatch_stops_before_chmod_or_dial(self):
        self.stat.return_value = SimpleNamespace(**{**vars(FILE), "st_ino": 99})
        with self.assertRaises(Hold), self.candidate():
            self.fail()
        self.chmod.assert_not_called()
        self.probe.assert_not_called()
        self.launch.assert_called_once()

    def test_socket_cookie_drift_stops_before_dial(self):
        changed = SimpleNamespace(**{**vars(SOCKET), "st_ino": 55})
        self.lstat.side_effect = lambda p: FILE if str(p) in TOOLS else (
            changed if self.chmod.called else SOCKET)
        with self.assertRaises(Hold), self.candidate():
            self.fail()
        self.probe.assert_not_called()

    def test_failed_peer_is_terminal_single_attempt(self):
        self.probe.side_effect = Hold("peer mismatch")
        with self.assertRaises(Hold), self.candidate():
            self.fail()
        self.launch.assert_called_once()
        self.probe.assert_called_once()
        self.child.terminate.assert_not_called()

    def test_namespace_drift_after_handoff_fails_closed(self):
        with self.assertRaises(Hold), self.candidate():
            self.cookie.side_effect = [(9, 9), (8, 8)]
        self.launch.assert_called_once()


class BinaryCheckTests(unittest.TestCase):
    def test_digest_mismatch(self):
        with patch.object(scope, "_root_dir"), patch("builtins.open", mock_open()), \
             patch.object(scope.os, "fstat", return_value=FILE), \
             patch.object(scope.hashlib, "file_digest", return_value=Mock(hexdigest=lambda: "0"*64)):
            with self.assertRaisesRegex(Hold, "digest mismatch"):
                scope._dockerd_identity(DIGEST)

    def test_node_replacement_after_hash(self):
        new = SimpleNamespace(**{**vars(FILE), "st_ino": 99})
        with patch.object(scope, "_root_dir"), patch("builtins.open", mock_open()), \
             patch.object(scope.os, "fstat", return_value=FILE), \
             patch.object(scope.os, "lstat", return_value=new), \
             patch.object(scope.hashlib, "file_digest", return_value=Mock(hexdigest=lambda: DIGEST)):
            with self.assertRaisesRegex(Hold, "direct tool drift"):
                scope._dockerd_identity(DIGEST)


class CompositionTests(unittest.TestCase):
    def test_launch_and_observation_share_private_scope(self):
        order = []
        child, tx, guard, launch_guard, operations, slots = (object() for _ in range(6))

        @contextmanager
        def private(lease, *, pins, dependency_lock, backend_bytes):
            self.assertEqual((pins, dependency_lock, backend_bytes), (PINS, LOCK, BODY))
            self.assertIs(lease, LEASE)
            order.append("scope-enter")
            yield PIN.path, guard
            order.append("scope-exit")

        @contextmanager
        def launch(lease, endpoint, scope_check, *, pins, dependency_lock, backend_bytes):
            self.assertEqual((lease, endpoint, scope_check, pins, dependency_lock, backend_bytes), (LEASE, PIN.path, guard, PINS, LOCK, BODY))
            order.append("launch-enter")
            yield PIN, child, launch_guard
            order.append("launch-exit")

        with patch.object(scope, "_prepare_private_endpoint", private), \
             patch.object(scope, "_launch_hosted_child", launch), \
             patch.object(scope, "_hosted_observations", return_value=tx) as observe:
            with scope._hosted_launch_observations(LEASE, operations, slots, pins=PINS, dependency_lock=LOCK, backend_bytes=BODY) as actual:
                self.assertIs(actual, tx)
                order.append("inside")
            observe.assert_called_once_with(PIN, child, LEASE, operations, slots, launch_guard)
        self.assertEqual(order, ["scope-enter", "launch-enter", "inside", "launch-exit", "scope-exit"])

    def test_scope_failure_never_starts_or_observes(self):
        with patch.object(scope, "_prepare_private_endpoint", side_effect=Hold("scope")), \
             patch.object(scope, "_launch_hosted_child") as launch, \
             patch.object(scope, "_hosted_observations") as observe:
            with self.assertRaises(Hold), scope._hosted_launch_observations(LEASE, [], None, pins=PINS, dependency_lock=LOCK, backend_bytes=BODY):
                self.fail()
            launch.assert_not_called()
            observe.assert_not_called()


if __name__ == "__main__":
    unittest.main()
