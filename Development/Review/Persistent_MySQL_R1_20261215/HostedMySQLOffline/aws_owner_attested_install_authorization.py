"""Offline B contract comparison only; no signer, reservation writer or dispatcher.

Owner-attested review bytes are not a reviewer signature or proof of identity.
Externally pinned enrollment, actual authorities and every live ingress remain
unestablished. Even complete matching inputs cannot authorize an operation.
"""
from dataclasses import dataclass
import re

from authorization import Hold, JOB_RESERVE, canonical, digest, hex64, need
from aws_authorization import HOST, _host, _object, _time
from aws_signature_verifier import _evidence
from aws_install_no_start import installation_manifest_sha256

SCOPE = "AWS_SYNTHETIC_SIX_DEB_NO_START_INSTALL_PREPARATION_ONLY"
GRADE = "OWNER_ATTESTED_REVIEW_NOT_REVIEWER_SIGNATURE"
POLICY = "CJ_P026_B_INSTALL_POLICY_V1"
ENROLLMENT = "CJ_P026_B_INSTALL_ENROLLMENT_V1"
PINS = "CJ_P026_B_INSTALL_EXPECTED_PINS_V1"
REQUEST = "CJ_P026_B_INSTALL_REQUEST_V1"
REVIEW = "CJ_P026_B_INSTALL_REVIEW_RECEIPT_V1"
OWNER = "CJ_P026_B_INSTALL_OWNER_ATTESTATION_V1"
SIGNATURE = "CJ_P026_B_INSTALL_ED25519_V1"
SLOT = "CJ_P026_B_INSTALL_SLOT_V1"
SLOT_MANIFEST = "CJ_P026_B_INSTALL_SLOT_MANIFEST_V1"
ANCHOR = "CJ_P026_B_INSTALL_AUTHORITY_ANCHOR_V1"
WINDOW = "CJ_P026_B_INSTALL_WINDOW_V1"
PRIOR = "CJ_P026_B_INSTALL_PRIOR_REFERENCE_V1"
SOURCE_INSTALL = "CJ_P026_B_INSTALL_SOURCE_ACCEPTANCE_REFERENCE_V1"
RESERVATION = "CJ_P026_B_INSTALL_RESERVATION_REFERENCE_V1"
ROLES = ("request_authority", "owner")
STAGES = ("READBACK", "GUARD_SIMULATION", "INSTALL_NO_START")
TARGETS = ("source", "recovery")

POLICY_FIELDS = {"schema", "scope", "evidence_grade", "risk_acceptance_sha256",
                 "ledger_anchor_sha256", "slot_manifest_sha256", "role_keys"}
ENROLLMENT_FIELDS = {"schema", "scope", "policy_sha256", "ledger_anchor_sha256",
                     "slot_manifest_sha256", "expected_pins_sha256",
                     "role_identity_evidence", "review_channel_binding_sha256",
                     "not_before", "expires"}
PINS_FIELDS = {"schema", "scope", "exercise_id", "authority_epoch_sha256",
               "slot_manifest_sha256", "source_host", "recovery_host",
               "target_role", "stage", "boot_id_sha256", "window_binding_sha256",
               "installation_manifest_sha256", "exact_stage_plan_sha256",
               "previous_stage_evidence_sha256"}
REQUEST_FIELDS = {"schema", "scope", "evidence_grade", "exercise_id",
                  "authority_epoch_sha256", "stage", "target_role", "attempt",
                  "challenge_sha256", "policy_sha256", "enrollment_sha256",
                  "expected_pins_sha256", "slot_manifest_sha256", "requested_at",
                  "expires"}
REVIEW_FIELDS = {"schema", "scope", "evidence_grade", "request_sha256",
                 "policy_sha256", "enrollment_sha256", "stage", "target_role",
                 "decision", "reviewed_at", "review_evidence_sha256",
                 "review_channel_binding_sha256"}
OWNER_FIELDS = {"schema", "scope", "evidence_grade", "request_sha256",
                "review_receipt_sha256", "review_evidence_sha256",
                "owner_decision_evidence_sha256", "policy_sha256",
                "enrollment_sha256", "authority_epoch_sha256", "stage",
                "target_role", "challenge_sha256", "decision", "issued_at",
                "expires"}
SLOT_FIELDS = {"schema", "scope", "exercise_id", "authority_epoch_sha256", "slots"}
ANCHOR_FIELDS = {"schema", "scope", "exercise_id", "authority_epoch_sha256",
                 "authority_version_sha256", "t0", "operation_cutoff", "absolute_exit"}
WINDOW_FIELDS = {"schema", "scope", "exercise_id", "authority_epoch_sha256",
                 "stage", "target_role", "boot_id_sha256", "not_before", "expires"}
PRIOR_FIELDS = {"schema", "scope", "exercise_id", "authority_epoch_sha256",
                "stage", "target_role", "previous_stage", "host_sha256",
                "boot_id_sha256", "evidence_sha256", "source_install_evidence_sha256"}


SOURCE_INSTALL_FIELDS = {"schema", "scope", "exercise_id", "authority_epoch_sha256",
                         "stage", "target_role", "host_sha256", "boot_id_sha256",
                         "acceptance_evidence_sha256", "decision"}


def _record(raw, fields, schema, *, graded=False):
    row = _object(raw, fields)
    need(row["schema"] == schema and row["scope"] == SCOPE, "B schema or scope")
    if graded:
        need(row["evidence_grade"] == GRADE, "B evidence grade")
    need(all(hex64(value) for name, value in row.items()
             if name.endswith("_sha256") and name != "source_install_evidence_sha256"),
         "B digest shape")
    return row


def _same(a, b, fields):
    need(all(a[k] == b[k] for k in fields), "B bound field mismatch")


def _exercise_start(exercise_id):
    m = re.fullmatch(r"P026-([0-9]{8})T([0-9]{6})Z", exercise_id) if type(exercise_id) is str else None
    need(m is not None, "B exercise identity")
    d, t = m.groups()
    return _time(f"{d[:4]}-{d[4:6]}-{d[6:]}T{t[:2]}:{t[2:4]}:{t[4:]}Z")


def _pair(p, host_evidence):
    s, r = p["source_host"], p["recovery_host"]
    launches = (_host(s), _host(r))
    distinct = ("account_id", "availability_zone_id", "instance_id", "eni_id",
                "volume_id", "iid_document_sha256", "iid_signature_sha256",
                "guest_evidence_sha256", "host_key_sha256", "boot_id_sha256")
    need(all(s[k] != r[k] for k in distinct) and s["image_id"] == r["image_id"],
         "B host alias or AMI mismatch")
    need(type(host_evidence) is dict and set(host_evidence) == set(TARGETS),
         "B host evidence pair")
    fields = {k for k in HOST if k.endswith("_sha256")}
    for role, host in (("source", s), ("recovery", r)):
        originals = host_evidence[role]
        need(type(originals) is dict and set(originals) == fields,
             "B host evidence fields")
        for k in fields:
            _evidence(originals[k], host[k])
    return launches


def _preimage(role, raw, policy_sha256, enrollment_sha256):
    need(type(role) is str and role in ROLES and type(raw) is bytes
         and hex64(policy_sha256) and hex64(enrollment_sha256), "B signature preimage")
    return canonical({"schema": SIGNATURE, "role": role,
                      "document_schema": REQUEST if role == "request_authority" else OWNER,
                      "document_sha256": digest(raw), "policy_sha256": policy_sha256,
                      "enrollment_sha256": enrollment_sha256})


def _verify(keys, signatures, request_raw, owner_raw, policy_sha, enrollment_sha):
    need(type(keys) is dict and set(keys) == set(ROLES)
         and all(hex64(v) for v in keys.values()) and len(set(keys.values())) == 2,
         "B distinct role keys")
    need(type(signatures) is dict and set(signatures) == set(ROLES)
         and all(type(v) is bytes and len(v) == 64 for v in signatures.values()),
         "B detached signature shape")
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
    except ImportError:
        raise Hold("B Ed25519 verification dependency unavailable") from None
    for role, raw in zip(ROLES, (request_raw, owner_raw)):
        try:
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(keys[role])).verify(
                signatures[role], _preimage(role, raw, policy_sha, enrollment_sha))
        except (InvalidSignature, UnsupportedAlgorithm, ValueError):
            raise Hold("B detached signature verification failed") from None


@dataclass(frozen=True, slots=True)
class BOfflineComparison:
    """Comparison receipt only, does not represent consumption or authority."""
    binding_raw: bytes
    slot_key: str
    deadline_ns: int
    evidence_grade: str = GRADE
    runtime_authorization: str = "HOLD"
    installation_acceptance: str = "HOLD"
    grant_consumed: bool = False


def compare_candidate(*, request_raw, review_raw, owner_raw, policy_raw,
                      enrollment_raw, expected_enrollment_sha256, pins_raw,
                      anchor_raw, slot_manifest_raw, window_raw, exact_stage_plan_raw,
                      previous_stage_raw, previous_evidence, source_install_evidence,
                      review_evidence, owner_evidence, risk_evidence,
                      review_channel_evidence, role_evidence, host_evidence,
                      signatures, now, monotonic_ns):
    """Compare exact supplied bytes and signatures, never trust caller assertions.

    Anchor/window/prior/slot manifest are offline references. Their truth,
    actual service identity, complete prior evidence and windows must be
    independently established at future trusted ingress. No effect callbacks,
    files, network, time sampling or writes. Caller times are comparison inputs,
    not trusted clocks. Every mismatch fails closed.
    """
    try:
        need(hex64(expected_enrollment_sha256)
             and type(enrollment_raw) is bytes
             and digest(enrollment_raw) == expected_enrollment_sha256,
             "B externally supplied enrollment pin")
        e = _record(enrollment_raw, ENROLLMENT_FIELDS, ENROLLMENT)
        po = _record(policy_raw, POLICY_FIELDS, POLICY, graded=True)
        p = _record(pins_raw, PINS_FIELDS, PINS)
        q = _record(request_raw, REQUEST_FIELDS, REQUEST, graded=True)
        r = _record(review_raw, REVIEW_FIELDS, REVIEW, graded=True)
        o = _record(owner_raw, OWNER_FIELDS, OWNER, graded=True)
        a = _record(anchor_raw, ANCHOR_FIELDS, ANCHOR)
        sl = _record(slot_manifest_raw, SLOT_FIELDS, SLOT_MANIFEST)
        w = _record(window_raw, WINDOW_FIELDS, WINDOW)
        pr = _record(previous_stage_raw, PRIOR_FIELDS, PRIOR)
        for obj, key, raw in (
            (e, "policy_sha256", policy_raw), (e, "ledger_anchor_sha256", anchor_raw),
            (e, "slot_manifest_sha256", slot_manifest_raw), (e, "expected_pins_sha256", pins_raw),
            (p, "window_binding_sha256", window_raw),
            (p, "previous_stage_evidence_sha256", previous_stage_raw),
            (q, "enrollment_sha256", enrollment_raw), (q, "expected_pins_sha256", pins_raw),
            (r, "request_sha256", request_raw), (o, "request_sha256", request_raw),
            (o, "review_receipt_sha256", review_raw)):
            need(digest(raw) == obj[key], "B raw reference digest mismatch")
        _same(po, e, ("ledger_anchor_sha256", "slot_manifest_sha256"))
        _same(q, e, ("policy_sha256", "expected_pins_sha256", "slot_manifest_sha256"))
        _same(p, e, ("slot_manifest_sha256",))
        for obj in (r, o):
            _same(obj, q, ("policy_sha256", "enrollment_sha256", "stage", "target_role"))
        for obj in (a, sl, w, pr, p):
            _same(obj, q, ("exercise_id", "authority_epoch_sha256"))
        for obj in (p, w, pr):
            _same(obj, q, ("stage", "target_role"))
        _same(o, q, ("authority_epoch_sha256", "challenge_sha256", "expires"))
        _same(r, o, ("review_evidence_sha256",))
        _same(r, e, ("review_channel_binding_sha256",))
        _same(p, w, ("boot_id_sha256",))
        _same(p, pr, ("boot_id_sha256",))
        stage, target = q["stage"], q["target_role"]
        need(type(stage) is str and stage in STAGES and type(target) is str
             and target in TARGETS and type(q["attempt"]) is int and q["attempt"] == 1,
             "B stage, target or attempt")
        need(sl["slots"] == [{"target_role": t, "stage": s}
                              for t in TARGETS for s in STAGES],
             "B fixed six slots")
        launches = _pair(p, host_evidence)
        host = p[target + "_host"]
        need(host["boot_id_sha256"] == p["boot_id_sha256"]
             and pr["host_sha256"] == digest(canonical(host)), "B exact prior/host boot")
        prev = ("BOOTSTRAP", "READBACK", "GUARD_SIMULATION")[STAGES.index(stage)]
        need(pr["previous_stage"] == prev, "B previous stage reference")
        _evidence(previous_evidence, pr["evidence_sha256"])
        # Recovery installation explicitly carries Source install proof original;
        # no semantic/actual source-install validation is inferred from the hash.
        if target == "recovery" and stage == "INSTALL_NO_START":
            need(hex64(pr["source_install_evidence_sha256"])
                 and pr["source_install_evidence_sha256"] != pr["evidence_sha256"],
                 "B distinct Source install reference required")
            _evidence(source_install_evidence, pr["source_install_evidence_sha256"])
            src = _record(source_install_evidence, SOURCE_INSTALL_FIELDS, SOURCE_INSTALL)
            _same(src, q, ("exercise_id", "authority_epoch_sha256"))
            need(src["target_role"] == "source" and src["stage"] == "INSTALL_NO_START"
                 and src["host_sha256"] == digest(canonical(p["source_host"]))
                 and src["boot_id_sha256"] == p["source_host"]["boot_id_sha256"]
                 and src["decision"] == "PASS_SCOPED_SOURCE_INSTALL_REFERENCE_ONLY",
                 "B Source acceptance reference identity")
        else:
            need(pr["source_install_evidence_sha256"] is None
                 and source_install_evidence is None, "B unexpected Source install reference")
        need(p["installation_manifest_sha256"] == installation_manifest_sha256(),
             "B six package install manifest")
        _evidence(exact_stage_plan_raw, p["exact_stage_plan_sha256"])
        _evidence(risk_evidence, po["risk_acceptance_sha256"])
        _evidence(review_channel_evidence, e["review_channel_binding_sha256"])
        _evidence(review_evidence, r["review_evidence_sha256"])
        _evidence(owner_evidence, o["owner_decision_evidence_sha256"])
        need(o["owner_decision_evidence_sha256"] != r["review_evidence_sha256"],
             "B distinct Owner evidence")
        refs = e["role_identity_evidence"]
        need(type(refs) is dict and set(refs) == set(ROLES)
             and all(hex64(v) for v in refs.values()) and len(set(refs.values())) == 2
             and type(role_evidence) is dict and set(role_evidence) == set(ROLES),
             "B role identity references")
        for role in ROLES:
            _evidence(role_evidence[role], refs[role])
        need(r["decision"] == "PASS_SCOPED_B_INSTALL_STAGE_PLAN"
             and o["decision"] == "AUTHORIZE_B_STAGE_ONCE_OWNER_ATTESTED_REVIEW",
             "B review or Owner decision")
        t0 = _exercise_start(q["exercise_id"])
        times = (a["t0"], a["operation_cutoff"], a["absolute_exit"],
                 e["not_before"], e["expires"], w["not_before"], w["expires"],
                 q["requested_at"], r["reviewed_at"], o["issued_at"],
                 q["expires"], o["expires"], now, monotonic_ns)
        need(all(type(t) is int for t in times) and monotonic_ns >= 0
             and a["t0"] == t0 and t0 < a["operation_cutoff"] < a["absolute_exit"] <= t0 + 48*3600
             and t0 <= min(launches) <= max(launches) <= q["requested_at"]
             and t0 <= e["not_before"] <= q["requested_at"]
             and t0 <= w["not_before"] <= q["requested_at"]
             and q["requested_at"] <= r["reviewed_at"] < o["issued_at"] <= now
             and now + JOB_RESERVE < q["expires"] <= min(o["issued_at"]+1800,
                  e["expires"], w["expires"], a["operation_cutoff"]),
             "B original deadline or chronology")
        _verify(po["role_keys"], signatures, request_raw, owner_raw,
                q["policy_sha256"], expected_enrollment_sha256)
        slot_key = digest(canonical({"schema": SLOT, "authority_epoch_sha256":
                        q["authority_epoch_sha256"], "exercise_id": q["exercise_id"],
                        "stage": stage, "target_role": target}))
        binding = canonical({"schema": RESERVATION, "scope": SCOPE,
            "evidence_grade": GRADE, "exercise_id": q["exercise_id"],
            "stage": stage, "target_role": target, "slot_key": slot_key,
            "request_sha256": digest(request_raw),
            "owner_attestation_sha256": digest(owner_raw),
            "review_receipt_sha256": digest(review_raw),
            "review_evidence_sha256": r["review_evidence_sha256"],
            "host_sha256": digest(canonical(host)),
            "window_binding_sha256": p["window_binding_sha256"],
            "exact_stage_plan_sha256": p["exact_stage_plan_sha256"],
            "previous_stage_evidence_sha256": p["previous_stage_evidence_sha256"],
            "policy_sha256": q["policy_sha256"],
            "enrollment_sha256": expected_enrollment_sha256,
            "expected_pins_sha256": q["expected_pins_sha256"],
            "ledger_anchor_sha256": e["ledger_anchor_sha256"],
            "authority_epoch_sha256": q["authority_epoch_sha256"],
            "authority_version_sha256": a["authority_version_sha256"],
            "signature_sha256": {k: digest(signatures[k]) for k in ROLES},
            "expires": q["expires"], "runtime_authorization": "HOLD",
            "grant_consumed": False})
        return BOfflineComparison(binding, slot_key,
                                  monotonic_ns + (q["expires"]-now)*10**9)
    except (KeyError, TypeError, ValueError, AttributeError, IndexError,
            OverflowError, RecursionError):
        raise Hold("malformed B comparison evidence") from None


def compare_reservation_reference(*, verification, reservation_raw,
                                  expected_reservation_sha256):
    """Check a supplied immutable reference, not actual reservation/consumption.

    No fabricated comparison object accepted: revalidate all raw inputs.
    No check of real S3 version, history, atomicity, or independent provenance.
    """
    need(type(verification) is dict and hex64(expected_reservation_sha256)
         and type(reservation_raw) is bytes
         and digest(reservation_raw) == expected_reservation_sha256,
         "B reservation reference external digest")
    try:
        result = compare_candidate(**verification)
        need(reservation_raw == result.binding_raw, "B reservation reference field/byte mismatch")
        return result
    except (TypeError, ValueError, AttributeError, RecursionError):
        raise Hold("malformed B reservation reference") from None


def activate_live(*args, **kwargs):
    raise Hold("B offline comparison only: external authority and actual execution HOLD")
