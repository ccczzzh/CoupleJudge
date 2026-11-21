"""Disposable application-account actor for native P1C-9A grant proofs.

Not a production FastAPI worker: this isolates the actual kernel PID,
generation, and native IPC capability validation first. Original FastAPI
route regression remains verified by the unchanged P1C-8C runner.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from native_transport import PeerError, request, endpoint_for

GOOD = "ABCDEFGHJKLM"
RACE = "HJKLMNPQRSTU"
FAIL = "WXYZ23456789"
GOOD_HASH = sha256(GOOD.encode("ascii")).hexdigest()
RACE_HASH = sha256(RACE.encode("ascii")).hexdigest()
FAIL_HASH = sha256(FAIL.encode("ascii")).hexdigest()
AUTH = sha256(("A"*43).encode("ascii")).hexdigest()


def emit(filename, value):
    path = ROOT / "signals" / filename
    with path.open("x", encoding="utf8") as stream:
        json.dump(value, stream, sort_keys=True)
        stream.flush()
        os.fsync(stream.fileno())


def await_file(filename, timeout=20):
    target = ROOT / "signals" / filename
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if target.is_file() and not target.is_symlink():
            with target.open(encoding="utf8") as stream:
                return json.load(stream)
        time.sleep(.06)
    raise RuntimeError("P1C9A_TRUSTED_SUPERVISOR_HANDOFF_TIMEOUT_" + filename)


def rpc(packet):
    return request(endpoint_for(ROOT), packet, timeout=5)


def denied(packet):
    return rpc(packet).get("ok") is False


def redeem(digest, grant):
    return rpc({"op":"p1c9a_redeem","digest":digest,
                "auth_digest":grant})


def run():
    if not ROOT.name.startswith("BTWN_P1C6_"):
        raise RuntimeError("P1C9A_NATIVE_ACTOR_DISPOSABLE_ONLY")
    if len(sys.argv) != 2 or sys.argv[1] != "--actor":
        raise RuntimeError("P1C9A_EXACT_TEST_ARGV")

    for target in (GOOD_HASH, RACE_HASH, FAIL_HASH):
        value = rpc({"op":"p1c9a_enroll","digest":target})
        if value != {"ok":True,"value":"ENROLLED"}:
            raise RuntimeError("P1C9A_APP_ENROLL_FAILED")

    unauthorized_issue = denied({
        "op":"p1c9a_issue","digest":GOOD_HASH,
        "auth_digest":AUTH,
    })
    legacy_write = denied({
        "op":"revoke_invite_atomic","digest":GOOD_HASH,
        "auth_digest":AUTH,
    })
    fake_grant = denied({
        "op":"p1c9a_redeem","digest":GOOD_HASH,
        "auth_digest":"f"*64,
    })
    own_sqlite_denied = False
    try:
        fd = os.open(ROOT / "vault" / "SERVICE_ONLY.sqlite3", os.O_RDWR)
    except PermissionError:
        own_sqlite_denied = True
    else:
        os.close(fd)
    if not (unauthorized_issue and legacy_write and fake_grant
            and own_sqlite_denied):
        raise RuntimeError("P1C9A_APP_BYPASS_OR_RAW_VAULT")

    emit("p1c9a.enrolled.json", {
        "enrollments":3,
        "app_issue_denied":unauthorized_issue,
        "legacy_bearer_only_denied":legacy_write,
        "random_grant_denied":fake_grant,
        "direct_vault_denied":own_sqlite_denied,
        "actor_pid":os.getpid(),
    })
    grants = await_file("p1c9a.grants.json")
    if set(grants) != {"valid","spare","short"}:
        raise RuntimeError("P1C9A_SUPERVISOR_GRANT_SET_INVALID")
    for token in grants.values():
        if (type(token) is not str or len(token) != 64 or
                any(c not in "0123456789abcdef" for c in token)):
            raise RuntimeError("P1C9A_INVALID_TRUSTED_ISSUED_TOKEN")

    # Issued token is valid ONLY for its intended operation/target/OS worker.
    wrong_target = denied({
        "op":"p1c9a_redeem","digest":RACE_HASH,
        "auth_digest":grants["valid"],
    })
    if not wrong_target:
        raise RuntimeError("P1C9A_CROSS_INVITE_GRANT_ACCEPTED")

    # Same OS application identity, but child has a different real kernel PID.
    # The secret travels to the child only through stdin (not argv/logs).
    probe = subprocess.run(
        [sys.executable,"-B",str(ROOT/"grant_probe.py"),
         str(ROOT),GOOD_HASH],
        input=grants["valid"],text=True,stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,timeout=12,check=False)
    cross_process_denied = probe.returncode == 0 and probe.stdout.strip() == "DENIED"
    if not cross_process_denied:
        raise RuntimeError("P1C9A_STOLEN_GRANT_CROSS_PID_NOT_DENIED:"+
                           str(probe.returncode))

    # The short grant has already timed out at the service. A pending invite
    # and a stale authorization cannot be confused with approval.
    time.sleep(.60)
    short_expired = denied({
        "op":"p1c9a_redeem","digest":FAIL_HASH,
        "auth_digest":grants["short"],
    })
    if not short_expired:
        raise RuntimeError("P1C9A_EXPIRED_GRANT_ACCEPTED")

    success = redeem(GOOD_HASH, grants["valid"])
    if success.get("ok") is not True or success.get("value") != "REVOKED":
        raise RuntimeError("P1C9A_VALID_WORKER_BOUND_COMMIT_FAILED:"+
                           str(success.get("error","unknown"))[:80])
    replay_denied = denied({
        "op":"p1c9a_redeem","digest":GOOD_HASH,
        "auth_digest":grants["valid"],
    })
    if not replay_denied:
        raise RuntimeError("P1C9A_ONE_USE_REPLAY_ACCEPTED")

    emit("p1c9a.before.json", {
        "wrong_target":wrong_target,
        "cross_process_denied":cross_process_denied,
        "expired_denied":short_expired,
        "one_commit":success.get("value")=="REVOKED",
        "replay_denied":replay_denied,
        "unused_spare":True,
    })
    await_file("p1c9a.fence.json")
    try:
        after = redeem(RACE_HASH, grants["spare"])
        fenced_denied = after.get("ok") is False
    except (PeerError, OSError, ValueError):
        fenced_denied = True
    if not fenced_denied:
        raise RuntimeError("P1C9A_FENCE_OR_CRASH_REDEEM_SUCCEEDED")
    emit("p1c9a.after.json", {"post_fence_or_crash_denied":True})
    print("P1C9A_KERNEL_BOUND_GRANT_ACTOR_PASS", flush=True)


if __name__=="__main__":
    try:
        run()
    except Exception as exc:
        try:
            import traceback
            with (ROOT/"signals"/"p1c9a.error.txt").open("x",encoding="utf8") as f:
                f.write(traceback.format_exc(limit=9)[:3500])
        except (OSError,ValueError):
            pass
        print("P1C9A_ACTOR_FAILURE="+str(exc)[:120],file=sys.stderr,flush=True)
        raise SystemExit(94)
