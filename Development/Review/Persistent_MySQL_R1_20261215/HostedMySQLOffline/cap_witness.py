"""Offline S3-A witness protocol. No AWS transport or credential provider.

The injected transport is a test interface only. Its response metadata is not
authenticated by this module. A reviewed, independently trusted network-attempt
observer, actual IAM/STS enrollment and private evidence are prerequisites;
even a successful synthetic witness is not an actual AWS acceptance.
"""
import base64
import hashlib
import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from dataclasses import dataclass

from cap_policy import render_bundle
from authorization import canonical, digest as sha

DOMAIN = "CJ_P026_S3_CAPABILITY_WITNESS_V1"
LIMITS = {"active": {"s3": 140, "iam_sts": 50},
          "exit": {"s3": 60, "iam_sts": 50}}
HOLD = "UNKNOWN_NO_RETRY"
PUT_MAX = 20
BODY_MAX = 4096
TRANSFER_MAX = 1048576


class Halt(RuntimeError):
    """Stop the round; exception text contains no transport secrets."""


def need(condition, reason):
    if not condition:
        raise Halt(reason)


def checksum(raw):
    return base64.b64encode(hashlib.sha256(raw).digest()).decode("ascii")


def utc(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc)


def check_version(v):
    need(isinstance(v, str) and v not in ("", "null", "None") and
         0 < len(v) <= 1024 and all(32 <= ord(c) <= 126 for c in v),
         "version absent")


def opaque(v):
    return (isinstance(v, str) and 0 < len(v) <= 1024 and
            all(32 <= ord(c) <= 126 for c in v))


@dataclass(frozen=True)
class Reply:
    """Redacted shape produced by future trusted capture adapter, not raw SDK.

    data must contain only specified fields (no credentials, headers or URLs).
    attempts is actual HTTP sends, NOT top-level calls; request_hash binds exact
    params; actor_evidence binds actual STS enrollment. Adapter absent today.
    """
    status: int
    request_id: str
    attempts: int
    request_hash: str
    actor_evidence: str
    transfer_bytes: int
    data: dict
    direct_ack: bool
    response_original_sha256: str


def request_digest(service, operation, params):
    # body binds exact binary, retention binds exact UTC datetime.
    safe = {}
    for k, v in params.items():
        if isinstance(v, bytes):
            safe[k] = {"length": len(v), "sha256": sha(v)}
        elif isinstance(v, datetime):
            safe[k] = v.isoformat()
        else:
            safe[k] = v
    return sha(canonical({"service": service, "operation": operation,
                          "parameters": safe}))


class Counter:
    """Reserve before each potential wire send; unknown = stop, never restore.

    Shared across all contenders, setup and exit. A missing transport observer
    receipt cannot certify counts. Counts here are planned reservations, not an
    independently measured network budget. Actual pre-send enforcement must
    reside in an independently trusted transport boundary.
    """

    def __init__(self):
        self.lock = threading.Lock()
        self.counts = {p: dict.fromkeys(v, 0) for p, v in LIMITS.items()}
        self.puts = 0
        self.transfer = 0
        self.stopped = False
        self.entries = []

    def reserve(self, phase, service, operation, params):
        with self.lock:
            need(not self.stopped or phase == "exit", "round stopped")
            need(phase in LIMITS and service in LIMITS[phase], "bad budget")
            need(self.counts[phase][service] < LIMITS[phase][service],
                 "request budget exhausted")
            if operation == "PutObject":
                body = params.get("Body")
                need(phase == "active" and isinstance(body, bytes)
                     and len(body) <= BODY_MAX and self.puts < PUT_MAX,
                     "PUT bound")
                self.puts += 1
            self.counts[phase][service] += 1
            n = len(self.entries)
            self.entries.append({"n": n, "phase": phase, "service": service,
                                 "operation": operation,
                                 "request_sha256": request_digest(service, operation, params),
                                 "status": "RESERVED"})
            return n

    def mark(self, n, reply):
        with self.lock:
            row = self.entries[n]
            try:
                need(type(reply) is Reply and type(reply.attempts) is int
                     and reply.attempts == 1 and reply.request_hash == row["request_sha256"]
                     and opaque(reply.request_id)
                     and re.fullmatch(r"[A-Za-z0-9+/=_-]+", reply.request_id) is not None
                     and isinstance(reply.actor_evidence, str)
                     and re.fullmatch(r"[0-9a-f]{64}", reply.actor_evidence) is not None
                     and isinstance(reply.response_original_sha256, str)
                     and re.fullmatch(r"[0-9a-f]{64}",reply.response_original_sha256) is not None
                     and type(reply.transfer_bytes) is int and reply.transfer_bytes >= 0,
                     "wire evidence missing or multiple attempts")
                self.transfer += reply.transfer_bytes
                need(self.transfer <= TRANSFER_MAX, "transfer bound")
                row.update(status="OBSERVED", http_status=reply.status,
                           request_id=reply.request_id, attempts=reply.attempts,
                           transfer_bytes=reply.transfer_bytes,
                           actor_evidence=reply.actor_evidence,
                           response_original_sha256=reply.response_original_sha256)
            except Halt:
                row["status"] = HOLD
                self.stopped = True
                raise

    def stop(self, n=None):
        with self.lock:
            self.stopped = True
            if n is not None:
                self.entries[n]["status"] = HOLD


class Witness:
    """Deterministic plans and offline acceptance logic.

    transport(actor, service, operation, params) -> Reply, injected only.
    identity mapping pins already authenticated role/session evidence by actor;
    check_identity(actor, pin) is required at every call. It is not an identity
    establishment mechanism. Actual transport and trust establishment absent.
    """
    def __init__(self, bundle, identity, transport, check_identity, clock,
                 versioning_enabled_epoch, counter):
        try:
            exact = render_bundle(**{k: bundle[k] for k in (
                "account", "management_role_arn", "management_role_id",
                "exercise_id", "authority_epoch_sha256", "t0_epoch")})
            need(exact == bundle, "not exact rendered bundle")
        except Exception:
            raise Halt("invalid fixed bundle") from None
        self.bundle = bundle
        self._bundle_sha = sha(canonical(bundle))
        self.identity = dict(identity)
        self._identity_sha = sha(canonical(self.identity))
        self.transport = transport
        self.check_identity = check_identity
        self.clock = clock
        self.versioning = versioning_enabled_epoch
        self.counter = counter
        self.lock = threading.Lock()
        self.effect = 0
        self._latched = set()
        self._ran = False
        self._admissions = {}
        self.acks = []
        self.probes = []
        need(bundle["region"] == "eu-west-2" and
             set(bundle["slots"]) == set("ABCP"), "wrong bundle")
        keys = [k for pair in bundle["slots"].values() for k in pair.values()]
        need(len(keys) == len(set(keys)) == 8, "wrong keys")
        need(bundle["active_cutoff"] == bundle["t0_epoch"] + 36*3600 and
             bundle["retention_cutoff"] == bundle["t0_epoch"] + 40*3600 and
             bundle["exit_cutoff"] == bundle["t0_epoch"] + 48*3600,
             "wrong cutoffs")

    def _auth(self, actor):
        try:
            need(sha(canonical(self.bundle)) == self._bundle_sha and
                 sha(canonical(self.identity)) == self._identity_sha, "local pin drift")
            pin = self.identity[actor]
            need(isinstance(pin, str) and len(pin) == 64 and
                 all(c in "0123456789abcdef" for c in pin)
                 and self.check_identity(actor, pin) is True,
                 "identity proof absent")
            now = self.clock()
            need(self.bundle["t0_epoch"] <= now < self.bundle["active_cutoff"],
                 "active deadline")
            return pin
        except Exception:
            self.counter.stop()
            raise Halt("identity/deadline HOLD") from None

    def common(self):
        return {"Bucket": self.bundle["bucket"],
                "ExpectedBucketOwner": self.bundle["account"]}

    def key(self, slot, which):
        return self.bundle["slots"][slot][which]

    def body(self, slot, which, reservation=None):
        record = {"domain": DOMAIN, "slot": slot, "kind": which,
                  "key": self.key(slot, which),
                  "retention_cutoff": self.bundle["retention_cutoff"],
                  "bucket": self.bundle["bucket"],
                  "authority": self.bundle["authority_epoch_sha256"],
                  "exercise": self.bundle["exercise_id"]}
        if reservation is not None:
            record["reservation"] = reservation
        return canonical(record)

    def put_params(self, key, body):
        return {**self.common(), "Key": key, "Body": body,
                "IfNoneMatch": "*", "ObjectLockMode": "COMPLIANCE",
                "ObjectLockRetainUntilDate": utc(self.bundle["retention_cutoff"]),
                "ChecksumAlgorithm": "SHA256", "ChecksumSHA256": checksum(body),
                "StorageClass": "STANDARD", "ServerSideEncryption": "AES256"}

    def call(self, actor, operation, params):
        pin = self._auth(actor)
        if operation in ("PutObject", "DeleteObject"):
            need(self.clock() >= self.versioning + 900 and
                 self.versioning >= self.bundle["t0_epoch"], "versioning wait")
        n = self.counter.reserve("active", "s3", operation, params)
        try:
            reply = self.transport(actor, "s3", operation, dict(params))
            self.counter.mark(n, reply)
            need(reply.actor_evidence == pin and reply.direct_ack is True and
                 type(reply.status) is int and type(reply.data) is dict,
                 "direct response or actor missing")
            self._auth(actor)
            return reply
        except Exception:
            self.counter.stop(n)
            raise Halt("request result unknown or invalid, no retry") from None

    def history(self, actor, key):
        """Complete exact-key history, reject prefixes, duplicate IDs/cursors."""
        p = {**self.common(), "Prefix": key, "MaxKeys": 1000}
        cursors, ids, versions, markers = set(), set(), [], []
        while True:
            r = self.call(actor, "ListObjectVersions", p)
            need(r.status == 200, "history failed")
            d = r.data
            allowed = {"Versions", "DeleteMarkers", "IsTruncated",
                       "NextKeyMarker", "NextVersionIdMarker"}
            need(set(d) <= allowed and type(d.get("IsTruncated")) is bool,
                 "history incomplete")
            for field, dst in (("Versions", versions), ("DeleteMarkers", markers)):
                ls = d.get(field, [])
                need(type(ls) is list, "invalid history")
                for item in ls:
                    need(type(item) is dict and item.get("Key") == key and
                         type(item.get("IsLatest")) is bool, "unexpected history key")
                    vid = item.get("VersionId")
                    check_version(vid)
                    need(vid not in ids, "duplicate version")
                    ids.add(vid)
                    dst.append((vid, item["IsLatest"]))
            if not d["IsTruncated"]:
                need(not d.get("NextKeyMarker") and not d.get("NextVersionIdMarker"),
                     "unexpected terminal cursor")
                return versions, markers
            cursor = (d.get("NextKeyMarker"), d.get("NextVersionIdMarker"))
            need(cursor[0] == key and opaque(cursor[1]) and cursor not in cursors,
                 "invalid pagination")
            cursors.add(cursor)
            p.update(KeyMarker=cursor[0], VersionIdMarker=cursor[1])

    def empty(self, actor, key):
        need(self.history(actor, key) == ([], []), "prior version or marker")

    def readback(self, actor, key, body, ack):
        need(ack.status == 200 and set(ack.data) == {"VersionId", "ChecksumSHA256"},
             "PUT ACK invalid")
        v = ack.data["VersionId"]
        check_version(v)
        need(ack.data["ChecksumSHA256"] == checksum(body), "ACK checksum mismatch")
        p = {**self.common(), "Key": key, "VersionId": v}
        got = self.call(actor, "GetObject", {**p, "ChecksumMode": "ENABLED"})
        need(got.status == 200 and
             got.data == {"VersionId": v, "ChecksumSHA256": checksum(body),
                          "Body": body, "ContentLength": len(body),
                          "ServerSideEncryption": "AES256"}, "GET mismatch")
        ret = self.call(actor, "GetObjectRetention", p)
        need(ret.status == 200 and ret.data == {"Retention": {
            "Mode": "COMPLIANCE",
            "RetainUntilDate": utc(self.bundle["retention_cutoff"])}},
             "retention mismatch")
        need(self.history(actor, key) == ([(v, True)], []), "nonunique version")
        result = {"key": key, "version_id": v, "body_sha256": sha(body),
                  "checksum": checksum(body), "ack_request_id": ack.request_id,
                  "get_request_id": got.request_id,
                  "retention_request_id": ret.request_id,
                  "retention_epoch": self.bundle["retention_cutoff"],
                  "writer_actor_evidence": ack.actor_evidence,
                  "readback_actor_evidence": self.identity[actor]}
        self.acks.append(result)
        return result

    def create(self, actor, slot, which, reservation=None, concurrent=False):
        key = self.key(slot, which)
        self.empty(actor, key)
        body = self.body(slot, which, reservation)
        params = self.put_params(key, body)
        if concurrent:
            barrier = threading.Barrier(2)
            def contender():
                barrier.wait(timeout=5)
                return self.call(actor, "PutObject", params)
            with ThreadPoolExecutor(max_workers=2) as pool:
                fs = [pool.submit(contender) for _ in range(2)]
                rs = [f.result() for f in fs]
            need(sorted(r.status for r in rs) == [200, 412], "competition invalid")
            winner = next(r for r in rs if r.status == 200)
        else:
            winner = self.call(actor, "PutObject", params)
        binding = self.readback(actor, key, body, winner)
        return binding, winner

    def _dispatch(self, slot, permit):
        # No externally accepted token; even internal matching object is one-use.
        self._auth("supervisor")
        with self.lock:
            if (slot not in ("A", "B", "C") or permit is None or
                    permit is not self._admissions.get(slot) or slot in self._latched):
                return False
            self._latched.add(slot)
            self.effect += 1
            return True

    def run_abc(self):
        with self.lock:
            need(not self._ran, "no rerun")
            self._ran = True
        try:
            a, a_ack = self.create("coordinator", "A", "reservation", concurrent=True)
            a = self.readback("supervisor", self.key("A", "reservation"),
                              self.body("A", "reservation"), a_ack)
            c, ack = self.create("supervisor", "A", "consumption", a, concurrent=True)
            need(c["ack_request_id"] == ack.request_id, "ACK binding")
            self._admissions["A"] = ack
            need(self._dispatch("A", ack), "A latch")
            # Repeated GET and dispatch cannot reopen this latch.
            body = self.body("A", "consumption", a)
            self.readback("supervisor", self.key("A", "consumption"), body, ack)
            need(not self._dispatch("A", ack) and self.effect == 1, "duplicate dispatch")
            b, b_ack = self.create("coordinator", "B", "reservation")
            b = self.readback("supervisor", self.key("B", "reservation"),
                              self.body("B", "reservation"), b_ack)
            _, b_c_ack = self.create("supervisor", "B", "consumption", b)
            # Suppress B gate admission, while retaining audit-only direct ACK.
            # Its independently unused slot cannot be masked by A's consumed latch.
            need(not self._dispatch("B", None), "B dispatched")
            self.readback("supervisor", self.key("B", "consumption"),
                          self.body("B", "consumption", b), b_c_ack)
            need(not self._dispatch("B", b_c_ack), "B recovered via audit ACK/readback")
            _, c_r_ack = self.create("coordinator", "C", "reservation")
            self.empty("supervisor", self.key("C", "consumption"))
            need(not self._dispatch("C", c_r_ack) and not self._dispatch("C", None)
                 and self.effect == 1, "C dispatched")
            need(self._latched == {"A"}, "per-slot latch mismatch")
            return {"A": 1, "B": 0, "C": 0,
                    "network_ack_loss": "NOT_ESTABLISHED",
                    "runtime_authorization": "HOLD"}
        except Exception:
            self.counter.stop()
            raise Halt("A/B/C witness HOLD; no retry") from None

    def p_matrix(self):
        """Fixed <=12 negative attempts, no added keys or retention extension."""
        r, c = (self.key("P", x) for x in ("reservation", "consumption"))
        body = self.body("P", "reservation")
        base = self.put_params(r, body)
        cases = [("cross_to_c", "coordinator", {**base, "Key": c}),
                 ("cross_to_r", "supervisor", base)]
        for label, delete, override in [
            ("missing_if", "IfNoneMatch", {}), ("wrong_if", None, {"IfNoneMatch": "not-star"}),
            ("missing_mode", "ObjectLockMode", {}), ("missing_date", "ObjectLockRetainUntilDate", {}),
            ("wrong_mode", None, {"ObjectLockMode": "GOVERNANCE"}),
            ("earlier_date", None, {"ObjectLockRetainUntilDate": utc(self.bundle["retention_cutoff"]-3600)}),
            ("missing_sse", "ServerSideEncryption", {})]:
            p = dict(base)
            if delete:
                del p[delete]
            p.update(override)
            cases.append((label, "coordinator", p))
        return tuple(cases)

    def run_p(self):
        try:
            need(self._ran and self.effect == 1 and not self.probes, "P ordering")
            r, c = (self.key("P", x) for x in ("reservation", "consumption"))
            for k in (r, c):
                self.empty("supervisor", k)
            for label, actor, p in self.p_matrix():
                resp = self.call(actor, "PutObject", p)
                need(resp.status in (400, 403, 412), "P negative unexpected result")
                self.probes.append({"probe": label, "result": "REQUEST_REJECTED",
                                    "http_status": resp.status, "request_id": resp.request_id})
                for k in (r, c):
                    self.empty("supervisor", k)
            bound, ack = self.create("coordinator", "P", "reservation")
            for actor in ("coordinator", "supervisor"):
                for exact in (False, True):
                    p = {**self.common(), "Key": r}
                    if exact:
                        p["VersionId"] = bound["version_id"]
                    resp = self.call(actor, "DeleteObject", p)
                    need(resp.status == 403, "P delete not refused")
                    self.readback(actor, r, self.body("P", "reservation"), ack)
                    self.probes.append({"probe": "DeleteObjectVersion" if exact else "DeleteObject",
                                        "actor": actor, "request_id": resp.request_id,
                                        "result": "LOCKED_VERSION_DELETE_REJECTED" if exact else "MARKER_DELETE_REJECTED",
                                        "iam_deny": "HOLD_REQUIRES_EFFECTIVE_POLICY_CHAIN"})
            return {"probes": tuple(self.probes), "runtime_authorization": "HOLD"}
        except Exception:
            self.counter.stop()
            raise Halt("P witness HOLD; no retry") from None


def activate_live(*args, **kwargs):
    raise Halt("HOLD: S3-A live transport and independently authenticated identity not established")


if __name__ == "__main__":
    raise SystemExit("HOLD: offline witness protocol only")
