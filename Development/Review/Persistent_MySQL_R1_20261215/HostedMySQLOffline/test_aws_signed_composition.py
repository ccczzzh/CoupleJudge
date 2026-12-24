"""Targeted composition tests using fixed reviewed source/OCI bytes, synthetic keys/ledger."""
from dataclasses import replace
from pathlib import Path
import tempfile
import os
import unittest
from unittest.mock import patch

from authorization import Hold,digest,json_object
from aws_engine_adapter import host_operations
from aws_install_no_start import prepare_installation,installation_manifest_sha256
from aws_mysql_identity import BACKEND_SHA256,BACKEND_ARCHIVE_BYTES,SOURCE_SHA,MYSQL_ARCHIVE_SHA256,IMAGE_MANIFEST,IMAGE_CONFIG
from transport import plan_hash
from test_aws_authorization import fixture_pins
from test_aws_engine_adapter import GEN
from test_aws_install_no_start import preflight_fixture
from test_aws_signature_verifier import signed_fixture
from test_aws_once_ledger import ledger_fixture
from aws_once_ledger import RECORD_FILE
import aws_signed_composition as composition


class AwsSignedCompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=Path(os.environ["CJ_P026_BACKEND_ARCHIVE"])
        if not path.is_file() or path.stat().st_size != BACKEND_ARCHIVE_BYTES:
            raise RuntimeError("fixed prior reviewed backend archive required")
        cls.backend=path.read_bytes()
        if digest(cls.backend)!=BACKEND_SHA256:
            raise RuntimeError("fixed prior reviewed backend archive hash mismatch")
        here=Path(__file__).resolve().parent
        cls.manifest=(here/"AWS_MYSQL_MANIFEST.json").read_bytes()
        cls.config=(here/"AWS_MYSQL_CONFIG.json").read_bytes()

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/"ledger"
        self.anchor=ledger_fixture(self.root)
        self.source=preflight_fixture(window_binding_sha256="1"*64,capture_sha256="2"*64)
        self.recovery=preflight_fixture(window_binding_sha256="3"*64,capture_sha256="4"*64)
        self.pins=fixture_pins(source_sha=SOURCE_SHA,backend_sha256=BACKEND_SHA256,
            image_manifest=IMAGE_MANIFEST,image_config=IMAGE_CONFIG,mysql_archive_sha256=MYSQL_ARCHIVE_SHA256,
            installation_manifest_sha256=installation_manifest_sha256(),
            source_install_plan_sha256=prepare_installation(self.source).plan_sha256,
            recovery_install_plan_sha256=prepare_installation(self.recovery).plan_sha256,
            source_plan_sha256=plan_hash(host_operations("source")),
            recovery_plan_sha256=plan_hash(host_operations("recovery")))
        self.v=signed_fixture(pins=self.pins,ledger_sha256=digest(self.anchor))

    def invoke(self,**overrides):
        i=dict(verification=self.v,ledger_anchor_raw=self.anchor,source_generation=GEN,
               recovery_generation=GEN,backend_bytes=self.backend,manifest_raw=self.manifest,
               config_raw=self.config,source_install_evidence=self.source,
               recovery_install_evidence=self.recovery)
        i.update(overrides)
        return composition.prepare_and_reserve(**i)

    def test_composes_actual_existing_plans_and_local_marker_not_lease(self):
        o=json_object(self.invoke())
        self.assertEqual(o["runtime_authorization"],"HOLD")
        self.assertEqual(o["installation_status"],"HOLD")
        self.assertEqual(o["phase"],"NOT_EXECUTED")
        self.assertEqual(o["migration_execution"],"NOT_EXECUTED")
        self.assertFalse(o["grant_consumed"])
        self.assertNotIn("lease",o)
        rec=(self.root/("once-"+o["once_key"])/RECORD_FILE).read_bytes()
        self.assertEqual(o["offline_record_sha256"],digest(rec))
        self.assertEqual(json_object(rec)["review_context_sha256"],o["integration_sha256"])
        with self.assertRaises(Hold):composition.activate_live(o)

    def test_bad_signature_never_reaches_ledger(self):
        v=dict(self.v,signatures=dict(self.v["signatures"],owner=b"0"*64))
        with self.assertRaises(Hold): self.invoke(verification=v)
        self.assertFalse(any(self.root.glob("once-*")))

    def test_signed_but_wrong_install_or_image_pin_never_reserves(self):
        for field in ("source_install_plan_sha256","image_config"):
            wrong="f"*64 if field.endswith("_sha256") else "sha256:"+"f"*64
            v=signed_fixture(pins=dict(self.pins,**{field:wrong}),ledger_sha256=digest(self.anchor))
            with self.subTest(field=field),self.assertRaises(Hold):self.invoke(verification=v)
        with self.assertRaises(Hold):self.invoke(backend_bytes=self.backend+b"!")
        self.assertFalse(any(self.root.glob("once-*")))

    def test_swapped_install_preflight_never_reserves(self):
        with self.assertRaises(Hold):
            self.invoke(source_install_evidence=self.recovery,recovery_install_evidence=self.source)
        self.assertFalse(any(self.root.glob("once-*")))

    def test_same_exercise_changed_request_or_replay_is_terminal(self):
        o=json_object(self.invoke())
        path=self.root/("once-"+o["once_key"])/RECORD_FILE
        old=path.read_bytes()
        renewed=signed_fixture(pins=self.pins,ledger_sha256=digest(self.anchor),
                               request_overrides={"nonce_sha256":"9"*64})
        with self.assertRaisesRegex(Hold,"UNKNOWN_NO_RETRY"):self.invoke(verification=renewed)
        with self.assertRaisesRegex(Hold,"UNKNOWN_NO_RETRY"):self.invoke()
        self.assertEqual(path.read_bytes(),old)

    def test_unrecognized_reservation_status_is_not_accepted(self):
        reserve=composition.reserve_candidate
        def wrong_status(**kw):
            return replace(reserve(**kw),reservation="UNKNOWN")
        with patch.object(composition,"reserve_candidate",side_effect=wrong_status):
            with self.assertRaisesRegex(Hold,"UNKNOWN_NO_RETRY"): self.invoke()
        with self.assertRaisesRegex(Hold,"UNKNOWN_NO_RETRY"): self.invoke()

    def test_bad_post_marker_binding_stops_preserves_no_retry(self):
        reserve=composition.reserve_candidate
        def corrupt(**kw):
            r=reserve(**kw)
            return replace(r,review_context_sha256="0"*64)
        with patch.object(composition,"reserve_candidate",side_effect=corrupt):
            with self.assertRaisesRegex(Hold,"UNKNOWN_NO_RETRY"):self.invoke()
        self.assertEqual(len(list(self.root.glob("once-*/"+RECORD_FILE))),1)
        with self.assertRaisesRegex(Hold,"UNKNOWN_NO_RETRY"):self.invoke()


if __name__ == "__main__":
    unittest.main()
