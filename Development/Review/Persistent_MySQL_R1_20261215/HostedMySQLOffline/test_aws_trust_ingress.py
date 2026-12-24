"""New filesystem readback tests. No real enrollment or signing material."""
import os
from pathlib import Path
import tempfile
import unittest

from authorization import Hold, canonical, digest, json_object
from aws_signature_verifier import verify_candidate
from test_aws_signature_verifier import signed_fixture
from test_aws_authorization import NOW
import aws_trust_ingress as ingress


class TrustIngressTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.path = self.base / "authority"
        self.path.mkdir(mode=0o700)
        self.anchor = canonical({"synthetic": "not real authority"})
        self.inputs = signed_fixture(ledger_sha256=digest(self.anchor))
        self.enrollment = {"schema": ingress.ENROLLMENT_DOMAIN, "scope": ingress.SCOPE,
                           "stage": ingress.STAGE, "policy_sha256": self.inputs["policy_sha256"],
                           "ledger_anchor_sha256": digest(self.anchor),
                           "expected_pins_sha256": digest(self.inputs["expected_pins_raw"]),
                           "role_identity_evidence": {role:digest(role.encode()) for role in ingress.ROLES},
                           "not_before": NOW-1, "expires": NOW+2000}
        self.write("policy.json", self.inputs["policy_raw"])
        self.write("ledger.json", self.anchor)
        self.write("expected-pins.json", self.inputs["expected_pins_raw"])
        self.seal()

    def write(self, name, value):
        p = self.path / name
        if p.exists():
            p.chmod(0o600)
        p.write_bytes(value)
        p.chmod(0o400)

    def seal(self):
        raw = canonical(self.enrollment)
        self.write("enrollment.json", raw)
        self.pin = digest(raw)

    def read(self, pin=None, now=NOW):
        with ingress._owned_directory("/authority", os.geteuid(), base=str(self.base)) as fd:
            return ingress._read_material(fd, os.geteuid(), pin or self.pin, now)

    def test_exact_files_reuse_actual_signature_verifier(self):
        m = self.read()
        self.assertEqual(m.expected_pins_raw, self.inputs["expected_pins_raw"])
        actual = verify_candidate(**dict(self.inputs, policy_raw=m.policy_raw,
                                         expected_pins_raw=m.expected_pins_raw))
        self.assertEqual(actual.runtime_authorization, "HOLD")
        self.assertFalse(actual.consumed)

    def test_expired_or_wrong_external_pin(self):
        for kwargs in ({"pin":"0"*64}, {"now": NOW-2}, {"now": self.enrollment["expires"]}):
            with self.subTest(kwargs=kwargs), self.assertRaises(Hold):
                self.read(**kwargs)

    def test_modified_policy_never_accepted(self):
        p = json_object(self.inputs["policy_raw"])
        p["role_keys"]["owner"] = p["role_keys"]["independent_reviewer"]
        changed = canonical(p)
        self.write("policy.json", changed)
        with self.assertRaises(Hold):
            self.read()
        self.enrollment["policy_sha256"] = digest(changed)
        self.seal()
        with self.assertRaises(Hold):
            self.read()

    def test_duplicate_identity_receipt_is_rejected(self):
        self.enrollment["role_identity_evidence"]["owner"] = self.enrollment["role_identity_evidence"]["independent_reviewer"]
        self.seal()
        with self.assertRaises(Hold):
            self.read()

    def test_symlink_and_hardlink_denied(self):
        p = self.path/"policy.json"
        p.rename(self.path/"other")
        p.symlink_to("other")
        with self.assertRaises(OSError):
            self.read()
        p.unlink()
        os.link(self.path/"other", p)
        with self.assertRaises(Hold):
            self.read()

    def test_writable_file_or_parent_denied(self):
        p = self.path/"policy.json"
        p.chmod(0o600)
        with self.assertRaises(Hold):
            self.read()
        p.chmod(0o400)
        self.base.chmod(0o777)
        try:
            with self.assertRaises(Hold):
                self.read()
        finally:
            self.base.chmod(0o700)

    def test_no_live_activation(self):
        with self.assertRaises(Hold):
            ingress.activate_live(self.read())


if __name__ == "__main__":
    unittest.main()
