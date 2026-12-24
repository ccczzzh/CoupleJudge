"""Synthetic Ed25519 keys generated in-memory only, never enrolled or serialized."""
from copy import deepcopy
import unittest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from authorization import Hold, canonical, digest, json_object
from aws_authorization import HOST
from test_aws_authorization import fixture_pins, fixture_request, fixture_receipts, NOW, MONO, START
import aws_signature_verifier as verifier


def signed_fixture(*, pins=None, ledger_sha256="7"*64, request_overrides=None,
                   review_overrides=None, owner_overrides=None):
    """Synthetic test helper; keys never returned or persisted."""
    p = deepcopy(fixture_pins() if pins is None else pins)
    host_raw = {
        role:{k:canonical(["synthetic-test-evidence",role,k]) for k in HOST if k.endswith("_sha256")}
        for role in ("source","recovery")}
    for role,row in host_raw.items():
        p[role].update({k:digest(raw) for k,raw in row.items()})
    q = fixture_request(p, **(request_overrides or {}))
    raw,r,o = fixture_receipts(q)
    re, oe = b"synthetic reviewer bytes", b"synthetic Owner bytes"
    r["evidence_sha256"]=digest(re)
    r.update(review_overrides or {})
    o.update(review_sha256=digest(canonical(r)), evidence_sha256=digest(oe))
    o.update(owner_overrides or {})
    rb, ob = canonical(r), canonical(o)
    private = {role:Ed25519PrivateKey.generate() for role in verifier.ROLES}
    policy = canonical({"schema":verifier.POLICY_DOMAIN,"scope":verifier.SCOPE,"stage":verifier.STAGE,
        "ledger_anchor_sha256":ledger_sha256,
        "role_keys":{k:v.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex() for k,v in private.items()}})
    ph=digest(policy)
    signatures={role:private[role].sign(verifier.signature_message(role,doc,ph))
                for role,doc in zip(verifier.ROLES,(raw,rb,ob))}
    return dict(request_raw=raw,expected_pins_raw=canonical(p),review_raw=rb,owner_raw=ob,
                policy_raw=policy,policy_sha256=ph,signatures=signatures,
                review_evidence=re,owner_evidence=oe,host_evidence=host_raw,now=NOW,monotonic_ns=MONO)


class AwsSignatureTests(unittest.TestCase):
    def test_signed_comparison_is_not_authorization(self):
        i=signed_fixture()
        c=verifier.verify_candidate(**i)
        self.assertEqual(c.runtime_authorization,"HOLD")
        self.assertFalse(c.consumed)
        self.assertFalse(c.candidate.consumed)
        self.assertEqual(c.ledger_anchor_sha256,"7"*64)
        with self.assertRaises(Hold):
            verifier.activate_live(c)

    def test_wrong_detached_signature_and_role_swap(self):
        i=signed_fixture();s=i["signatures"]
        for wrong in ({**s,"owner":b"0"*64},
                      {**s,"owner":s["request_authority"]},
                      {**s,"request_authority":s["independent_reviewer"]}):
            with self.assertRaises(Hold): verifier.verify_candidate(**dict(i,signatures=wrong))

    def test_external_policy_pin_and_distinct_keys(self):
        i=signed_fixture()
        p=json_object(i["policy_raw"])
        p["role_keys"]["owner"]=p["role_keys"]["independent_reviewer"]
        changed=canonical(p)
        for pin in (i["policy_sha256"],digest(changed)):
            with self.assertRaises(Hold):
                verifier.verify_candidate(**dict(i,policy_raw=changed,policy_sha256=pin))
        with self.assertRaises(Hold):
            verifier.verify_candidate(**dict(i,policy_sha256="0"*64))

    def test_cannot_substitute_new_signer_policy_with_old_anchor(self):
        i=signed_fixture();j=signed_fixture()
        with self.assertRaises(Hold):
            verifier.verify_candidate(**dict(j,policy_sha256=i["policy_sha256"]))

    def test_authenticated_request_and_receipts_cannot_change(self):
        i=signed_fixture()
        q=json_object(i["request_raw"]);q["nonce_sha256"]="9"*64
        r=json_object(i["review_raw"]);r["request_sha256"]=digest(canonical(q))
        o=json_object(i["owner_raw"]);o.update(request_sha256=digest(canonical(q)),
                     review_sha256=digest(canonical(r)))
        # Resealing all unkeyed hashes was enough for the old comparison.
        # Old detached signatures cannot authorize the changed canonical bytes.
        with self.assertRaises(Hold):
            verifier.verify_candidate(**dict(i,request_raw=canonical(q),review_raw=canonical(r),owner_raw=canonical(o)))

    def test_evidence_bytes_cannot_be_omitted_or_changed(self):
        i=signed_fixture()
        for field in ("review_evidence","owner_evidence"):
            with self.subTest(field=field),self.assertRaises(Hold):
                verifier.verify_candidate(**dict(i,**{field:b"changed"}))
        for role in ("source","recovery"):
            row=deepcopy(i["host_evidence"]);row[role]["iid_document_sha256"]=b"changed"
            with self.subTest(role=role),self.assertRaises(Hold):
                verifier.verify_candidate(**dict(i,host_evidence=row))
        with self.assertRaises(Hold):
            verifier.verify_candidate(**dict(i,host_evidence={}))

    def test_exact_chronology_not_renewed_by_signature(self):
        for i in (signed_fixture(request_overrides={"expires":START+2000}),
                  signed_fixture(owner_overrides={"issued_at":START+300})):
            with self.assertRaises(Hold): verifier.verify_candidate(**i)
        i=signed_fixture()
        with self.assertRaises(Hold): verifier.verify_candidate(**dict(i,now=START+400))

    def test_empty_or_malformed_signatures_fail_closed(self):
        i=signed_fixture()
        for s in ({},dict(i["signatures"],owner=b"short"),dict(i["signatures"],owner="0"*64)):
            with self.assertRaises(Hold): verifier.verify_candidate(**dict(i,signatures=s))


if __name__ == "__main__":
    unittest.main()
