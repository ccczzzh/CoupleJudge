import threading
import unittest
from dataclasses import replace

from cap_policy import render_bundle
from cap_witness import (Counter, Halt, Reply, Witness, activate_live,
                         checksum, request_digest, utc)

T0 = 1000000
PIN = {"coordinator": "a"*64, "supervisor": "b"*64}

def bundle():
    return render_bundle(account="000000000000",
                         management_role_arn="arn:aws:iam::000000000000:role/managed/AccountFullAccessRole",
                         management_role_id="AROA"+"A"*17, exercise_id="synthetic-test",
                         authority_epoch_sha256="c"*64, t0_epoch=T0)


class RecordedInterface:
    """Local synthetic fixture, not a cloud service or real wire evidence."""
    def __init__(self):
        self.objects = {}
        self.lock = threading.Lock()
        self.requests = []
        self.mode = None

    def __call__(self, actor, service, op, p):
        # Must remain wholly in-memory; no credentials, HTTP or AWS libraries.
        with self.lock:
            self.requests.append((actor, service, op, p))
            rid = str(len(self.requests))
            key = p.get("Key", p.get("Prefix"))
            found = self.objects.get(key)
            status, data = 200, {}
            if op == "PutObject":
                expect_actor = "coordinator" if "/reservation/" in key else "supervisor"
                if (actor != expect_actor or p.get("IfNoneMatch") != "*" or
                        p.get("ObjectLockMode") != "COMPLIANCE" or
                        p.get("ObjectLockRetainUntilDate") != utc(T0+40*3600) or
                        p.get("ServerSideEncryption") != "AES256"):
                    status = 403
                elif found:
                    status = 412
                else:
                    data = {"VersionId": "v"+rid, "ChecksumSHA256": checksum(p["Body"])}
                    self.objects[key] = (data.copy(), p["Body"])
            elif op == "ListObjectVersions":
                data = {"Versions": [{"Key": key, "VersionId": found[0]["VersionId"],
                                       "IsLatest": True}] if found else [],
                        "DeleteMarkers": [], "IsTruncated": False}
            elif op == "GetObject":
                data = {**found[0], "Body": found[1], "ContentLength": len(found[1]),
                        "ServerSideEncryption": "AES256"}
            elif op == "GetObjectRetention":
                data = {"Retention": {"Mode": "COMPLIANCE",
                                      "RetainUntilDate": utc(T0+40*3600)}}
            elif op == "DeleteObject":
                status = 403
            else:
                raise AssertionError("unexpected operation")
            reply = Reply(status, rid, 1, request_digest(service, op, p),
                          PIN[actor], 256, data, True, "d"*64)
            if self.mode is not None:
                reply = self.mode(op, reply)
            return reply


class WitnessTests(unittest.TestCase):
    def setup_case(self):
        t = RecordedInterface()
        w = Witness(bundle(), PIN, t, lambda a, p: PIN[a] == p,
                    lambda: T0+901, T0, Counter())
        return w, t

    def test_a_b_c_counts_and_p_matrix(self):
        w, t = self.setup_case()
        self.assertEqual(w.run_abc()["A"], 1)
        self.assertEqual(w.effect, 1)
        self.assertNotIn(w.key("C", "consumption"), t.objects)
        self.assertEqual(w.counter.puts, 7)
        for a, s, op, p in t.requests:
            if op == "PutObject":
                self.assertEqual(p["IfNoneMatch"], "*")
                self.assertEqual(p["ObjectLockMode"], "COMPLIANCE")
                self.assertEqual(p["ExpectedBucketOwner"], bundle()["account"])
                self.assertEqual(p["ChecksumSHA256"], checksum(p["Body"]))
                self.assertEqual(p["ChecksumAlgorithm"], "SHA256")
        p_result = w.run_p()
        self.assertEqual(w.effect, 1)
        self.assertEqual(len([p for p in p_result["probes"]
                              if p["result"] == "LOCKED_VERSION_DELETE_REJECTED"]), 2)
        self.assertTrue(all(p["iam_deny"].startswith("HOLD") for p in p_result["probes"]
                            if "iam_deny" in p))
        self.assertLessEqual(w.counter.puts, 20)
        self.assertLessEqual(w.counter.counts["active"]["s3"], 140)
        self.assertEqual(len([p for _, _, op, p in t.requests if op == "DeleteObject"]), 4)

    def test_unknown_is_terminal_no_retry(self):
        w, t = self.setup_case()
        t.mode = lambda op, r: replace(r, direct_ack=False) if op == "PutObject" else r
        with self.assertRaises(Halt):
            w.run_abc()
        self.assertTrue(w.counter.stopped)
        self.assertEqual(w.effect, 0)
        n = len(t.requests)
        with self.assertRaises(Halt):
            w.run_abc()
        self.assertEqual(len(t.requests), n)

    def test_transport_attempt_observation_missing(self):
        w, t = self.setup_case()
        t.mode = lambda op, r: replace(r, attempts=2)
        with self.assertRaises(Halt):
            w.run_abc()
        self.assertEqual(len(t.requests), 1)

    def test_bundle_drift_is_terminal(self):
        w, t = self.setup_case()
        w.bundle["bucket"] = "unexpected"
        with self.assertRaises(Halt):
            w.run_abc()
        self.assertEqual(t.requests, [])

    def test_identity_change_is_terminal(self):
        w, t = self.setup_case()
        w.check_identity = lambda a, p: False
        with self.assertRaises(Halt):
            w.run_abc()
        self.assertEqual(t.requests, [])

    def test_incomplete_or_duplicate_history(self):
        w, t = self.setup_case()
        t.mode = lambda op,r: replace(r,data={"IsTruncated":True}) if op=="ListObjectVersions" else r
        with self.assertRaises(Halt):
            w.run_abc()
        self.assertEqual(len(t.requests), 1)
        w, t = self.setup_case()
        t.mode = lambda op,r: replace(r,data={"IsTruncated":False,
                           "DeleteMarkers":[{"Key":"wrong", "VersionId":"m", "IsLatest":True}]}) if op=="ListObjectVersions" else r
        with self.assertRaises(Halt):
            w.run_abc()

    def test_exact_version_mismatch(self):
        w, t = self.setup_case()
        t.mode = lambda op,r: replace(r,data={**r.data,"VersionId":"bad"}) if op=="GetObject" else r
        with self.assertRaises(Halt):
            w.run_abc()
        self.assertEqual(w.effect, 0)

    def test_c_and_r_reject_wrong_status(self):
        w, t = self.setup_case()
        t.mode = lambda op,r: replace(r,status=409) if op=="PutObject" and r.status==412 else r
        with self.assertRaises(Halt):
            w.run_abc()
        self.assertEqual(w.effect, 0)

    def test_budget_separate_reserve(self):
        counter = Counter()
        for _ in range(140):
            counter.reserve("active","s3","ListObjectVersions", {})
        with self.assertRaises(Halt):
            counter.reserve("active","s3","GetObject", {})
        counter.reserve("exit","s3","GetObject", {})
        counter = Counter()
        for _ in range(20):
            counter.reserve("active","s3","PutObject", {"Body":b"x"})
        with self.assertRaises(Halt):
            counter.reserve("active","s3","PutObject", {"Body":b"x"})
        with self.assertRaises(Halt):
            Counter().reserve("active","s3","PutObject", {"Body":b"x"*4097})

    def test_latch_forgery_rejection_and_live_entry(self):
        w, _ = self.setup_case()
        self.assertFalse(w._dispatch("B", object()))
        with self.assertRaises(Halt):
            activate_live(None)
        w.run_abc()
        self.assertFalse(w._dispatch("A", w._admissions["A"]))
        self.assertFalse(w._dispatch("B", w._admissions["A"]))
        self.assertFalse(w._dispatch("C", w._admissions["A"]))
        self.assertEqual(w._latched, {"A"})
        self.assertEqual(w.effect, 1)


if __name__ == "__main__":
    unittest.main()
