"""AWS-specific non-activating authorization contract candidate.

Only canonical synthetic evidence is compared. No AWS reads, signature validation,
independent reviewer/Owner authentication, Grant issuance, receipt consumption,
credential access, or live execution is implemented. A signed IID authenticates
historic EC2 identity evidence, not an authorization decision.
"""
from dataclasses import dataclass, field
import re

from authorization import (Hold, JOB_RESERVE, MAX_GRANT, canonical, digest,
                           digest_id, gitsha, hex64, json_object, need, utc_epoch)

DOMAIN = "CJ_P026_AWS_REQUEST_V1"
REVIEW_DOMAIN = "CJ_P026_AWS_INDEPENDENT_REVIEW_V1"
OWNER_DOMAIN = "CJ_P026_AWS_OWNER_APPROVAL_V1"
ONCE_DOMAIN = "CJ_P026_AWS_EXERCISE_ONCE_V1"
STAGE = "G02_SYNTHETIC_0009_RESTORE_0010"
SCOPE = "AWS_DISTINCT_ACCOUNT_SYNTHETIC_PAIR_NO_PRODUCTION_NO_R2E_RELEASE"
HOST = {"account_id", "region", "availability_zone_id", "instance_id", "instance_type",
        "image_id", "launch_time", "eni_id", "volume_id", "iid_document_sha256",
        "iid_signature_sha256", "control_plane_sha256", "guest_evidence_sha256",
        "host_key_sha256", "boot_id_sha256"}
PINS = {"source", "recovery", "source_sha", "backend_sha256", "dependency_lock_sha256",
        "image_manifest", "image_config", "helper_manifest", "helper_config",
        "source_plan_sha256", "recovery_plan_sha256", "mutation_recipe_sha256",
        "installation_manifest_sha256", "mysql_archive_sha256",
        "source_install_plan_sha256", "recovery_install_plan_sha256"}
REQUEST = {"schema", "exercise_id", "stage", "scope", "attempt", "pins", "nonce_sha256", "expires"}
REVIEW = {"schema", "scope", "decision", "request_sha256", "reviewed_at", "evidence_sha256"}
OWNER = {"schema", "scope", "decision", "request_sha256", "review_sha256", "issued_at", "evidence_sha256"}


def _object(raw, fields):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_GRANT, "AWS evidence size")
    v = json_object(raw)
    need(set(v) == fields and canonical(v) == raw, "AWS evidence shape or noncanonical bytes")
    return v


def _match(value, pattern):
    return type(value) is str and re.fullmatch(pattern, value) is not None


def _time(s):
    need(_match(s, r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z"), "AWS UTC shape")
    return utc_epoch(s)


def _host(h):
    need(type(h) is dict and set(h) == HOST, "AWS host pin shape")
    need(_match(h["account_id"], r"[0-9]{12}") and h["region"] == "eu-west-2"
         and _match(h["availability_zone_id"], r"euw2-az[1-9][0-9]*")
         and h["instance_type"] == "t3.small", "AWS account, region, AZ or type")
    for key, prefix in (("instance_id","i-"), ("image_id","ami-"),
                        ("eni_id","eni-"), ("volume_id","vol-")):
        need(_match(h[key], prefix + r"[0-9a-f]{17}"), "AWS resource identity")
    need(all(hex64(h[k]) for k in HOST if k.endswith("_sha256")), "AWS host evidence digest")
    return _time(h["launch_time"])


def _pins(p):
    need(type(p) is dict and set(p) == PINS, "AWS pins shape")
    s, t = p["source"], p["recovery"]
    launched = [_host(h) for h in (s, t)]
    distinct = ("account_id", "availability_zone_id", "instance_id", "eni_id",
                "volume_id", "iid_document_sha256", "iid_signature_sha256",
                "guest_evidence_sha256", "host_key_sha256", "boot_id_sha256")
    need(all(s[k] != t[k] for k in distinct) and s["image_id"] == t["image_id"],
         "source/recovery alias or unreviewed AMI mismatch")
    need(gitsha(p["source_sha"]) and all(hex64(p[k]) for k in PINS if k.endswith("_sha256"))
         and all(digest_id(p[k]) for k in ("image_manifest","image_config","helper_manifest","helper_config")),
         "AWS artifact identity")
    return launched


@dataclass(frozen=True)
class AwsCandidateBinding:
    """Immutable comparison evidence; deliberately not a consumed or executable lease."""
    request_bytes: bytes = field(repr=False)
    pins_bytes: bytes = field(repr=False)
    review_bytes: bytes = field(repr=False)
    owner_bytes: bytes = field(repr=False)
    request_sha256: str
    once_key: str
    expires: int
    deadline_ns: int
    kind: str = "AWS_OFFLINE_BINDING_ONLY"
    runtime_authorization: str = "HOLD"
    consumed: bool = False

    @property
    def pins(self):
        return json_object(self.pins_bytes)


def evaluate_candidate(request_raw, *, expected_pins_raw, review_raw, owner_raw, now, monotonic_ns):
    """Check shape, exact independently supplied pins/receipt bytes and chronology.

    The expected pins and review/Owner records must eventually come from a trusted,
    independently authenticated source, not the request or the guest. That transport
    is NOT implemented here. Even structurally valid arbitrary inputs result only in
    HOLD candidate evidence, not an authorization or an executable capability.
    The proposed one-use namespace is exercise+stage, not a renewable nonce or host;
    its durable external consumption/unknown-delivery fence remains a live gate.
    """
    try:
        q = _object(request_raw, REQUEST)
        p = _object(expected_pins_raw, PINS)
        r = _object(review_raw, REVIEW)
        o = _object(owner_raw, OWNER)
        need(q["schema"] == DOMAIN and q["stage"] == STAGE and q["scope"] == SCOPE
             and type(q["attempt"]) is int and q["attempt"] == 1 and hex64(q["nonce_sha256"]),
             "AWS request domain, scope or attempt")
        need(canonical(q["pins"]) == expected_pins_raw, "AWS request pin drift")
        launched = _pins(p)
        m = re.fullmatch(r"P026-([0-9]{8})T([0-9]{6})Z", q["exercise_id"]) if type(q["exercise_id"]) is str else None
        need(m is not None, "AWS exercise identity")
        d, t = m.groups()
        t0 = _time(f"{d[:4]}-{d[4:6]}-{d[6:]}T{t[:2]}:{t[2:4]}:{t[4:]}Z")
        qhash = digest(request_raw)
        need(r["schema"] == REVIEW_DOMAIN and r["scope"] == SCOPE
             and r["decision"] == "PASS_SCOPED_AWS_EXECUTION_BOUNDARY"
             and r["request_sha256"] == qhash and hex64(r["evidence_sha256"]),
             "AWS distinct review binding")
        need(o["schema"] == OWNER_DOMAIN and o["scope"] == SCOPE
             and o["decision"] == "AUTHORIZE_AWS_REQUEST_ONCE"
             and o["request_sha256"] == qhash and o["review_sha256"] == digest(review_raw)
             and hex64(o["evidence_sha256"]) and o["evidence_sha256"] != r["evidence_sha256"],
             "AWS distinct Owner binding")
        reviewed, issued, expires = r["reviewed_at"], o["issued_at"], q["expires"]
        need(all(type(x) is int for x in (reviewed, issued, expires, now, monotonic_ns))
             and monotonic_ns >= 0 and t0 <= min(launched) and max(launched) <= reviewed < issued <= now
             and now + JOB_RESERVE < expires <= min(issued + 1800, t0 + 48 * 3600),
             "AWS exercise, review, approval or deadline chronology")
        once = digest(canonical({"schema": ONCE_DOMAIN, "exercise_id": q["exercise_id"],
                                 "stage": STAGE, "scope": SCOPE}))
        return AwsCandidateBinding(request_raw, expected_pins_raw, review_raw, owner_raw,
                                   qhash, once, expires, monotonic_ns + (expires-now)*10**9)
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError, RecursionError):
        raise Hold("malformed AWS candidate evidence") from None


def activate_live(*args, **kwargs):
    raise Hold("AWS offline contract only: trusted issuance, receipt consumption and live acceptance HOLD")
