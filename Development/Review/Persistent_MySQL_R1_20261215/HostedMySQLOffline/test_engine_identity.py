import stat
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from authorization import Hold
from transport import Generation
from engine_identity import activate_live, bind_fixture, observe_endpoint


class EngineIdentityTests(unittest.TestCase):
    def setUp(self):
        self.pin = Generation("/run/cj-p026-test/engine.sock", 1, 2, 8, 42)
        self.directory = SimpleNamespace(st_mode=stat.S_IFDIR | 0o700, st_uid=0, st_dev=1, st_ino=3)
        self.socket = SimpleNamespace(st_mode=stat.S_IFSOCK | 0o600, st_uid=0, st_dev=1, st_ino=2)
        self.con = Mock()
        self.con.getsockopt.return_value = struct.pack("3i", 8, 0, 0)
        self.factory = Mock(return_value=self.con)

    def lstat(self, path):
        return self.socket if path == self.pin.path else self.directory

    def bind(self):
        return bind_fixture(self.pin, lstat=self.lstat, process_start=lambda _: 42,
                            socket_factory=self.factory, deadline=5, clock=lambda: 1)

    def test_exact_pin_and_peer(self):
        self.assertIs(self.bind(), self.con)
        self.con.connect.assert_called_once_with(self.pin.path)

    def test_unsafe_parent_never_connects(self):
        self.directory.st_mode |= 0o020
        with self.assertRaises(Hold):
            self.bind()
        self.factory.assert_not_called()

    def test_peer_mismatch_closes(self):
        self.con.getsockopt.return_value = struct.pack("3i", 9, 0, 0)
        with self.assertRaises(Hold):
            self.bind()
        self.con.close.assert_called_once()

    def test_generation_and_live_hold(self):
        with self.assertRaises(Hold):
            observe_endpoint(self.pin, lstat=self.lstat, process_start=lambda _: 43)
        with self.assertRaises(Hold):
            activate_live()


    def test_unsafe_socket_never_constructs_or_connects(self):
        self.socket.st_mode |= 0o020
        with self.assertRaises(Hold):
            self.bind()
        self.factory.assert_not_called()
        self.con.connect.assert_not_called()
