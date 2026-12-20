"""Targeted handoff tests; no real Engine, root process, socket connect or requests."""
from contextlib import ExitStack, contextmanager
import socket
import stat
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import engine_identity as identity
from authorization import Hold
from transport import Generation


class Child:
    pid = 17
    poll = lambda self: None


class Connection:
    family = socket.AF_UNIX

    def __init__(self, path):
        self.fileno = Mock(return_value=8)
        self.getpeername = Mock(return_value=path)
        self.getsockopt = Mock(side_effect=lambda _, option, *args:
            socket.SOCK_STREAM if option == socket.SO_TYPE else struct.pack("3i", 17, 0, 0))
        self.close = Mock()
        self.connect = Mock()
        self.sendall = Mock()


class LaunchedPeerTests(unittest.TestCase):
    def setUp(self):
        self.pin = Generation("/run/cj-p026-7/e.sock", 1, 3, 17, 21)
        self.child = Child()
        self.con = Connection(self.pin.path)
        self.root = SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_uid=0, st_dev=1, st_ino=1)
        self.parent = SimpleNamespace(st_mode=stat.S_IFDIR | 0o700, st_uid=0, st_dev=1, st_ino=2)
        self.endpoint = SimpleNamespace(st_mode=stat.S_IFSOCK | 0o600, st_uid=0, st_dev=1, st_ino=3)
        self.handle = SimpleNamespace(st_mode=stat.S_IFSOCK | 0o600, st_dev=2, st_ino=9)
        self.live = Mock()
        self.now = Mock(return_value=1)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)

        @contextmanager
        def pinned(pid, start):
            self.assertEqual((pid, start), (17, 21))
            yield self.live

        def lstat(path):
            return {"/run": self.root, "/run/cj-p026-7": self.parent,
                    self.pin.path: self.endpoint}[path]

        for target, name, value in (
            (identity.subprocess, "Popen", Child), (identity.socket, "socket", Connection),
            (identity.os, "geteuid", lambda: 0), (identity.os, "lstat", lstat),
            (identity.os, "fstat", lambda _: self.handle),
            (identity.os, "get_inheritable", lambda _: False),
            (identity, "process_start", lambda _: 21),
            (identity, "_pinned_linux_process", pinned),
            (identity.time, "monotonic", self.now),
        ):
            self.stack.enter_context(patch.object(target, name, value))

    def bind(self):
        return identity._bind_launched_peer(self.pin, self.child, self.con, deadline=10)

    def assert_closed_without_dispatch(self):
        self.con.close.assert_called_once_with()
        self.con.connect.assert_not_called()
        self.con.sendall.assert_not_called()

    def test_same_connection_guard_and_scope_retirement(self):
        with self.bind() as check:
            check()
        with self.assertRaises(Hold):
            check()
        self.assertEqual(self.live.call_count, 6)
        self.assert_closed_without_dispatch()

    def test_rejects_nonroot_launcher(self):
        with patch.object(identity.os, "geteuid", return_value=1000):
            with self.assertRaises(Hold):
                with self.bind():
                    self.fail("untrusted launcher")
        self.assert_closed_without_dispatch()

    def test_child_mismatch_rejected(self):
        self.child.pid = 18
        with self.assertRaises(Hold):
            with self.bind():
                self.fail("wrong child")
        self.assert_closed_without_dispatch()

    def test_root_private_directory_and_socket_modes(self):
        self.endpoint.st_mode = stat.S_IFSOCK | 0o660
        with self.assertRaises(Hold):
            with self.bind():
                self.fail("shared endpoint")
        self.assert_closed_without_dispatch()

    def test_peer_drift_at_scope_exit_rejects_result(self):
        with self.assertRaises(Hold):
            with self.bind():
                self.con.getsockopt.side_effect = lambda *_: struct.pack("3i", 18, 0, 0)
        self.assert_closed_without_dispatch()

    def test_handle_replaced_before_final_check(self):
        with self.assertRaises(Hold):
            with self.bind():
                self.handle = SimpleNamespace(st_mode=stat.S_IFSOCK | 0o600, st_dev=2, st_ino=10)
        self.assert_closed_without_dispatch()

    def test_deadline_at_final_check(self):
        with self.assertRaises(Hold):
            with self.bind():
                self.now.return_value = 10
        self.assert_closed_without_dispatch()

    def test_process_exit_invalidates_final_check(self):
        with self.assertRaises(Hold):
            with self.bind():
                self.child.poll = lambda: 0
        self.assert_closed_without_dispatch()

    def test_caller_exception_closes_without_dispatch(self):
        with self.assertRaisesRegex(RuntimeError, "caller stopped"):
            with self.bind():
                raise RuntimeError("caller stopped")
        self.assert_closed_without_dispatch()
