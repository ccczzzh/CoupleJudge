"""P1C-9B synthetic application OS principal: durable retry / uncertain reply.

Only disposable CI service and test OS identities. No production Main edits.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from native_transport import PeerError,request,endpoint_for

GOOD="ABCDEFGHJKLM"
UNCERTAIN="HJKLMNPQRSTU"
FAIL="WXYZ23456789"
TOKEN_A="A"*43

def digest(s):
    return sha256(s.encode("ascii")).hexdigest()

def send(packet):
    return request(endpoint_for(ROOT),packet,timeout=5)

def commit(code,secret):
    return send({"op":"p1c9b_commit",
                 "digest":digest(code),"auth_digest":secret})

def receipt(code,secret):
    return send({"op":"p1c9b_receipt",
                 "digest":digest(code),"auth_digest":secret})

def marker(name,entry):
    path=ROOT/"signals"/name
    with path.open("x",encoding="utf8") as f:
        json.dump(entry,f,sort_keys=True)
        f.flush()
        os.fsync(f.fileno())

def await_file(name,timeout=25):
    target=ROOT/"signals"/name
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        if target.is_file() and not target.is_symlink():
            return json.loads(target.read_text(encoding="utf8"))
        time.sleep(.08)
    raise RuntimeError("P1C9B_DISPOSABLE_SUPERVISOR_HANDOFF_MISSING")

def main():
    if not ROOT.name.startswith("BTWN_P1C6_"):
        raise RuntimeError("P1C9B_NATIVE_ACTOR_TEMP_ROOT_REQUIRED")
    if len(sys.argv)!=2 or sys.argv[1]!="--actor":
        raise RuntimeError("P1C9B_EXACT_DISPOSABLE_CLI")

    enrolled=[]
    for code in (GOOD,UNCERTAIN,FAIL):
        answer=send({"op":"p1c9a_enroll","digest":digest(code)})
        enrolled.append(answer=={"ok":True,"value":"ENROLLED"})
    invalid={
        "app_issue":send({"op":"p1c9a_issue",
                           "digest":digest(GOOD),
                           "auth_digest":digest(TOKEN_A)}),
        "app_receipt":receipt(GOOD,"a"*64),
        "old_grant_without_receipt":send({
            "op":"p1c9a_redeem","digest":digest(GOOD),
            "auth_digest":"f"*64,
        }),
        "bare_bearer":send({
            "op":"revoke_invite_atomic",
            "digest":digest(GOOD),
            "auth_digest":digest(TOKEN_A),
        }),
        "unknown_grant":commit(GOOD,"f"*64),
    }
    denied={name:answer.get("ok") is False for name,answer in invalid.items()}
    vault_denied=False
    try:
        fd=os.open(ROOT/"vault"/"SERVICE_ONLY.sqlite3",os.O_RDWR)
    except PermissionError:
        vault_denied=True
    else:
        os.close(fd)
    if not all(enrolled) or not all(denied.values()) or not vault_denied:
        raise RuntimeError("P1C9B_UNTRUSTED_APP_GATE_BYPASS")
    marker("p1c9b.enrolled.json",{
        "three_intents":all(enrolled),
        "all_unauthorized_denied":all(denied.values()),
        "vault_denied":vault_denied,
        "actor_pid":os.getpid(),
    })

    grants=await_file("p1c9b.grants.json")
    if set(grants)!={"good","uncertain","fail"}:
        raise RuntimeError("P1C9B_GRANT_SET_UNEXPECTED")
    if any(type(t) is not str or len(t)!=64 or
           any(x not in "0123456789abcdef" for x in t)
           for t in grants.values()):
        raise RuntimeError("P1C9B_CAPABILITY_FORMAT_INVALID")

    # A stolen still-live grant is useless to another process of same UID.
    probe=subprocess.run(
        [sys.executable,"-B",str(ROOT/"grant_probe.py"),
         str(ROOT),digest(GOOD)],
        input=grants["good"],text=True,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        timeout=12,check=False)
    stolen_denied=probe.returncode==0 and probe.stdout.strip()=="DENIED"
    if not stolen_denied:
        raise RuntimeError("P1C9B_CROSS_PID_REPLAY_ACCEPTED")
    wrong_target=commit(UNCERTAIN,grants["good"]).get("ok") is False

    # Deliberately discard the first successful IPC result: the worker now
    # has the same uncertainty it would have after a lost transport reply.
    # This is CLIENT-SIDE simulated loss, not a real dropped named pipe.
    _discarded_response=commit(GOOD,grants["good"])
    _discarded_response=None
    replay_good=commit(GOOD,grants["good"])
    stable_good=(replay_good.get("ok") is True
                 and replay_good.get("value")=="REVOKED"
                 and replay_good.get("replayed") is True)

    # Separate deterministic ERROR AFTER COMMIT, before a success response.
    # This is not a literal packet drop. A typed supervisor receipt must
    # confirm that the commit happened and a retry must not mutate again.
    uncertain_reply=commit(UNCERTAIN,grants["uncertain"])
    ambiguous=(uncertain_reply.get("ok") is False and
               uncertain_reply.get("error")==
               "P1C9B_SYNTHETIC_POSTCOMMIT_UNCERTAIN")
    replay_uncertain=commit(UNCERTAIN,grants["uncertain"])
    recovered=(replay_uncertain.get("ok") is True and
               replay_uncertain.get("value")=="REVOKED" and
               replay_uncertain.get("replayed") is True)

    # Synthetic fault after UPDATE but before RECEIPT INSERT / COMMIT:
    # neither the business change nor the receipt may survive.
    failure=commit(FAIL,grants["fail"])
    precommit=(failure.get("ok") is False and
               failure.get("error")=="P1C9B_SYNTHETIC_PRECOMMIT_FAILURE")
    fail_replay=commit(FAIL,grants["fail"]).get("ok") is False
    app_receipt_denied=receipt(GOOD,grants["good"]).get("ok") is False

    checks={
        "cross_pid_denied":stolen_denied,
        "wrong_target_denied":wrong_target,
        "lost_client_response_recovers_original":stable_good,
        "postcommit_uncertain_response":ambiguous,
        "postcommit_retry_recovers_original":recovered,
        "precommit_rolls_back":precommit,
        "failed_grant_never_rearmed":fail_replay,
        "app_receipt_lookup_denied":app_receipt_denied,
    }
    if not all(checks.values()):
        raise RuntimeError("P1C9B_DURABLE_RETRY_INVARIANT_FAILED:"+
                           repr([k for k,v in checks.items() if not v]))
    marker("p1c9b.before.json",checks)
    await_file("p1c9b.fence.json")
    try:
        after=commit(GOOD,grants["good"])
        refused=after.get("ok") is False
    except (PeerError,OSError,ValueError):
        refused=True
    if not refused:
        raise RuntimeError("P1C9B_POST_FENCE_OR_CRASH_WRITE_ACCEPTED")
    marker("p1c9b.after.json",{"worker_write_denied":True})
    print("P1C9B_NATIVE_ACTOR_PASS",flush=True)

if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        try:
            import traceback
            with (ROOT/"signals"/"p1c9b.error.txt").open("x",encoding="utf8") as f:
                f.write(traceback.format_exc(limit=10)[:3500])
        except (OSError,ValueError):
            pass
        print("P1C9B_DISPOSABLE_ACTOR_FAILURE="+str(exc)[:150],
              file=sys.stderr,flush=True)
        raise SystemExit(94)
