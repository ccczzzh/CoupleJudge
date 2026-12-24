"""New synthetic AWS-specific contract tests only; no live adapters or old suites."""
from copy import deepcopy
from dataclasses import FrozenInstanceError
import unittest

from authorization import Hold, canonical, digest, utc_epoch
import aws_authorization as aws

START = utc_epoch("2031-01-01T00:00:00Z")
NOW = START + 200
MONO = 123456789


def host(index):
    tag = str(index)
    return {
        "account_id": tag * 12, "region": "eu-west-2",
        "availability_zone_id": f"euw2-az{index}", "instance_type": "t3.small",
        "instance_id": "i-" + tag * 17, "image_id": "ami-" + "a" * 17,
        "launch_time": "2031-01-01T00:00:30Z",
        "eni_id": "eni-" + tag * 17, "volume_id": "vol-" + tag * 17,
        **{k: digest(canonical([k,index])) for k in aws.HOST if k.endswith("_sha256")},
    }


def fixture_pins(**overrides):
    pins = {"source":host(1), "recovery":host(2), "source_sha":"a"*40,
            **{k:digest(k.encode()) for k in aws.PINS if k.endswith("_sha256")},
            **{k:"sha256:"+digest(k.encode()) for k in
               ("image_manifest","image_config","helper_manifest","helper_config")}}
    pins.update(overrides)
    return pins


def fixture_request(pins, **overrides):
    q = {"schema":aws.DOMAIN, "exercise_id":"P026-20310101T000000Z",
         "stage":aws.STAGE, "scope":aws.SCOPE, "attempt":1,
         "pins":pins, "nonce_sha256":"e"*64, "expires":START+1300}
    q.update(overrides)
    return q


def fixture_receipts(q):
    raw = canonical(q)
    review = {"schema":aws.REVIEW_DOMAIN, "scope":aws.SCOPE,
              "decision":"PASS_SCOPED_AWS_EXECUTION_BOUNDARY", "request_sha256":digest(raw),
              "reviewed_at":START+100, "evidence_sha256":"b"*64}
    owner = {"schema":aws.OWNER_DOMAIN, "scope":aws.SCOPE, "decision":"AUTHORIZE_AWS_REQUEST_ONCE",
             "request_sha256":digest(raw), "review_sha256":digest(canonical(review)),
             "issued_at":START+150, "evidence_sha256":"c"*64}
    return raw, review, owner


def evaluate(pins=None, *, request=None, expected=None, review=None, owner=None, now=NOW, monotonic=MONO):
    pins = fixture_pins() if pins is None else pins
    q = fixture_request(pins) if request is None else request
    raw, r, o = fixture_receipts(q)
    return aws.evaluate_candidate(raw, expected_pins_raw=canonical(pins if expected is None else expected),
                    review_raw=canonical(r if review is None else review),
                    owner_raw=canonical(o if owner is None else owner), now=now, monotonic_ns=monotonic)


class AwsContractTests(unittest.TestCase):
    def test_valid_shape_never_authorizes_or_consumes(self):
        c = evaluate()
        self.assertEqual(c.runtime_authorization, "HOLD")
        self.assertFalse(c.consumed)
        self.assertEqual(c.deadline_ns, MONO+(START+1300-NOW)*10**9)
        self.assertEqual(c.kind, "AWS_OFFLINE_BINDING_ONLY")
        with self.assertRaises(FrozenInstanceError):
            c.runtime_authorization = "PASS"
        p = c.pins
        p["source"]["account_id"] = "0"*12
        self.assertEqual(c.pins["source"]["account_id"], "1"*12)
        with self.assertRaises(Hold):
            aws.activate_live(c)

    def test_observed_artifacts_must_match_exact_request(self):
        p = fixture_pins()
        for key in ("backend_sha256","installation_manifest_sha256","mysql_archive_sha256",
                    "dependency_lock_sha256","source_plan_sha256","recovery_plan_sha256",
                    "source_install_plan_sha256","recovery_install_plan_sha256"):
            bad = deepcopy(p)
            bad[key] = "0"*64
            with self.subTest(key=key), self.assertRaises(Hold):
                evaluate(p, expected=bad)

    def test_separate_host_generations_required(self):
        for key in ("account_id","availability_zone_id","instance_id","eni_id","volume_id",
                    "iid_document_sha256","iid_signature_sha256","guest_evidence_sha256",
                    "host_key_sha256","boot_id_sha256"):
            p = fixture_pins()
            p["recovery"][key] = p["source"][key]
            with self.subTest(key=key), self.assertRaises(Hold):
                evaluate(p)

    def test_wrong_domain_or_attempt_is_not_aws_authority(self):
        for field, value in (("schema","CJ_P026_HOSTED_MYSQL"),
                              ("attempt",True), ("attempt",2), ("scope","other")):
            p = fixture_pins()
            with self.subTest(field=field,value=value), self.assertRaises(Hold):
                evaluate(p, request=fixture_request(p, **{field:value}))

    def test_receipt_binding_and_distinct_provenance(self):
        p=fixture_pins()
        q=fixture_request(p)
        _, r,o=fixture_receipts(q)
        for field,value in (("schema","HOSTED"),("decision","PASS_SCOPED"),
                             ("request_sha256","9"*64)):
            wrong=dict(r, **{field:value})
            with self.subTest(field=field), self.assertRaises(Hold):
                evaluate(p, request=q, review=wrong)
        for field,value in (("request_sha256","9"*64),("review_sha256","9"*64),
                             ("evidence_sha256",r["evidence_sha256"]),("decision","APPROVE")):
            with self.subTest(field=field), self.assertRaises(Hold):
                evaluate(p, request=q, owner=dict(o, **{field:value}))

    def test_size_duplicate_noncanonical_and_invalid_json(self):
        p=fixture_pins(); q=fixture_request(p); raw,r,o=fixture_receipts(q)
        for wrong in (raw+b"\n",b'{"schema":"a","schema":"b"}',b"[" ,b"x"*16385):
            with self.subTest(length=len(wrong)), self.assertRaises(Hold):
                aws.evaluate_candidate(wrong,expected_pins_raw=canonical(p),review_raw=canonical(r),
                    owner_raw=canonical(o),now=NOW,monotonic_ns=MONO)

    def test_deadline_and_historical_identity_rejection(self):
        p=fixture_pins()
        for now in (START+149,START+400,True):
            with self.subTest(now=now), self.assertRaises(Hold):
                evaluate(p, now=now)
        with self.assertRaises(Hold):
            evaluate(p, request=fixture_request(p, expires=START+2000))
        p["source"]["launch_time"]="2030-12-31T23:59:59Z"
        with self.assertRaises(Hold):
            evaluate(p)

    def test_one_use_key_cannot_reset_with_nonce_or_artifact_or_reapproval(self):
        p=fixture_pins()
        c=evaluate(p)
        d=evaluate(p, request=fixture_request(p,nonce_sha256="f"*64))
        e=evaluate(dict(p, installation_manifest_sha256="0"*64))
        self.assertNotEqual(c.request_sha256,d.request_sha256)
        self.assertNotEqual(c.request_sha256,e.request_sha256)
        self.assertEqual(c.once_key,d.once_key)
        self.assertEqual(c.once_key,e.once_key)
        self.assertFalse(d.consumed)


if __name__ == "__main__":
    unittest.main()
