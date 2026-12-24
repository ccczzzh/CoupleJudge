"""P0-26 read-only coordinator ledger reconciliation.

No marker creation, replay recovery, retry, clone detection guarantee or actual
Grant consumption. The independently pinned external high-water witness is an
observation supplied through the Owner channel; this cannot authenticate the
witness's origin or exclude a privileged rollback between readback and dispatch.
Those controls remain mandatory before any real reservation/dispatch.
"""
import os
import stat
import time

from authorization import Hold, canonical, digest, hex64, need
from aws_authorization import _object, SCOPE, STAGE
from aws_once_ledger import ANCHOR_FIELDS, ANCHOR_FILE, LEDGER_DOMAIN, RECORD_DOMAIN, RECORD_FILE
from aws_trust_ingress import load_material, _owned_directory, _identity

LEDGER_ROOT = "/var/lib/couplejudge/p026-ledger"
WITNESS_DOMAIN = "CJ_P026_AWS_COORDINATOR_HIGH_WATER_V1"
WITNESS_FIELDS = {"schema", "scope", "stage", "anchor_sha256", "boot_id_sha256",
                  "snapshot_sha256", "exercise_challenge_sha256", "observed_at", "expires"}
RECORD_FIELDS = {"schema", "scope", "stage", "once_key", "request_sha256", "policy_sha256",
                 "ledger_anchor_sha256", "signature_binding_sha256", "review_context_sha256",
                 "expires", "runtime_authorization", "grant_consumed"}
MAX_MARKERS = 4096


def _read_file(fd, name, uid):
    child = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=fd)
    try:
        st = os.fstat(child)
        need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o600
             and st.st_uid == uid and st.st_nlink == 1 and 0 < st.st_size <= 16384,
             "ledger file not exact private regular record")
        result = bytearray()
        while len(result) <= st.st_size:
            data = os.read(child, st.st_size + 1 - len(result))
            if not data:
                break
            result.extend(data)
        need(len(result) == st.st_size and _identity(st) == _identity(os.fstat(child))
             == _identity(os.stat(name, dir_fd=fd, follow_symlinks=False)),
             "ledger file changed")
        return bytes(result)
    finally:
        os.close(child)


def _snapshot(fd, uid, anchor_raw):
    anchor = _object(anchor_raw, ANCHOR_FIELDS)
    st = os.fstat(fd)
    need(anchor["schema"] == LEDGER_DOMAIN and hex64(anchor["ledger_id"])
         and type(anchor["coordinator_uid"]) is int and anchor["coordinator_uid"] == uid
         and type(anchor["device"]) is int and type(anchor["inode"]) is int
         and (anchor["device"], anchor["inode"]) == (st.st_dev, st.st_ino),
         "ledger anchor identity drift")
    need(_read_file(fd, ANCHOR_FILE, uid) == anchor_raw, "ledger anchor bytes drift")
    names = sorted(os.listdir(fd))
    need(ANCHOR_FILE in names and len(names) <= MAX_MARKERS+1, "ledger inventory bound")
    rows = []
    for name in names:
        if name == ANCHOR_FILE:
            continue
        need(name.startswith("once-") and hex64(name[5:]), "unexpected ledger entry")
        child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
        try:
            before = os.fstat(child)
            need(before.st_uid == uid and stat.S_IMODE(before.st_mode) == 0o700
                 and before.st_dev == st.st_dev and os.listdir(child) == [RECORD_FILE],
                 "unknown or partial marker; preserve and quarantine")
            raw = _read_file(child, RECORD_FILE, uid)
            rec = _object(raw, RECORD_FIELDS)
            need(rec["schema"] == RECORD_DOMAIN and rec["scope"] == SCOPE and rec["stage"] == STAGE
                 and rec["once_key"] == name[5:] and rec["ledger_anchor_sha256"] == digest(anchor_raw)
                 and all(hex64(rec[k]) for k in ("request_sha256", "policy_sha256",
                                                "signature_binding_sha256", "review_context_sha256"))
                 and type(rec["expires"]) is int and rec["runtime_authorization"] == "HOLD"
                 and rec["grant_consumed"] is False, "unexpected marker record")
            need(_identity(before) == _identity(os.fstat(child))
                 == _identity(os.stat(name, dir_fd=fd, follow_symlinks=False)),
                 "marker directory drift")
            rows.append([name, digest(raw)])
        finally:
            os.close(child)
    need(sorted(os.listdir(fd)) == names and _identity(st) == _identity(os.fstat(fd))
         and _read_file(fd, ANCHOR_FILE, uid) == anchor_raw, "ledger readback changed")
    return digest(canonical({"anchor_sha256":digest(anchor_raw), "entries":rows}))


def _compare(witness_raw, expected_witness_sha256, anchor_raw, boot_id_sha256,
             snapshot_sha256, exercise_challenge_sha256, now):
    need(type(witness_raw) is bytes and hex64(expected_witness_sha256)
         and digest(witness_raw) == expected_witness_sha256, "external witness pin")
    w = _object(witness_raw, WITNESS_FIELDS)
    need(w["schema"] == WITNESS_DOMAIN and w["scope"] == SCOPE and w["stage"] == STAGE
         and w["anchor_sha256"] == digest(anchor_raw) and hex64(boot_id_sha256)
         and w["boot_id_sha256"] == boot_id_sha256 and hex64(snapshot_sha256)
         and w["snapshot_sha256"] == snapshot_sha256 and hex64(exercise_challenge_sha256)
         and w["exercise_challenge_sha256"] == exercise_challenge_sha256
         and type(now) is int and type(w["observed_at"]) is int and type(w["expires"]) is int
         and w["observed_at"] <= now < w["expires"] <= w["observed_at"]+300,
         "stale or mismatched coordinator high-water witness; preserve and quarantine")
    return canonical({"schema":"CJ_P026_COORDINATOR_READBACK_ONLY_V1",
                      "witness_sha256":expected_witness_sha256, "snapshot_sha256":snapshot_sha256,
                      "runtime_authorization":"HOLD", "grant_consumed":False,
                      "rollback_exclusion":"NOT_ESTABLISHED"})


def compare_current(*, expected_enrollment_sha256, witness_raw, expected_witness_sha256,
                    exercise_challenge_sha256):
    """No write; require literal root and protected enrollment before readback."""
    try:
        m = load_material(expected_enrollment_sha256)
        anchor = _object(m.ledger_anchor_raw, ANCHOR_FIELDS)
        need(anchor["absolute_root"] == LEDGER_ROOT and os.geteuid() == 0, "designated coordinator root")
        with open("/proc/sys/kernel/random/boot_id", "rb") as f:
            boot = digest(f.read(128))
        with _owned_directory(LEDGER_ROOT, 0) as fd:
            snap = _snapshot(fd, 0, m.ledger_anchor_raw)
        now = int(time.time())
        need(now < m.expires and load_material(expected_enrollment_sha256) == m, "enrollment drift")
        result = _compare(witness_raw, expected_witness_sha256, m.ledger_anchor_raw,
                          boot, snap, exercise_challenge_sha256, now)
        with open("/proc/sys/kernel/random/boot_id", "rb") as f:
            need(digest(f.read(128)) == boot, "coordinator boot changed")
        return result
    except (OSError, TypeError, ValueError, KeyError, OverflowError, RecursionError):
        raise Hold("coordinator readback unknown; preserve and quarantine") from None


def activate_live(*args, **kwargs):
    raise Hold("cross-machine authority, anti-rollback and real Grant consumption remain HOLD")
