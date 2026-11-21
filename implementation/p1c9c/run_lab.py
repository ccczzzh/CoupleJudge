"""P1C-9C native OS-account multi-table acceptance integration laboratory.

Only ephemeral GitHub CI. Uses real independent Windows SIDs / Linux UIDs
and kernel-observed worker PID + generation. Never runs on a workstation.
"""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
P1C6=ROOT/"implementation"/"p1c6"
sys.path.insert(0,str(P1C6))
import run_lab as p1c6
if Path(p1c6.__file__).resolve()!=(P1C6/"run_lab.py").resolve():
    raise RuntimeError("P1C9C_WRONG_NATIVE_OS_TEST_HELPER")

P1C9B=ROOT/"implementation"/"p1c9b"
spec=importlib.util.spec_from_file_location("p1c9b_ci_support",
                                              P1C9B/"run_lab.py")
if spec is None or spec.loader is None:
    raise RuntimeError("P1C9C_PINNED_P1C9B_LAB_MISSING")
lab=importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
baseline=lab.lab.lab.lab
from native_transport import PeerError,request,endpoint_for

GOOD="ACDEFGHJKLMN"
RACE_ONE="BCDEFGHJKLMN"
RACE_TWO="CDEFGHJKLMNP"
SWAP="DEFGHJKLMNPQ"
FAIL_AFTER_INVITE="EFGHJKLMNPQR"
FAIL_AFTER_USER="FGHJKLMNPQRS"
FAIL_AFTER_COUPLE="GHJKLMNPQRST"
SPARE="LMNPQRSTUVWX"
TOKEN_F="K"*43
TOKEN_M="L"*43
TOKEN_RACE="N"*43
CODES=(GOOD,RACE_ONE,RACE_TWO,SWAP,
       FAIL_AFTER_INVITE,FAIL_AFTER_USER,FAIL_AFTER_COUPLE,SPARE)

def stage(root,ids):
    lab.stage(root,ids)
    shutil.copyfile(root/"service_server.py",root/"p1c9b_base_server.py")
    for name in ("service_server.py","app_actor.py","grant_probe.py"):
        shutil.copyfile(HERE/name,root/name)
    if sys.platform!="win32":
        for name in ("p1c9b_base_server.py","service_server.py",
                     "app_actor.py","grant_probe.py"):
            os.chmod(root/name,0o644)

def read_marker(root,name,actor):
    target=root/"signals"/name
    until=time.monotonic()+32
    while time.monotonic()<until:
        if target.is_file() and not target.is_symlink():
            return json.loads(target.read_text(encoding="utf8"))
        returncode=actor.poll()
        if returncode is not None:
            marker=root/"signals"/"p1c9c.error.txt"
            details=marker.read_text(encoding="utf8")[:2400] if marker.is_file() else "NO_APP_EXCEPTION_MARKER"
            raise RuntimeError("P1C9C_APP_EXIT_"+str(returncode)+":"+details)
        time.sleep(.07)
    raise RuntimeError("P1C9C_APP_MARKER_TIMEOUT_"+name)

def rpc(root,packet):
    return request(endpoint_for(root),packet,timeout=5)

def issue(root,code,token):
    return rpc(root,{
        "op":"p1c9c_issue","digest":lab.lab.digest(code),
        "auth_digest":lab.lab.digest(token),
    })

def receipt(root,code,grant):
    return rpc(root,{
        "op":"p1c9c_receipt","digest":lab.lab.digest(code),
        "auth_digest":grant,
    })

def snapshot(root):
    result=rpc(root,{"op":"p1c9c_snapshot"})
    if result.get("ok") is not True:
        raise RuntimeError("P1C9C_SUPERVISOR_SNAPSHOT_DENIED")
    return result["value"]

def assert_receipt(root,code,grant,expected):
    record=receipt(root,code,grant)
    return (record.get("ok") is True and
            record.get("durable") is True and
            record.get("value")==expected)

def scenario(ids,crash):
    temp,root,vault,ipc,public=baseline.make_fixture()
    service=None
    actor=None
    checks=0
    label="CRASH" if crash else "FENCE"
    def yes(name,condition):
        nonlocal checks
        if condition is not True:
            raise RuntimeError("P1C9C_"+label+"_FAILED_"+name)
        checks+=1
        print("P1C9C_"+label+"_"+name+"=PASS",flush=True)

    try:
        stage(root,ids)
        ids.configure(root,vault,ipc,public)
        service=ids.start_service(root)
        initial=baseline.wait_ready(service,root)
        yes("SERVICE_OWNED_DISPOSABLE_DB",
            initial["mode"]=="OPEN" and
            initial["approved"] is False and
            initial["migration_authorized"] is False)
        first=snapshot(root)
        yes("FIXTURE_PREPARED_WITH_NO_ACCEPTS",
            first["invitations"]=={
                "pending":13,"accepted":0,"revoked":0} and
            first["active_couples"]==1 and
            first["linked_flags"]==0 and
            first["accept_receipts"]==0)

        actor=lab.lab.start_actor(ids,root)
        enrolled=read_marker(root,"p1c9c.enrolled.json",actor)
        yes("ACTUAL_OS_PID_EIGHT_PENDING_INTENTS",
            enrolled["eight_os_worker_intents"] is True and
            type(enrolled["actor_pid"]) is int and
            enrolled["actor_pid"]>0)
        yes("APP_CANNOT_MINT_GRANTS",
            enrolled["app_self_issue_denied"] is True)
        yes("APP_CANNOT_QUERY_DURABLE_RECEIPT",
            enrolled["unauthorized_receipt_denied"] is True)
        yes("NATIVE_APP_CANNOT_READ_PRIVATE_VAULT",
            enrolled["native_vault_denied"] is True)

        issued={}
        for code in CODES:
            token=(TOKEN_M if code==SWAP else
                   TOKEN_RACE if code in (RACE_ONE,RACE_TWO)
                   else TOKEN_F)
            issued[code]=issue(root,code,token)
        yes("EIGHT_SUPERVISOR_ISSUED_EXACT_GRANTS",
            all(ans.get("ok") is True and
                type(ans.get("value")) is str and
                len(ans["value"])==64 for ans in issued.values()) and
            len({ans["value"] for ans in issued.values()})==8)
        grants={code:ans["value"] for code,ans in issued.items()}
        with (root/"signals"/"p1c9c.grants.json").open("x",encoding="utf8") as f:
            json.dump(grants,f)
            f.flush();os.fsync(f.fileno())

        before=read_marker(root,"p1c9c.before.json",actor)
        for k,name in (
            ("wrong_target_denied","CROSS_INVITE_TARGET_DENIED"),
            ("same_account_other_pid_denied","STOLEN_OTHER_KERNEL_PID_DENIED"),
            ("three_full_rollbacks","FAULTS_ROLL_BACK_ALL_TABLES"),
            ("replay_same_couple","REPLAY_RETURNS_SAME_RELATIONSHIP"),
            ("male_female_role","ORIGINAL_ROLE_MALE_FIRST"),
            ("female_male_role","ORIGINAL_ROLE_FEMALE_INVITER_SWAPPED"),
            ("racing_single_winner","DUAL_INVITES_ONE_ACCEPTOR_ONE_WINNER"),
            ("unconsumed_spare","UNUSED_GRANT_RESERVED_FOR_FENCE"),
        ):
            yes(name,before[k] is True)
        winner=before["race_winner"]
        loser=before["race_loser"]
        yes("RACE_WINNER_LOSER_DISTINCT",
            {winner,loser}=={RACE_ONE,RACE_TWO})

        state=snapshot(root)
        expected={
            "invitations":{"pending":10,"accepted":3,"revoked":0},
            "active_couples":4,"linked_flags":6,"accept_receipts":3,
            "mode":"OPEN",
        }
        yes("ALL_THREE_DOMAIN_TABLES_AND_RECEIPT_ATOMIC",
            state==expected)
        yes("SUCCESS_DURABLE_RECORD_MATCHES_ORIGINAL_RESULT",
            assert_receipt(root,GOOD,grants[GOOD],before["success"]))
        yes("SWAP_DURABLE_RECORD_MATCHES_ROLE_POLICY",
            receipt(root,SWAP,grants[SWAP]).get("ok") is True)
        yes("RACE_WINNER_DURABLY_RECORDED",
            receipt(root,winner,grants[winner]).get("ok") is True)
        yes("LOSING_INVITE_HAS_NO_SUCCESS_RECEIPT",
            receipt(root,loser,grants[loser]).get("ok") is False)
        yes("THREE_PRECOMMIT_FAULTS_HAVE_NO_RECEIPT",
            all(receipt(root,code,grants[code]).get("ok") is False
                for code in (FAIL_AFTER_INVITE,FAIL_AFTER_USER,
                             FAIL_AFTER_COUPLE)))
        yes("WRONG_INVITE_RECEIPT_REQUEST_DENIED",
            receipt(root,loser,grants[GOOD]).get("ok") is False)

        status=baseline.check_supervisor(root,"status")
        real_service_pid=status.get("test_service_pid")
        yes("REAL_SERVICE_KERNEL_PID_ATTESTED",
            type(real_service_pid) is int and real_service_pid>1)

        if crash:
            if sys.platform.startswith("linux"):
                proc=Path("/proc")/str(real_service_pid)
                yes("TRUE_SERVICE_UID_AND_EXECUTABLE",
                    proc.is_dir() and
                    proc.stat().st_uid==ids.account_ids["service"] and
                    str(root/"service_server.py").encode()
                    in (proc/"cmdline").read_bytes())
            service.kill()
            yes("KILLED_ISOLATED_SERVICE_WRAPPER",
                service.wait(8) is not None)
            service.close()
            service=None
            if sys.platform.startswith("linux"):
                proc=Path("/proc")/str(real_service_pid)
                if (proc.is_dir() and
                    str(root/"service_server.py").encode()
                        in (proc/"cmdline").read_bytes()):
                    subprocess.run(
                        ["sudo","-n","kill","-KILL",str(real_service_pid)],
                        capture_output=True,timeout=5,check=False)
            yes("ACTUAL_NATIVE_DB_SERVICE_UNREACHABLE",
                lab.check_dead(root))
            (root/"signals"/"p1c9c.fence.json").write_text(
                '{"kind":"crash"}',encoding="utf8")
            after=read_marker(root,"p1c9c.after.json",actor)
            yes("APP_WRITE_FAILS_AFTER_TRUE_CRASH",after["write_denied"] is True)
            yes("APP_EXITS_CLEANLY",actor.wait(15)==0)
            actor.close();actor=None
            if sys.platform.startswith("linux"):
                from run_lab import command
                command(["sudo","-n","rm","--",str(root/"ipc"/"service.sock")])
            service=ids.start_service(root)
            restarted=baseline.wait_ready(service,root)
            yes("RESTART_IS_ALWAYS_LOCKOUT",restarted["mode"]=="LOCKOUT")
            final=snapshot(root)
            expected["mode"]="LOCKOUT"
            yes("ALL_BUSINESS_ROWS_SURVIVE_RESTART",final==expected)
            yes("TRUSTED_RECEIPTS_SURVIVE_CRASH",
                assert_receipt(root,GOOD,grants[GOOD],before["success"]) and
                receipt(root,SWAP,grants[SWAP]).get("ok") is True and
                receipt(root,winner,grants[winner]).get("ok") is True)
            yes("FAULT_ROWS_REMAIN_ABSENT_AFTER_RESTART",
                receipt(root,FAIL_AFTER_USER,
                        grants[FAIL_AFTER_USER]).get("ok") is False)
            yes("NO_NEW_TRUSTED_ISSUANCE_IN_LOCKOUT",
                issue(root,SPARE,TOKEN_F).get("ok") is False)
        else:
            yes("SUPERVISOR_FENCE",
                baseline.check_supervisor(root,"fence")=="FENCED")
            (root/"signals"/"p1c9c.fence.json").write_text(
                '{"kind":"fence"}',encoding="utf8")
            after=read_marker(root,"p1c9c.after.json",actor)
            yes("UNUSED_GRANT_CANNOT_WRITE_AFTER_FENCE",
                after["write_denied"] is True)
            yes("APP_EXITS_CLEANLY",actor.wait(15)==0)
            actor.close();actor=None
            yes("RECEIPTS_READ_ONLY_IN_FENCE",
                assert_receipt(root,GOOD,grants[GOOD],before["success"]))
            yes("SUPERVISOR_ACK_LOCKOUT",
                baseline.check_supervisor(root,"ack")=="LOCKOUT")
            expected["mode"]="LOCKOUT"
            yes("SNAPSHOT_REMAINS_INTACT_IN_LOCKOUT",
                snapshot(root)==expected)
            yes("RECEIPTS_READ_ONLY_IN_LOCKOUT",
                receipt(root,SWAP,grants[SWAP]).get("ok") is True)

        ended=baseline.check_supervisor(root,"status")
        yes("NO_PRODUCTION_OR_MIGRATION_AUTHORIZATION",
            ended["mode"]=="LOCKOUT" and
            ended["approved"] is False and
            ended["migration_authorized"] is False)
        yes("TRUSTED_STOP",
            baseline.check_supervisor(root,"stop")=="STOPPING")
        yes("SERVICE_STOPPED_CLEANLY",service.wait(8)==0)
    finally:
        if actor is not None:
            if actor.poll() is None:actor.kill()
            actor.close()
        if service is not None:
            if service.poll() is None:service.kill()
            service.close()
        try:ids.restore_cleanup(root,vault,ipc)
        finally:temp.cleanup()
    yes("DISPOSABLE_ROOT_REMOVED",not root.exists())
    return checks

def execute():
    baseline.ci_only()
    ids=baseline.Identities()
    ids.setup()
    try:
        if len(set(ids.account_ids.values()))!=3:
            raise RuntimeError("P1C9C_THREE_REAL_DISTINCT_OS_PRINCIPALS_REQUIRED")
        fence=scenario(ids,False)
        crash=scenario(ids,True)
    finally:
        ids.cleanup()
    print("P1C9C_FENCE_CHECKS="+str(fence)+" PASS",flush=True)
    print("P1C9C_CRASH_CHECKS="+str(crash)+" PASS",flush=True)
    print("P1C9C_RELEASE_GATES_OPEN=9",flush=True)
    print("P1C9C_V1_0=NO-GO",flush=True)

if __name__=="__main__":
    execute()
