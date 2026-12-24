"""Candidate atomic one-use reservation on one externally pinned coordinator.

Uses the existing consume_once pattern (exclusive namespace + durable write and
directory fsync), but not the Hosted Run-ID namespace, consumed lease or /run
default. No auto-enrollment, replacement, cleanup or rollback/recovery command.
The explicitly designated ledger must be on a durable, trusted local filesystem;
this module tests that boundary offline and cannot prove durability under power
loss, administrator manipulation, rollback, cloned storage or two coordinators.
Unknown write outcome is terminal, preserve the marker, do not retry. A failed
fsync may not survive a power loss: an unclean/uncertain coordinator MUST be
quarantined, not reopened or reprovisioned. Real authority and dispatcher HOLD.
"""
from dataclasses import dataclass
import os
from pathlib import Path
import stat

from authorization import Hold, canonical, digest, hex64, need
from aws_authorization import _object, STAGE, SCOPE
from aws_signature_verifier import verify_candidate

LEDGER_DOMAIN = "CJ_P026_AWS_COORDINATOR_LEDGER_V1"
ANCHOR_FIELDS = {"schema","ledger_id","absolute_root","device","inode","coordinator_uid"}
ANCHOR_FILE = "ledger.json"
RECORD_FILE = "record.json"
RECORD_DOMAIN = "CJ_P026_AWS_OFFLINE_ATTEMPT_RESERVED_V1"


def _dir(st, uid):
    return stat.S_ISDIR(st.st_mode) and st.st_uid == uid and stat.S_IMODE(st.st_mode) == 0o700


def _id(st):
    return (st.st_dev, st.st_ino)


def _read_exact(dir_fd, name, expected, uid):
    """Only a private single-link ordinary file, exact bytes; never follow a link."""
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
    fd = os.open(name,flags,dir_fd=dir_fd)
    with os.fdopen(fd,"rb") as f:
        s = os.fstat(f.fileno())
        need(stat.S_ISREG(s.st_mode) and s.st_uid == uid and s.st_nlink == 1
             and stat.S_IMODE(s.st_mode) == 0o600 and s.st_size == len(expected)
             and f.read(len(expected)+1) == expected, "AWS ledger file identity or bytes")
        e = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
        need(_id(e) == _id(s), "AWS ledger file path drift")


@dataclass(frozen=True)
class OfflineOnceReceipt:
    """Durable local review marker receipt, deliberately not a consumed Grant."""
    request_sha256: str
    once_key: str
    ledger_anchor_sha256: str
    review_context_sha256: str
    signature_binding_sha256: str
    record_sha256: str
    kind: str = RECORD_DOMAIN
    reservation: str = "OFFLINE_MARKER_DURABLY_WRITTEN"
    runtime_authorization: str = "HOLD"
    consumed: bool = False


def reserve_candidate(*, verification, ledger_anchor_raw, review_context_sha256):
    """Reserve once in the precise ledger bound by the independently pinned policy.

    Reverify raw inputs at this boundary, never accept a fabricated signed
    comparison dataclass. External expected policy sender and trusted durable
    coordinator enrollment are prerequisites, not established here. Context
    digest labels supplied review evidence, not authority to execute a plan.
    The exercise+stage once_key is independent of rotating nonce/signatures/host
    bindings. Its directory is terminal even if empty, torn, or unreadable.
    """
    root_fd = marker_fd = None
    attempted = False
    try:
        need(type(verification) is dict and hex64(review_context_sha256), "AWS reservation input")
        signed = verify_candidate(**verification)
        candidate = signed.candidate
        need(type(ledger_anchor_raw) is bytes
             and digest(ledger_anchor_raw) == signed.ledger_anchor_sha256, "AWS designated ledger pin")
        anchor = _object(ledger_anchor_raw, ANCHOR_FIELDS)
        root = anchor["absolute_root"]
        uid = anchor["coordinator_uid"]
        need(anchor["schema"] == LEDGER_DOMAIN and hex64(anchor["ledger_id"])
             and type(root) is str and root.startswith("/") and root != "/"
             and str(Path(root)) == root and ".." not in Path(root).parts and "\x00" not in root
             and type(uid) is int and uid == os.geteuid()
             and all(type(anchor[k]) is int and anchor[k] > 0 for k in ("device","inode")),
             "AWS ledger anchor shape or principal")
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        root_fd = os.open(root, flags)
        root_id = (anchor["device"], anchor["inode"])
        def check_root():
            st = os.fstat(root_fd)
            e = os.stat(root,follow_symlinks=False)
            need(_dir(st,uid) and _dir(e,uid) and _id(st) == root_id == _id(e),
                 "AWS authoritative ledger directory drift")
        check_root()
        _read_exact(root_fd,ANCHOR_FILE,ledger_anchor_raw,uid)
        need(hex64(candidate.once_key), "AWS once namespace")
        name = "once-"+candidate.once_key
        record = canonical({"schema":RECORD_DOMAIN,"scope":SCOPE,"stage":STAGE,
            "once_key":candidate.once_key,"request_sha256":candidate.request_sha256,
            "policy_sha256":signed.policy_sha256,"ledger_anchor_sha256":signed.ledger_anchor_sha256,
            "signature_binding_sha256":signed.signature_binding_sha256,
            "review_context_sha256":review_context_sha256,"expires":candidate.expires,
            "runtime_authorization":"HOLD","grant_consumed":False})
        # Single atomic namespace claim across cooperative coordinator processes.
        # Never remove, overwrite, recover or parse an existing attempt as reusable.
        attempted = True
        os.mkdir(name, mode=0o700, dir_fd=root_fd)
        os.fsync(root_fd)
        marker_fd = os.open(name,flags,dir_fd=root_fd)
        marker = os.fstat(marker_fd)
        def check_marker():
            s = os.fstat(marker_fd)
            e = os.stat(name, dir_fd=root_fd, follow_symlinks=False)
            need(_dir(s,uid) and _dir(e,uid) and s.st_dev == root_id[0]
                 and _id(s) == _id(e) == _id(marker), "AWS once marker drift")
        check_marker()
        fd = os.open(RECORD_FILE, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,
                     0o600,dir_fd=marker_fd)
        with os.fdopen(fd,"wb") as f:
            f.write(record)
            f.flush()
            os.fsync(f.fileno())
        os.fsync(marker_fd)
        os.fsync(root_fd)
        check_marker()
        check_root()
        _read_exact(root_fd,ANCHOR_FILE,ledger_anchor_raw,uid)
        _read_exact(marker_fd,RECORD_FILE,record,uid)
        return OfflineOnceReceipt(candidate.request_sha256,candidate.once_key,
                                  signed.ledger_anchor_sha256,review_context_sha256,
                                  signed.signature_binding_sha256,digest(record))
    except FileExistsError:
        raise Hold("AWS ledger attempt already exists or uncertain; UNKNOWN_NO_RETRY; preserve") from None
    except Hold:
        if attempted:
            raise Hold("AWS post-attempt verification failed; UNKNOWN_NO_RETRY; preserve and quarantine") from None
        raise
    except (OSError, AttributeError, OverflowError, TypeError, ValueError, KeyError, RecursionError):
        raise Hold("AWS ledger operation failed or uncertain; UNKNOWN_NO_RETRY; preserve and quarantine") from None
    finally:
        # Closing handles is not deletion or retry; any close error propagates,
        # cannot be mistaken for a successful receipt return.
        try:
            try:
                if marker_fd is not None:
                    os.close(marker_fd)
            finally:
                if root_fd is not None:
                    os.close(root_fd)
        except OSError:
            raise Hold("AWS ledger handle close uncertain; UNKNOWN_NO_RETRY; preserve and quarantine") from None


def activate_live(*_args, **_kwargs):
    raise Hold("AWS offline ledger reservation only; no live consumed Grant or operation")
