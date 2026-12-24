"""Read-only, root-controlled trust material ingress candidate for P0-26.

The enrollment digest must be independently obtained by the designated Owner
coordinator, NOT parsed from a request. No enrollment or signing operation,
private key, credential, live authority, or install invocation is provided.
Root ancestry/byte checks cannot prove privileged host integrity or human identity.
"""
from dataclasses import dataclass
import os
import stat
import time
from contextlib import contextmanager

from authorization import Hold, digest, hex64, need
from aws_authorization import _object, SCOPE, STAGE, PINS, _pins
from aws_signature_verifier import POLICY_DOMAIN, POLICY_FIELDS, ROLES, verify_candidate

TRUST_DIRECTORY = "/etc/couplejudge/p026-authority"
ENROLLMENT_FIELDS = {"schema", "scope", "stage", "policy_sha256", "ledger_anchor_sha256",
                     "expected_pins_sha256", "role_identity_evidence", "not_before", "expires"}
ENROLLMENT_DOMAIN = "CJ_P026_AWS_EXTERNAL_ENROLLMENT_V1"
MAX_FILE = 16384


def _identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid, st.st_nlink,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns)


@contextmanager
def _owned_directory(path, uid, *, base="/"):
    """Walk without symlinks; private final directory, non-writable ancestry.

    base is internal fixture support only; public ingress uses the literal root.
    The caller must exclude other privileged writers separately.
    """
    need(type(path) is str and path.startswith("/") and path != "/" and
         all(p not in ("", ".", "..") for p in path[1:].split("/")), "invalid trust path")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(base, flags)
    try:
        for part in path[1:].split("/"):
            st = os.fstat(fd)
            need(st.st_uid == uid and st.st_mode & 0o022 == 0, "writable trust ancestry")
            new = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = new
        st = os.fstat(fd)
        need(st.st_uid == uid and stat.S_IMODE(st.st_mode) == 0o700,
             "trust directory ownership/mode")
        yield fd
        need(_identity(st) == _identity(os.fstat(fd)), "trust directory changed during read")
    finally:
        os.close(fd)


def _read_owned(fd, name, uid, *, max_bytes=MAX_FILE):
    need(type(name) is str and name not in ("", ".", "..") and "/" not in name,
         "invalid trust filename")
    child = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=fd)
    try:
        s = os.fstat(child)
        need(stat.S_ISREG(s.st_mode) and s.st_uid == uid and s.st_nlink == 1
             and stat.S_IMODE(s.st_mode) == 0o400 and 0 < s.st_size <= max_bytes,
             "trust file ownership, mode or size")
        data = bytearray()
        while len(data) <= s.st_size:
            block = os.read(child, min(65536, s.st_size + 1 - len(data)))
            if not block:
                break
            data.extend(block)
        need(len(data) == s.st_size and _identity(s) == _identity(os.fstat(child))
             == _identity(os.stat(name, dir_fd=fd, follow_symlinks=False)),
             "trust file replaced or changed")
        return bytes(data)
    finally:
        os.close(child)


@dataclass(frozen=True, slots=True)
class EnrolledMaterial:
    enrollment_sha256: str
    policy_raw: bytes
    ledger_anchor_raw: bytes
    expected_pins_raw: bytes
    expires: int
    status: str = "READBACK_ONLY_IDENTITY_TRUST_NOT_ESTABLISHED"


def _read_material(fd, uid, expected_enrollment_sha256, now):
    need(hex64(expected_enrollment_sha256) and type(now) is int, "external enrollment pin")
    raw = _read_owned(fd, "enrollment.json", uid)
    need(digest(raw) == expected_enrollment_sha256, "external enrollment mismatch")
    enrollment = _object(raw, ENROLLMENT_FIELDS)
    refs = enrollment["role_identity_evidence"]
    need(enrollment["schema"] == ENROLLMENT_DOMAIN and enrollment["scope"] == SCOPE
         and enrollment["stage"] == STAGE and type(refs) is dict and set(refs) == set(ROLES)
         and all(hex64(x) for x in refs.values()) and len(set(refs.values())) == len(ROLES)
         and type(enrollment["not_before"]) is int and type(enrollment["expires"]) is int
         and enrollment["not_before"] <= now < enrollment["expires"], "enrollment scope or expiry")
    files = ("policy.json", "ledger.json", "expected-pins.json")
    policy, anchor, pins = (_read_owned(fd, name, uid) for name in files)
    need(all(digest(v) == enrollment[k] for v, k in zip((policy, anchor, pins),
         ("policy_sha256", "ledger_anchor_sha256", "expected_pins_sha256"))), "enrollment bytes mismatch")
    pol = _object(policy, POLICY_FIELDS)
    keys = pol["role_keys"]
    need(pol["schema"] == POLICY_DOMAIN and pol["scope"] == SCOPE and pol["stage"] == STAGE
         and pol["ledger_anchor_sha256"] == digest(anchor) and type(keys) is dict
         and set(keys) == set(ROLES) and all(hex64(v) for v in keys.values())
         and len(set(keys.values())) == len(ROLES), "enrolled policy role/ledger mismatch")
    _pins(_object(pins, PINS))
    need(_read_owned(fd, "enrollment.json", uid) == raw, "enrollment drift")
    return EnrolledMaterial(expected_enrollment_sha256, policy, anchor, pins, enrollment["expires"])


def load_material(expected_enrollment_sha256):
    """Literal root path, read only, no caller-supplied policy/ledger/pins."""
    try:
        need(os.geteuid() == 0, "designated coordinator root required")
        with _owned_directory(TRUST_DIRECTORY, 0) as fd:
            return _read_material(fd, 0, expected_enrollment_sha256, int(time.time()))
    except (OSError, TypeError, ValueError, KeyError, OverflowError, RecursionError):
        raise Hold("external enrollment readback HOLD") from None


def compare_enrolled(request_raw, *, expected_enrollment_sha256, review_raw, owner_raw,
                     signatures, review_evidence, owner_evidence, host_evidence):
    """Use actual root readback and existing verifier, never return a live lease."""
    m = load_material(expected_enrollment_sha256)
    now = int(time.time())
    need(now < m.expires, "trust enrollment expired")
    result = verify_candidate(request_raw, expected_pins_raw=m.expected_pins_raw,
                              review_raw=review_raw, owner_raw=owner_raw,
                              policy_raw=m.policy_raw, policy_sha256=digest(m.policy_raw),
                              signatures=signatures, review_evidence=review_evidence,
                              owner_evidence=owner_evidence, host_evidence=host_evidence,
                              now=now, monotonic_ns=time.monotonic_ns())
    need(result.candidate.expires <= m.expires, "request exceeds enrollment expiration")
    need(load_material(expected_enrollment_sha256) == m, "enrolled material drift")
    return result


def activate_live(*args, **kwargs):
    raise Hold("real Owner enrollment, external trust and actual authorization remain HOLD")
