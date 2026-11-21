"""Disposable real app-account actor for fixed multi-table invite acceptance."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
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

GOOD="ACDEFGHJKLMN"
RACE_ONE="BCDEFGHJKLMN"
RACE_TWO="CDEFGHJKLMNP"
SWAP="DEFGHJKLMNPQ"
FAIL_AFTER_INVITE="EFGHJKLMNPQR"
FAIL_AFTER_USER="FGHJKLMNPQRS"
FAIL_AFTER_COUPLE="GHJKLMNPQRST"
SPARE="LMNPQRSTUVWX"
INVITER_M="44444444-4444-4444-8444-444444444444"
ACCEPTOR_F="55555555-5555-4555-8555-555555555555"
INVITER_F="66666666-6666-4666-8666-666666666666"
ACCEPTOR_M="77777777-7777-4777-8777-777777777777"
RACE_INVITER_M="88888888-8888-4888-8888-888888888888"
RACE_ACCEPTOR_F="99999999-9999-4999-8999-999999999999"
RACE_INVITER_F="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"

def digest(code):
    return sha256(code.encode("ascii")).hexdigest()

def call(packet):
    return request(endpoint_for(ROOT),packet,timeout=5)

def accept(code,grant):
    return call({"op":"p1c9c_accept","digest":digest(code),
                 "auth_digest":grant})

def receipt(code,grant):
    return call({"op":"p1c9c_receipt","digest":digest(code),
                 "auth_digest":grant})

def race_accept(code,grant):
    # The OS-native Windows server exposes one named-pipe instance at a
    # time. A second client may get WINDOWS_PIPE_UNAVAILABLE before a
    # request reaches the service. Only that known pre-connection error
    # is retryable; no business denial, response-loss, or ambiguous
    # post-COMMIT outcome is ever blindly replayed.
    for attempt in range(8):
        try:
            return accept(code,grant)
        except PeerError as exc:
            if str(exc)!="WINDOWS_PIPE_UNAVAILABLE":
                raise
            time.sleep(.06*(attempt+1))
    raise RuntimeError("P1C9C_NATIVE_RACE_PIPE_CONNECT_EXHAUSTED")

def marker(name,value):
    with (ROOT/"signals"/name).open("x",encoding="utf8") as f:
        json.dump(value,f,sort_keys=True)
        f.flush();os.fsync(f.fileno())

def await_file(name):
    path=ROOT/"signals"/name
    until=time.monotonic()+25
    while time.monotonic()<until:
        if path.is_file() and not path.is_symlink():
            return json.loads(path.read_text(encoding="utf8"))
        time.sleep(.06)
    raise RuntimeError("P1C9C_TRUSTED_ISSUER_HANDOFF_MISSING_"+name)

def require(label,value):
    if value is not True:
        raise RuntimeError("P1C9C_ACTOR_ASSERTION_FAILED_"+label)

def main():
    if (not ROOT.name.startswith("BTWN_P1C6_") or
            len(sys.argv)!=2 or sys.argv[1]!="--actor"):
        raise RuntimeError("P1C9C_DISPOSABLE_ACTOR_ONLY")
    codes=[GOOD,RACE_ONE,RACE_TWO,SWAP,FAIL_AFTER_INVITE,
           FAIL_AFTER_USER,FAIL_AFTER_COUPLE,SPARE]
    for code in codes:
        require("ENROLL_"+code,
                call({"op":"p1c9c_enroll","digest":digest(code)})==
                {"ok":True,"value":"ENROLLED"})
    invalid={
        "APP_CANNOT_ISSUE":call({
            "op":"p1c9c_issue","digest":digest(GOOD),
            "auth_digest":digest("K"*43)}),
        "APP_CANNOT_READ_RECEIPT":receipt(GOOD,"a"*64),
        "NO_GRANT":accept(GOOD,"f"*64),
        "P1C9B_UNTRUSTED_REVOKE":call({
            "op":"p1c9b_commit","digest":digest(GOOD),
            "auth_digest":"f"*64}),
        "LEGACY_REVOKE":call({
            "op":"revoke_invite_atomic","digest":digest(GOOD),
            "auth_digest":digest("K"*43)}),
    }
    require("UNTRUSTED_WRITES_AND_RECEIPTS_DENIED",
            all(result.get("ok") is False for result in invalid.values()))
    vault_denied=False
    try: fd=os.open(ROOT/"vault"/"SERVICE_ONLY.sqlite3",os.O_RDWR)
    except PermissionError: vault_denied=True
    else:os.close(fd)
    require("VAULT_OS_ACL",vault_denied)
    marker("p1c9c.enrolled.json",{
        "eight_os_worker_intents":True,
        "app_self_issue_denied":True,
        "unauthorized_receipt_denied":True,
        "native_vault_denied":True,
        "actor_pid":os.getpid(),
    })

    grants=await_file("p1c9c.grants.json")
    require("GRANT_SET",set(grants)==set(codes))
    require("GRANT_FORMAT",all(
        type(token) is str and len(token)==64 and
        all(ch in "0123456789abcdef" for ch in token)
        for token in grants.values()))

    wrong_target=accept(RACE_ONE,grants[GOOD]).get("ok") is False
    probe=subprocess.run(
        [sys.executable,"-B",str(ROOT/"grant_probe.py"),
         str(ROOT),digest(GOOD)],
        input=grants[GOOD],text=True,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        timeout=12,check=False)
    stolen_denied=(probe.returncode==0 and probe.stdout.strip()=="DENIED")
    require("CROSS_TARGET",wrong_target)
    require("CROSS_PID",stolen_denied)

    faults={}
    for code,label in (
        (FAIL_AFTER_INVITE,"P1C9C_FAULT_AFTER_INVITE_CLAIM"),
        (FAIL_AFTER_USER,"P1C9C_FAULT_AFTER_FIRST_USER"),
        (FAIL_AFTER_COUPLE,"P1C9C_FAULT_AFTER_COUPLE_INSERT"),
    ):
        result=accept(code,grants[code])
        faults[code]=(result.get("ok") is False and
                      result.get("error")==label and
                      accept(code,grants[code]).get("ok") is False)
    require("THREE_STAGE_ROLLBACKS",all(faults.values()))

    good=accept(GOOD,grants[GOOD])
    require("ACCEPT_MALE_FEMALE",
            good.get("ok") is True and
            good.get("value",{}).get("partner_a_id")==INVITER_M and
            good["value"]["partner_b_id"]==ACCEPTOR_F)
    replay=accept(GOOD,grants[GOOD])
    require("IDEMPOTENT_ORIGINAL_COUPLE",
            replay.get("ok") is True and replay.get("replayed") is True
            and replay["value"]==good["value"])

    swapped=accept(SWAP,grants[SWAP])
    require("FEMALE_INVITER_MALE_ACCEPTOR_SWAPS_ROLES",
            swapped.get("ok") is True and
            swapped.get("value",{}).get("partner_a_id")==ACCEPTOR_M and
            swapped["value"]["partner_b_id"]==INVITER_F)

    # Two DIFFERENT pending invites contend for the SAME acceptor user.
    # The service serializes both original business invariants in one BEGIN.
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(race_accept,RACE_ONE,grants[RACE_ONE])
        b=pool.submit(race_accept,RACE_TWO,grants[RACE_TWO])
        result_a,result_b=a.result(timeout=15),b.result(timeout=15)
    results={RACE_ONE:result_a,RACE_TWO:result_b}
    winners=[code for code,result in results.items()
             if result.get("ok") is True and
             result.get("value",{}).get("status")=="active"]
    losers=[code for code,result in results.items()
            if result.get("ok") is False]
    require("TWO_INVITES_ONE_LINK_WINNER",
            len(winners)==1 and len(losers)==1)
    winner,loser=winners[0],losers[0]
    roles=results[winner]["value"]
    if winner==RACE_ONE:
        require("RACE_MALE_ROLE",roles["partner_a_id"]==RACE_INVITER_M)
    else:
        require("RACE_SAME_SEX_FALLBACK_ROLE",
                roles["partner_a_id"]==RACE_INVITER_F)
    require("RACE_ACCEPTOR_UNIQUE",roles["partner_b_id"]==RACE_ACCEPTOR_F)
    require("LOSER_GRANT_NOT_REARMED",
            accept(loser,grants[loser]).get("ok") is False)
    require("APP_RECEIPT_STILL_DENIED",
            receipt(GOOD,grants[GOOD]).get("ok") is False)

    marker("p1c9c.before.json",{
        "wrong_target_denied":wrong_target,
        "same_account_other_pid_denied":stolen_denied,
        "three_full_rollbacks":all(faults.values()),
        "success":good["value"],
        "replay_same_couple":replay["value"]==good["value"],
        "male_female_role":True,
        "female_male_role":True,
        "racing_single_winner":True,
        "race_winner":winner,"race_loser":loser,
        "unconsumed_spare":True,
    })

    await_file("p1c9c.fence.json")
    try:
        after=accept(SPARE,grants[SPARE])
        denied=after.get("ok") is False
    except (PeerError,OSError,ValueError):
        denied=True
    require("NO_WRITE_AFTER_FENCE_OR_CRASH",denied)
    marker("p1c9c.after.json",{"write_denied":True})
    print("P1C9C_MULTI_TABLE_APP_ACTOR_PASS",flush=True)

if __name__=="__main__":
    try: main()
    except Exception as exc:
        try:
            import traceback
            with (ROOT/"signals"/"p1c9c.error.txt").open("x",encoding="utf8") as f:
                f.write(traceback.format_exc(limit=10)[:3800])
        except (OSError,ValueError):
            pass
        print("P1C9C_DISPOSABLE_APP_FAIL="+str(exc)[:140],
              file=sys.stderr,flush=True)
        raise SystemExit(94)
