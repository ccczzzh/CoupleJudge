"""Check-to-send tests for a nonactivated GET route: no real Engine mutation."""
from contextlib import contextmanager, ExitStack
import unittest
from unittest.mock import Mock, patch

import hosted_engine_scope as scope
import transport as tr
from authorization import Hold
from test_scoped_observation import PIN, LEASE, GET, FakeSocket, response

OP = tr.Operation("inspect", "GET", "/containers/@S@/json", b"", 200, "observe")
ID_A = "a"*64
ID_B = "b"*64


class HostedSendBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(scope.os, "geteuid", return_value=0))
        self.marker = self.stack.enter_context(patch.object(scope, "_marker_check"))
        self.stack.enter_context(patch.object(scope.time, "monotonic", return_value=1))
        self.child = object()
        self.lease = dict(LEASE, plan_sha256=tr.plan_hash([OP]))
        self.slots = tr.IdentitySlots(PIN, self.lease["run_id"], self.lease["plan_sha256"])
        self.slots.bind("S", ID_A, dict(id=ID_A, slot="S", engine=PIN, run_id=self.lease["run_id"],
            plan_sha256=self.lease["plan_sha256"], ownership_verified=True))
        self.writer = scope._HostedWriter(PIN, self.child, self.lease, Mock())
        self.s = FakeSocket(response(b"{}"))
        self.dials = 0
        self.on_connect = lambda: None
        self.on_close = lambda: None
        self.peer_check = Mock()

        @contextmanager
        def peer(pin, child, deadline, scope_check, *, request_check):
            self.dials += 1
            self.on_connect()
            guard = scope._CheckedObservationPeer(self.s, self.peer_check, deadline, request_check)
            try:
                yield guard
                guard.finish()
            finally:
                guard.retire()
                self.s.close()
            self.on_close()

        self.stack.enter_context(patch.object(scope, "_connect_hosted_peer", peer))
        self.tx = scope._hosted_observations(PIN, self.child, self.lease, [OP], self.slots, self.writer)

    def assert_terminal(self, *, sent):
        with self.assertRaises(Hold):
            self.tx.step(OP.name)
        self.assertTrue(self.tx.closed)
        self.assertEqual(self.tx.pos, 0)
        self.assertEqual(len(self.s.sends), sent)
        self.assertEqual(self.dials, 1)
        with self.assertRaises(Hold):
            self.tx.step(OP.name)
        with self.assertRaises(Hold):
            self.writer()
        self.assertEqual(self.dials, 1)

    def test_exact_resolved_wire_and_single_dial(self):
        self.assertEqual(self.tx.step(OP.name), b"{}")
        self.assertEqual(self.s.sends, [tr._observation_wire(self.slots.resolve(OP))])
        self.assertEqual(self.dials, 1)
        self.assertEqual(self.tx.pos, 1)
        self.peer_check.assert_called_once()

    def test_slot_changed_during_connect_no_send(self):
        self.on_connect = lambda: self.slots._values.update(S=ID_B)
        self.assert_terminal(sent=0)

    def test_lease_changed_during_connect_no_send(self):
        self.on_connect = lambda: self.tx.lease.update(grant_hash="e"*64)
        self.assert_terminal(sent=0)

    def test_plan_changed_during_connect_no_send(self):
        self.on_connect = lambda: setattr(self.tx, "ops", (GET,))
        self.assert_terminal(sent=0)

    def test_peer_check_failure_prevents_bytes(self):
        self.peer_check.side_effect = Hold("peer drift")
        self.assert_terminal(sent=0)

    def test_marker_failure_at_send_boundary_prevents_bytes(self):
        self.on_connect = lambda: setattr(self.marker, "side_effect", Hold("marker drift"))
        self.assert_terminal(sent=0)

    def test_slot_changed_before_peer_close_returns_no_response(self):
        self.on_close = lambda: self.slots._values.update(S=ID_B)
        self.assert_terminal(sent=1)

    def test_slot_changed_during_response_returns_no_response(self):
        recv = self.s.recv
        def changed(count):
            self.slots._values.update(S=ID_B)
            return recv(count)
        self.s.recv = changed
        self.assert_terminal(sent=1)


class PeerEmissionTests(unittest.TestCase):
    def test_boot_probe_cannot_send_any_bytes(self):
        s = FakeSocket()
        peer = scope._CheckedObservationPeer(s, Mock(), 10, None)
        with self.assertRaises(Hold):
            peer.sendall(b"GET")
        with self.assertRaises(Hold):
            peer.finish()
        self.assertEqual(s.sends, [])

    def test_second_send_terminal_and_not_forwarded(self):
        s = FakeSocket()
        check = Mock()
        with patch.object(scope.time,"monotonic",return_value=1):
            peer = scope._CheckedObservationPeer(s, Mock(), 10, check)
            peer.sendall(b"first")
            with self.assertRaises(Hold):
                peer.sendall(b"second")
            with self.assertRaises(Hold):
                peer.finish()
        check.assert_called_once_with(b"first")
        self.assertEqual(s.sends, [b"first"])

    def test_expiry_after_final_checks_no_send(self):
        s = FakeSocket()
        with patch.object(scope.time,"monotonic",return_value=10):
            peer = scope._CheckedObservationPeer(s, Mock(), 10, Mock())
            with self.assertRaises(Hold):
                peer.sendall(b"GET")
        self.assertEqual(s.sends, [])

    def test_rejected_wire_never_forwarded(self):
        s = FakeSocket()
        peer = scope._CheckedObservationPeer(s, Mock(), 10, Mock(side_effect=Hold("wire mismatch")))
        with self.assertRaises(Hold):
            peer.sendall(b"POST")
        self.assertEqual(s.sends, [])

    def test_retired_peer_no_send_or_read(self):
        s = FakeSocket()
        peer = scope._CheckedObservationPeer(s, Mock(), 10, Mock())
        peer.retire()
        with self.assertRaises(Hold):
            peer.sendall(b"GET")
        with self.assertRaises(Hold):
            peer.recv(1)
        self.assertEqual(s.sends, [])


if __name__ == "__main__":
    unittest.main()
