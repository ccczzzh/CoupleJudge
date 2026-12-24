"""Targeted new adapter tests; no existing Hosted or real Engine suites rerun."""
from dataclasses import replace
import unittest
from unittest.mock import patch

from authorization import Hold, digest
from controller_helper import PLAN, REV9, REV10
from transport import Generation, Operation, plan_hash
from test_aws_authorization import fixture_pins, evaluate, NOW, MONO
import aws_engine_adapter as aws

PAYLOAD=b"synthetic source archive placeholder"
GEN=Generation("/run/cj-p026-review/e.sock", 1, 100, 24, 42)


def fixture_pinned():
    return fixture_pins(backend_sha256=digest(PAYLOAD),
        source_plan_sha256=plan_hash(aws.host_operations("source")),
        recovery_plan_sha256=plan_hash(aws.host_operations("recovery")))


def bind(c=None, **kwargs):
    values = dict(source_generation=GEN,recovery_generation=GEN,backend_bytes=PAYLOAD,
                  now=NOW,monotonic_ns=MONO)
    values.update(kwargs)
    return aws.bind_candidate(evaluate(fixture_pinned()) if c is None else c, **values)


class AwsAdapterTests(unittest.TestCase):
    def test_controller_templates_partition_without_mutation_or_fake_run(self):
        p=bind()
        self.assertEqual(p.source.operations+p.recovery.operations,PLAN)
        self.assertEqual([x.name for x in p.source.operations],["S","S_HELPER"])
        self.assertEqual([x.name for x in p.recovery.operations],["T","T_HELPER"])
        self.assertTrue(all(x.method=="GET" and x.phase=="observe" for x in PLAN))
        self.assertEqual((p.source.phase_revision,p.recovery.phase_revision),(REV9,REV10))
        self.assertEqual(p.runtime_authorization,"HOLD")
        self.assertEqual(p.allocation_provenance,"NOT_ESTABLISHED")
        self.assertEqual(p.phase,"NOT_EXECUTED")
        self.assertFalse(hasattr(p,"run_id"))
        self.assertFalse(hasattr(p,"lease"))
        with self.assertRaises(Hold):
            aws.activate_live(p)

    def test_same_local_numbers_are_not_same_remote_generation_identity(self):
        p=bind()
        self.assertEqual(p.source.generation,p.recovery.generation)
        self.assertNotEqual(p.source.host_pin_sha256,p.recovery.host_pin_sha256)
        self.assertNotEqual(p.source.binding_sha256,p.recovery.binding_sha256)

    def test_original_deadline_never_extended(self):
        c=evaluate(fixture_pinned())
        # Clock drift: recomputed wall-based deadline could be later. Original caps it.
        p=bind(c, now=NOW, monotonic_ns=MONO+123)
        self.assertEqual(p.deadline_ns,c.deadline_ns)
        with self.assertRaises(Hold):
            bind(c,monotonic_ns=c.deadline_ns)

    def test_source_plan_and_payload_mismatch(self):
        p=fixture_pinned()
        with self.assertRaises(Hold):
            bind(evaluate(dict(p,source_plan_sha256=p["recovery_plan_sha256"])))
        with self.assertRaises(Hold):
            bind(backend_bytes=PAYLOAD+b"!")

    def test_generation_shape_rejected_and_local_activation_unavailable(self):
        for g in (replace(GEN,path="/var/run/docker.sock"),replace(GEN,uid=False),
                  replace(GEN,start=0),{"path":GEN.path}):
            with self.subTest(g=g), self.assertRaises(Hold):
                bind(recovery_generation=g)

    def test_tampered_binding_rejected_without_authority(self):
        c=evaluate(fixture_pinned())
        for corrupt in (replace(c,consumed=True),replace(c,runtime_authorization="PASS"),
                        replace(c,once_key="f"*64),replace(c,request_sha256="0"*64)):
            with self.subTest(kind=corrupt.kind), self.assertRaises(Hold):
                bind(corrupt)

    def test_template_drift_cannot_expand_get_allowlist(self):
        bad = (Operation("S","POST","/containers/@S@/json",b"",200,"observe"), *PLAN[1:])
        with patch.object(aws,"PLAN",bad), self.assertRaises(Hold):
            aws.host_operations("source")


if __name__ == "__main__":
    unittest.main()
