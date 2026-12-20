"""Context-bound observation tests; no real Engine dial or privileged action."""
from contextlib import ExitStack, contextmanager
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import hosted_engine_scope as scope
import transport as tr
from authorization import Hold, STAGE
from test_offline import FakeSocket, GET, response


PIN = tr.Generation("/run/cj-p026-7/e.sock", 1, 2, 3, 4)
LEASE = {"stage": STAGE, "run_id": "7", "attempt": 1, "consumed": True,
         "issued": 1, "expires": 20, "deadline_ns": 10_000_000_000, "deadline": 10.0,
         "grant_hash": "a"*64, "pins_hash": "b"*64, "plan_sha256": tr.plan_hash([GET])}


class ScopedTransportTests(unittest.TestCase):
    def tx(self, entry, connector=None):
        return tr.BoundTransport(PIN, [GET], LEASE, connector, lambda: 1, connection_scope=entry)

    def test_scope_exit_precedes_result_and_cursor(self):
        s = FakeSocket(response(b"{}"))
        seen = []

        @contextmanager
        def ctx(g, deadline):
            seen.append((g, deadline))
            yield s
            self.assertEqual(tx.pos, 0)
            self.assertEqual(tx.outcome, "UNKNOWN_NO_RETRY")
            s.close()

        tx = self.tx(ctx)
        self.assertEqual(tx.step("info"), b"{}")
        self.assertEqual((tx.pos, tx.outcome), (1, "RESPONSE_RECEIVED_UNVERIFIED"))
        self.assertEqual(seen, [(PIN, 10.0)])
        self.assertTrue(s.closed)

    def test_final_scope_failure_is_terminal_no_result_or_advance(self):
        s = FakeSocket(response(b"{}"))
        calls = []

        @contextmanager
        def ctx(*_):
            calls.append(1)
            try:
                yield s
                raise Hold("identity drift")
            finally:
                s.close()

        tx = self.tx(ctx)
        with self.assertRaisesRegex(Hold, "identity drift"):
            tx.step("info")
        self.assertEqual((tx.pos, tx.outcome, tx.closed), (0, "UNKNOWN_NO_RETRY", True))
        with self.assertRaises(Hold):
            tx.step("info")
        self.assertEqual(calls, [1])
        self.assertTrue(s.closed)

    def test_suppressed_incomplete_response_still_rejects(self):
        s = FakeSocket(loss=True)

        @contextmanager
        def ctx(*_):
            try:
                yield s
            except OSError:
                pass
            finally:
                s.close()

        tx = self.tx(ctx)
        with self.assertRaises(Hold):
            tx.step("info")
        self.assertEqual((tx.pos, tx.outcome, tx.closed), (0, "UNKNOWN_NO_RETRY", True))

    def test_no_dual_route_or_write_route(self):
        with self.assertRaises(Hold):
            self.tx(Mock(), connector=Mock())
        op = tr.Operation("write", "POST", "/volumes/create", b"{}", 201, "create")
        with self.assertRaises(Hold):
            tr.BoundTransport(PIN, [op], dict(LEASE, plan_sha256=tr.plan_hash([op])),
                None, lambda: 1, connection_scope=Mock())

    def test_ordinary_socket_close_failure_is_terminal(self):
        s = FakeSocket(response(b"{}"))
        s.close = Mock(side_effect=OSError("close unknown"))
        tx = tr.BoundTransport(PIN, [GET], LEASE, lambda *_:s, lambda:1)
        with self.assertRaises(OSError):
            tx.step("info")
        self.assertEqual((tx.pos, tx.outcome, tx.closed), (0, "UNKNOWN_NO_RETRY", True))


class HostedAdapterTests(unittest.TestCase):
    def test_constructed_route_uses_real_adapter_seam_only_inside_step(self):
        s = FakeSocket(response(b"{}"))
        entered = []
        child = object()

        @contextmanager
        def peer(pin, ch, deadline, scope_check, *, request_check):
            entered.append((pin, ch, deadline, scope_check))
            try:
                yield scope._CheckedObservationPeer(s, scope_check, deadline, request_check)
            finally:
                s.close()

        guard = scope._HostedWriter(PIN, child, LEASE, Mock())
        with patch.object(scope.os, "geteuid", return_value=0), patch.object(scope, "_marker_check"), \
             patch.object(scope, "_connect_hosted_peer", peer), patch.object(scope.time, "monotonic", return_value=1):
            tx = scope._hosted_observations(PIN, child, LEASE, [GET], None, guard)
            self.assertEqual(entered, [])
            self.assertEqual(tx.step("info"), b"{}")
            self.assertEqual(entered, [(PIN, child, 10.0, guard)])
            self.assertTrue(s.closed)

    def test_lease_path_mismatch_rejects_before_marker_or_dial(self):
        with patch.object(scope.os, "geteuid", return_value=0), patch.object(scope, "_marker_check") as marker:
            writer = scope._HostedWriter(PIN, object(), LEASE, Mock())
            with self.assertRaises(Hold):
                scope._hosted_observations(tr.Generation("/run/cj-p026-8/e.sock",1,2,3,4),
                    object(), LEASE, [GET], None, writer)
            marker.assert_not_called()

    def test_peer_scope_spans_connect_and_response(self):
        class Child:
            pid = 3
            def poll(self): return None

        order = []
        s = FakeSocket(response(b"{}"))
        def mark(label): return lambda *a, **k: order.append(label)

        @contextmanager
        def pinned(*_):
            order.append("pin-open")
            yield mark("pin-check")
            order.append("pin-close")

        @contextmanager
        def bound(pin, child, con, *, deadline):
            self.assertIs(con, s)
            order.append("bound-open")
            try:
                yield mark("peer-check")
            finally:
                con.close()
                order.append("bound-close")

        def connect(*a, **k):
            order.append("connect")
            return s

        with ExitStack() as stack:
            for obj, attr, val in ((scope.subprocess,"Popen",Child), (scope.os,"geteuid",lambda:0),
                (scope,"_pinned_linux_process",pinned), (scope,"_root_dir",Mock()),
                (scope.os,"lstat",lambda _:SimpleNamespace(st_mode=stat.S_IFSOCK|0o600,st_uid=0)),
                (scope,"observe_endpoint",mark("observe")), (scope,"open_peer",connect),
                (scope,"_bind_launched_peer",bound), (scope.time,"monotonic",lambda:1)):
                stack.enter_context(patch.object(obj,attr,val))
            wire = tr._observation_wire(GET)
            def verify_wire(actual):
                self.assertEqual(actual, wire)
                order.append("request-check")
            with scope._connect_hosted_peer(PIN,Child(),10,mark("scope-check"),
                                            request_check=verify_wire) as conn:
                self.assertIs(type(conn), scope._CheckedObservationPeer)
                order.append("request-scope")
                conn.sendall(wire)
            self.assertEqual(s.sends, [wire])
        self.assertEqual(order,["pin-open","scope-check","pin-check","observe","connect","bound-open",
            "scope-check","peer-check","pin-check","request-scope",
            "scope-check","peer-check","pin-check","request-check",
            "scope-check","peer-check","pin-check","bound-close","pin-close"])
        self.assertTrue(s.closed)
