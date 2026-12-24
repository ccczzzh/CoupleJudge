"""Offline Ed25519 verification candidate for the AWS P0-26 receipt contract.

Uses the existing reviewed cryptography dependency. No private keys, signer
enrollment, signing/issuance, live role trust, AWS identity attestation or
dispatcher is implemented. The externally designated policy digest and ledger
anchor must eventually be obtained by a trusted coordinator, not from a
request. Successful comparison means only HOLD-qualified review evidence.
"""
from dataclasses import dataclass, field

from authorization import Hold, canonical, digest, hex64, need
from aws_authorization import (AwsCandidateBinding, HOST, DOMAIN, REVIEW_DOMAIN,
                               OWNER_DOMAIN, REVIEW, OWNER, STAGE, SCOPE, _object, evaluate_candidate)

POLICY_DOMAIN = "CJ_P026_AWS_SIGNER_POLICY_V1"
SIGNATURE_DOMAIN = "CJ_P026_AWS_ED25519_DOCUMENT_V1"
ROLES = ("request_authority", "independent_reviewer", "owner")
DOCUMENT_DOMAINS = dict(zip(ROLES, (DOMAIN, REVIEW_DOMAIN, OWNER_DOMAIN)))
POLICY_FIELDS = {"schema", "scope", "stage", "ledger_anchor_sha256", "role_keys"}
MAX_EVIDENCE_BYTES = 4 * 1024 * 1024  # per-record review-candidate bound; no file/network access


def signature_message(role, raw, policy_sha256):
    """Explicit detached-signature preimage, not an issuer or signing operation."""
    need(type(role) is str and role in DOCUMENT_DOMAINS and type(raw) is bytes
         and hex64(policy_sha256), "AWS signature preimage")
    return canonical({"schema": SIGNATURE_DOMAIN, "role": role, "document_schema": DOCUMENT_DOMAINS[role],
                      "document_sha256": digest(raw), "policy_sha256": policy_sha256})


def _evidence(raw, expected):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_EVIDENCE_BYTES
         and digest(raw) == expected, "AWS supplied evidence digest or size mismatch")


@dataclass(frozen=True)
class SignedAwsComparison:
    """Only immutable local signature/byte-comparison evidence, never a lease."""
    candidate: AwsCandidateBinding = field(repr=False)
    policy_sha256: str
    ledger_anchor_sha256: str
    signature_binding_sha256: str
    runtime_authorization: str = "HOLD"
    consumed: bool = False


def verify_candidate(request_raw, *, expected_pins_raw, review_raw, owner_raw,
                     policy_raw, policy_sha256, signatures, review_evidence,
                     owner_evidence, host_evidence, now, monotonic_ns):
    """Verify three distinct role signatures and exact supplied evidence bytes.

    This validates signatures against supplied pinned Ed25519 public keys, not
    the actual identities of human signers, their trust-anchor enrollment or
    the truth of their assertions. Signed IID bytes remain identity evidence;
    AWS platform signature verification, authenticated current control-plane /
    Guest observations and coordinator policy enrollment remain separate gates.
    Only the previous AWS candidate chronology is reused; no Hosted identity,
    mutable Grant, actual ledger consumption or live action occurs here.
    """
    try:
        need(hex64(policy_sha256) and type(policy_raw) is bytes
             and digest(policy_raw) == policy_sha256, "AWS external signer policy pin")
        policy = _object(policy_raw, POLICY_FIELDS)
        keys = policy["role_keys"]
        need(policy["schema"] == POLICY_DOMAIN and policy["scope"] == SCOPE
             and policy["stage"] == STAGE and hex64(policy["ledger_anchor_sha256"])
             and type(keys) is dict and set(keys) == set(ROLES)
             and all(hex64(v) for v in keys.values()) and len(set(keys.values())) == 3,
             "AWS pinned signer policy role separation")
        need(type(signatures) is dict and set(signatures) == set(ROLES)
             and all(type(v) is bytes and len(v) == 64 for v in signatures.values()),
             "AWS detached signature shape")
        signatures = dict(signatures)
        previous = evaluate_candidate(request_raw, expected_pins_raw=expected_pins_raw,
                         review_raw=review_raw, owner_raw=owner_raw, now=now,
                         monotonic_ns=monotonic_ns)
        review, owner = _object(review_raw, REVIEW), _object(owner_raw, OWNER)
        _evidence(review_evidence, review["evidence_sha256"])
        _evidence(owner_evidence, owner["evidence_sha256"])
        need(type(host_evidence) is dict and set(host_evidence) == {"source","recovery"},
             "AWS host evidence pair shape")
        pins = previous.pins
        fields = {k for k in HOST if k.endswith("_sha256")}
        for role in ("source", "recovery"):
            row = host_evidence[role]
            need(type(row) is dict and set(row) == fields, "AWS host evidence fields")
            for k in fields:
                _evidence(row[k], pins[role][k])
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
        except ImportError:
            raise Hold("AWS Ed25519 verification dependency unavailable") from None
        for role, raw in zip(ROLES, (request_raw, review_raw, owner_raw)):
            try:
                key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(keys[role]))
                key.verify(signatures[role], signature_message(role, raw, policy_sha256))
            except (InvalidSignature, UnsupportedAlgorithm, ValueError):
                raise Hold("AWS detached signature verification failed") from None
        binding = digest(canonical({"schema":"CJ_P026_AWS_SIGNATURE_COMPARISON_V1",
            "request_sha256":previous.request_sha256, "policy_sha256":policy_sha256,
            "ledger_anchor_sha256":policy["ledger_anchor_sha256"],
            "signature_sha256":{k:digest(signatures[k]) for k in ROLES}}))
        return SignedAwsComparison(previous,policy_sha256,policy["ledger_anchor_sha256"],binding)
    except (KeyError, TypeError, ValueError, AttributeError, IndexError, OverflowError, RecursionError):
        raise Hold("malformed AWS signature candidate") from None


def activate_live(*_args, **_kwargs):
    raise Hold("AWS signature comparison only; trust-anchor enrollment and runtime authorization HOLD")
