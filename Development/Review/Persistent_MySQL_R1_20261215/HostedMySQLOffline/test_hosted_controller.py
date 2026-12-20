"""Read-only hosted controller handoff, using historical synthetic allocation fixtures."""
from contextlib import contextmanager, ExitStack
import unittest
from unittest.mock import Mock, patch

import authorization as a
import controller_helper as cj
import hosted_engine_scope as scope
import transport as tr
import trusted_helper as th
from test_controller_helper import Harness
from test_offline import authorize, FakeSocket, response, RID, h

PIN = tr.Generation(f"/run/cj-p026-{RID}/e.sock", 1, 2, 3, 4)


class HostedControllerTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(scope.os, "geteuid", return_value=0))
        self.stack.enter_context(patch.object(scope.time, "monotonic", return_value=1))
        self.stack.enter_context(patch.object(scope, "_marker_check"))
        self.harness = Harness()
        self.pins = self.harness.f[1]
        record = authorize(self.harness.f)
        self.lease = dict(record, consumed=True, deadline=record["deadline_ns"]/1e9)
        self.child = object()
        self.writer = scope._HostedWriter(PIN, self.child, self.lease, Mock())
        self.slots = tr.IdentitySlots(PIN, RID, self.lease["plan_sha256"])
        self.allocation = th.AllocationReceipts(PIN, RID, self.pins)
        for slot in cj.SLOTS:
            identifier, witness, raw = self.harness.allocate_receipt(slot)
            self.allocation.accept(slot, raw)
            self.slots.bind(slot, identifier, dict(witness, engine=PIN))
        self.dials = []
        self.tx = None

        @contextmanager
        def peer(pin, child, deadline, guard, *, request_check):
            slot = cj.SLOTS[len(self.dials)]
            s = FakeSocket(response(a.canonical(self.harness.rows[slot])))
            self.dials.append(s)
            wrapped = scope._CheckedObservationPeer(s, guard, deadline, request_check)
            try:
                yield wrapped
                wrapped.finish()
            finally:
                wrapped.retire()
                s.close()

        self.stack.enter_context(patch.object(scope, "_connect_hosted_peer", peer))
        original = scope._hosted_observations
        def observed(*args, **kwargs):
            self.tx = original(*args, **kwargs)
            return self.tx
        self.stack.enter_context(patch.object(scope, "_hosted_observations", observed))

    def run_candidate(self):
        return cj._collect_hosted_controller(generation=PIN, child=self.child, lease=self.lease,
            pins=self.pins, slots=self.slots, allocation=self.allocation, writer=self.writer)

    def test_fixed_controller_to_existing_helper_collector(self):
        result = self.run_candidate()
        self.assertEqual(result, {
            "kind":"HOSTED_READ_ONLY_INSPECT_ONLY", "run_id":RID,
            "observation_sha256":a.digest(a.canonical(self.harness.rows)),
            "allocation_provenance":"NOT_ESTABLISHED", "phase":"NOT_EXECUTED",
            "runtime_authorization":"HOLD"})
        self.assertEqual(len(self.dials), 4)
        self.assertTrue(all(s.closed and len(s.sends)==1 and s.sends[0].startswith(b"GET ") for s in self.dials))
        self.assertTrue(self.tx.closed)
        self.assertEqual(self.allocation._stage, 0)
        self.assertIsNone(self.allocation._pair)
        with self.assertRaises(a.Hold):
            self.allocation.project_pair(self.tx, Mock(), self.pins)
        with self.assertRaises(a.Hold):
            self.run_candidate()
        self.assertEqual(len(self.dials), 4)

    def test_changed_pins_reject_before_any_connection(self):
        self.pins["helper_config"] = "sha256:"+h("9")
        with self.assertRaises(a.Hold):
            self.run_candidate()
        self.assertEqual(self.dials, [])
        with self.assertRaises(a.Hold):
            self.writer()

    def test_workflow_binding_mismatch_reject_before_any_connection(self):
        self.lease["workflow_sha"] = "e"*40
        with self.assertRaises(a.Hold):
            self.run_candidate()
        self.assertEqual(self.dials, [])

    def test_missing_or_mismatched_slot_reject_before_any_connection(self):
        self.slots._values["S"] = h("9")
        with self.assertRaises(a.Hold):
            self.run_candidate()
        self.assertEqual(self.dials, [])

    def test_wrong_allocator_pins_reject_before_any_connection(self):
        self.allocation._pins_hash = h("9")
        with self.assertRaises(a.Hold):
            self.run_candidate()
        self.assertEqual(self.dials, [])

    def test_wrong_inspected_resource_stops_and_no_phase(self):
        self.harness.rows["S"]["Id"] = h("9")
        with self.assertRaises(a.Hold):
            self.run_candidate()
        self.assertEqual(len(self.dials), 1)
        self.assertTrue(self.tx.closed)
        self.assertEqual(self.allocation._stage, 0)
        with self.assertRaises(a.Hold):
            self.writer()


class HostedClassificationTests(unittest.TestCase):
    def tx(self):
        lease = {"run_id":RID, "attempt":1, "consumed":True, "deadline":10,
                 "plan_sha256":tr.plan_hash(cj.PLAN)}
        return tr.BoundTransport(PIN,cj.PLAN,lease,None,lambda:1,connection_scope=Mock())

    def test_contextual_exec_classification_rejected(self):
        tx = self.tx()
        with self.assertRaisesRegex(a.Hold, "fixture-only"):
            tx._finish_exec(h("a"),b"",b"",a.canonical({"ID":h("a"),"Running":False,"ExitCode":0}))
        self.assertTrue(tx.closed)
        self.assertIsNone(tx.exec_evidence)

    def test_contextual_phase_rejected_before_ipc_or_receipt(self):
        tx = self.tx()
        phase = th.LocalPhase()
        phase.channel.exchange = Mock()
        receipt = Mock()
        with self.assertRaisesRegex(a.Hold,"fixture-only"):
            phase.run(transport=tx,allocation=None,pair=None,fence=None,proof=None,key=None,
                      target=None,lease=None,source_sha=None,backend_sha256=None,phase=None,
                      now=None,receipt_factory=receipt)
        phase.channel.exchange.assert_not_called()
        receipt.assert_not_called()
        self.assertTrue(tx.closed)


if __name__ == "__main__":
    unittest.main()
