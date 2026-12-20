"""Only synthetic GETs and mocked peer connections; never dispatch real Engine writes."""
from contextlib import contextmanager
from threading import Thread
import unittest
from unittest.mock import Mock, patch

import hosted_engine_scope as scope
from authorization import Hold
from transport import Operation, plan_hash
from test_scoped_observation import PIN, LEASE, GET, FakeSocket, response


class WriterTests(unittest.TestCase):
    def setUp(self):
        self.child = object()
        self.check = Mock()
        self.writer = scope._HostedWriter(PIN, self.child, LEASE, self.check)

    def claim(self):
        self.writer.claim(PIN, self.child, LEASE)

    def test_only_one_controller_claim(self):
        self.claim()
        with self.assertRaises(Hold):
            self.claim()
        with self.assertRaises(Hold), self.writer.connection():
            self.fail()

    def test_wrong_child_or_lease_is_terminal(self):
        with self.assertRaises(Hold):
            self.writer.claim(PIN, object(), LEASE)
        with self.assertRaises(Hold):
            self.claim()
        other = scope._HostedWriter(PIN, self.child, LEASE, self.check)
        with self.assertRaises(Hold):
            other.claim(PIN, self.child, dict(LEASE, grant_hash="e"*64))
        with self.assertRaises(Hold):
            other.claim(PIN, self.child, LEASE)

    def test_one_connection_at_a_time_successive_owner(self):
        self.claim()
        for _ in range(2):
            with self.writer.connection():
                self.writer()
        self.writer.retire()
        with self.assertRaises(Hold), self.writer.connection():
            self.fail()

    def test_reentrant_connection_poisons_outer_even_if_caught(self):
        self.claim()
        with self.assertRaises(Hold), self.writer.connection():
            with self.assertRaises(Hold), self.writer.connection():
                self.fail()
        with self.assertRaises(Hold), self.writer.connection():
            self.fail()

    def test_foreign_thread_rejected_and_poisons_active_owner(self):
        self.claim()
        errors = []
        entered = []

        def foreign():
            try:
                with self.writer.connection():
                    entered.append(True)
            except Hold as exc:
                errors.append(str(exc))

        with self.assertRaises(Hold), self.writer.connection():
            thread = Thread(target=foreign)
            thread.start()
            thread.join(timeout=2)
            self.assertFalse(thread.is_alive())
        self.assertEqual(len(errors), 1)
        self.assertEqual(entered, [])
        with self.assertRaises(Hold):
            self.writer()

    def test_foreign_process_rejected_before_lock_or_callback(self):
        with patch.object(scope.os, "getpid", return_value=-1):
            with self.assertRaises(Hold), self.writer.connection():
                self.fail()
        self.check.assert_not_called()
        self.claim()

    def test_failure_inside_connection_never_releases_for_retry(self):
        self.claim()
        with self.assertRaises(OSError), self.writer.connection():
            raise OSError("unknown")
        with self.assertRaises(Hold), self.writer.connection():
            self.fail()

    def test_scope_check_failure_poisons_route(self):
        self.claim()
        self.check.side_effect = Hold("scope drift")
        with self.assertRaises(Hold), self.writer.connection():
            self.fail()
        self.check.side_effect = None
        with self.assertRaises(Hold), self.writer.connection():
            self.fail()


class HostedRouteTests(unittest.TestCase):
    def setUp(self):
        self.child = object()

    def test_duplicate_controller_cannot_connect_or_reuse_first(self):
        writer = scope._HostedWriter(PIN, self.child, LEASE, Mock())
        with patch.object(scope.os,"geteuid",return_value=0), patch.object(scope,"_marker_check"), \
             patch.object(scope, "_connect_hosted_peer") as connect:
            first = scope._hosted_observations(PIN,self.child,LEASE,[GET],None,writer)
            with self.assertRaises(Hold):
                scope._hosted_observations(PIN,self.child,LEASE,[GET],None,writer)
            with self.assertRaises(Hold):
                first.step(GET.name)
            connect.assert_not_called()

    def test_plain_callable_cannot_claim_hosted_route(self):
        with patch.object(scope.os,"geteuid",return_value=0), patch.object(scope,"_marker_check") as marker:
            with self.assertRaises(Hold):
                scope._hosted_observations(PIN,self.child,LEASE,[GET],None,Mock())
            marker.assert_not_called()

    def test_connection_error_closes_writer_and_transport_without_retry(self):
        writer = scope._HostedWriter(PIN, self.child, LEASE, Mock())
        with patch.object(scope.os,"geteuid",return_value=0), patch.object(scope,"_marker_check"), \
             patch.object(scope.time,"monotonic",return_value=1), \
             patch.object(scope, "_connect_hosted_peer",side_effect=OSError("lost")) as connect:
            tx = scope._hosted_observations(PIN,self.child,LEASE,[GET],None,writer)
            with self.assertRaises(OSError):
                tx.step(GET.name)
            with self.assertRaises(Hold):
                tx.step(GET.name)
            with self.assertRaises(Hold):
                writer()
            connect.assert_called_once()
            self.assertTrue(tx.closed)

    def test_post_still_disallowed_even_with_correct_plan(self):
        post = Operation("create","POST","/volumes/create",b"{}",201,"offline-resource")
        lease = dict(LEASE,plan_sha256=plan_hash([post]))
        writer = scope._HostedWriter(PIN,self.child,lease,Mock())
        with patch.object(scope.os,"geteuid",return_value=0), patch.object(scope,"_marker_check"), \
             patch.object(scope,"_connect_hosted_peer") as connect:
            with self.assertRaises(Hold):
                scope._hosted_observations(PIN,self.child,lease,[post],None,writer)
            with self.assertRaises(Hold):
                writer()
            connect.assert_not_called()

    def test_retired_writer_does_not_dial(self):
        writer = scope._HostedWriter(PIN,self.child,LEASE,Mock())
        with patch.object(scope.os,"geteuid",return_value=0), patch.object(scope,"_marker_check"), \
             patch.object(scope.time,"monotonic",return_value=1), patch.object(scope,"_connect_hosted_peer") as connect:
            tx = scope._hosted_observations(PIN,self.child,LEASE,[GET],None,writer)
            writer.retire()
            with self.assertRaises(Hold):
                tx.step(GET.name)
            connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
