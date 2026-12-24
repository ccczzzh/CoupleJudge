"""New cross-component tests; synthetic receipts, fixed archived source/OCI bytes.

Provide the already-reviewed #105 backend tar via CJ_P026_BACKEND_ARCHIVE.
The test deliberately refuses missing/changed input; no network, untar, DB,
Docker, AWS, service, grant operation or old test-suite invocation.
"""
import os
from pathlib import Path
import unittest
from copy import deepcopy

from authorization import Hold, canonical, digest, json_object
from aws_engine_adapter import host_operations
from aws_install_no_start import prepare_installation, installation_manifest_sha256
from aws_mysql_identity import BACKEND_SHA256, BACKEND_ARCHIVE_BYTES, SOURCE_SHA, MYSQL_ARCHIVE_SHA256, IMAGE_MANIFEST, IMAGE_CONFIG
from aws_offline_integration import assemble_review, activate_live
from transport import plan_hash
from test_aws_authorization import fixture_pins, fixture_request, fixture_receipts, NOW, MONO
from test_aws_engine_adapter import GEN
from test_aws_install_no_start import preflight_fixture


class AwsOfflineIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(os.environ["CJ_P026_BACKEND_ARCHIVE"])
        if not path.is_file() or path.stat().st_size != BACKEND_ARCHIVE_BYTES:
            raise RuntimeError("fixed prior reviewed backend archive required")
        cls.backend = path.read_bytes()
        if digest(cls.backend) != BACKEND_SHA256:
            raise RuntimeError("fixed prior reviewed backend archive hash mismatch")
        here = Path(__file__).resolve().parent
        cls.manifest = (here / "AWS_MYSQL_MANIFEST.json").read_bytes()
        cls.config = (here / "AWS_MYSQL_CONFIG.json").read_bytes()

    def setup_pair(self):
        source = preflight_fixture(window_binding_sha256="1"*64, capture_sha256="2"*64)
        recovery = preflight_fixture(window_binding_sha256="3"*64, capture_sha256="4"*64)
        pins = fixture_pins(source_sha=SOURCE_SHA, backend_sha256=BACKEND_SHA256,
            image_manifest=IMAGE_MANIFEST, image_config=IMAGE_CONFIG,
            mysql_archive_sha256=MYSQL_ARCHIVE_SHA256,
            installation_manifest_sha256=installation_manifest_sha256(),
            source_install_plan_sha256=prepare_installation(source).plan_sha256,
            recovery_install_plan_sha256=prepare_installation(recovery).plan_sha256,
            source_plan_sha256=plan_hash(host_operations("source")),
            recovery_plan_sha256=plan_hash(host_operations("recovery")))
        return pins, source, recovery

    def invoke(self, pins, source, recovery, **overrides):
        raw, review, owner = fixture_receipts(fixture_request(pins))
        inputs = dict(request_raw=raw, expected_pins_raw=canonical(pins),
                      review_raw=canonical(review), owner_raw=canonical(owner),
                      source_generation=GEN, recovery_generation=GEN,
                      backend_bytes=self.backend, manifest_raw=self.manifest,
                      config_raw=self.config, source_install_evidence=source,
                      recovery_install_evidence=recovery, now=NOW, monotonic_ns=MONO)
        inputs.update(overrides)
        return assemble_review(**inputs)

    def test_fixed_bytes_and_distinct_review_plans_stay_hold(self):
        pins, source, recovery = self.setup_pair()
        out = json_object(self.invoke(pins, source, recovery))
        self.assertEqual(out["kind"], "CJ_P026_AWS_OFFLINE_INTEGRATION_ONLY_V1")
        self.assertEqual(out["runtime_authorization"], "HOLD")
        self.assertEqual(out["installation_status"], "HOLD")
        self.assertEqual(out["migration_execution"], "NOT_EXECUTED")
        self.assertEqual(out["phase"], "NOT_EXECUTED")
        self.assertEqual(out["allocation_provenance"], "NOT_ESTABLISHED")
        for k in ("backend_sha256", "installation_manifest_sha256",
                  "source_install_plan_sha256", "recovery_install_plan_sha256"):
            self.assertEqual(out[k], pins[k])
        self.assertNotEqual(out["source_mysql_plan_sha256"], out["recovery_mysql_plan_sha256"])
        with self.assertRaises(Hold):
            activate_live(out)

    def test_reapproved_but_mismatched_static_or_host_install_plan_rejected(self):
        pins, source, recovery = self.setup_pair()
        for field in ("installation_manifest_sha256", "source_install_plan_sha256", "recovery_install_plan_sha256"):
            with self.subTest(field=field), self.assertRaises(Hold):
                self.invoke(dict(pins, **{field:"f"*64}), source, recovery)

    def test_swap_or_alias_install_observations_rejected(self):
        pins, source, recovery = self.setup_pair()
        with self.assertRaises(Hold):
            self.invoke(pins, recovery, source)
        with self.assertRaises(Hold):
            self.invoke(dict(pins, recovery_install_plan_sha256=pins["source_install_plan_sha256"]), source, source)
        capture_alias = deepcopy(recovery)
        capture_alias["capture_sha256"] = source["capture_sha256"]
        with self.assertRaises(Hold):
            self.invoke(dict(pins, recovery_install_plan_sha256=prepare_installation(capture_alias).plan_sha256), source, capture_alias)

    def test_new_oci_pins_cannot_be_substituted_by_old_or_unbound_identity(self):
        pins, source, recovery = self.setup_pair()
        for field, value in (("image_manifest", "sha256:"+"a"*64),
                             ("image_config", "sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b"),
                             ("mysql_archive_sha256", "a"*64)):
            with self.subTest(field=field), self.assertRaises(Hold):
                self.invoke(dict(pins, **{field:value}), source, recovery)
        with self.assertRaises(Hold):
            self.invoke(pins, source, recovery, manifest_raw=self.manifest+b" ")

    def test_backend_hash_and_phase_route_required(self):
        pins, source, recovery = self.setup_pair()
        with self.assertRaises(Hold):
            self.invoke(pins, source, recovery, backend_bytes=self.backend+b"!")
        with self.assertRaises(Hold):
            self.invoke(dict(pins, source_sha="a"*40), source, recovery)
        with self.assertRaises(Hold):
            self.invoke(dict(pins, source_plan_sha256=pins["recovery_plan_sha256"]), source, recovery)


if __name__ == "__main__":
    unittest.main()
