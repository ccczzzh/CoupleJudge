"""P1C-10A real OS app process executes unchanged Main accept FastAPI route.

Uses P1C-9D audited P1C-9C fresh temporary database fixture and
P1C-6 native account helpers. Never runs outside GitHub-hosted CI.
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
    raise RuntimeError("P1C10A_UNPINNED_NATIVE_RUNNER")
P1C9C=ROOT/"implementation"/"p1c9c"
spec=importlib.util.spec_from_file_location(
    "p1c9c_isolated_ci",P1C9C/"run_lab.py")
if spec is None or spec.loader is None:
    raise RuntimeError("P1C10A_PINNED_C9C_RUNNER_MISSING")
lab=importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
baseline=lab.baseline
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
CODES=(GOOD,SWAP,RACE_ONE,RACE_TWO,
       FAIL_AFTER_INVITE,FAIL_AFTER_USER,FAIL_AFTER_COUPLE,SPARE)

def stage(root,ids):
    lab.stage(root,ids)
    # Pin the full unchanged C9C service for subclass inheritance.
    shutil.copyfile(root/"service_server.py",root/"p1c9c_base_server.py")
    for name in ("service_server.py","orm_adapter.py","app_actor.py","grant_probe.py"):
        shutil.copyfile(HERE/name,root/name)
        if sys.platform!="win32":
            os.chmod(root/name,0o644)
    if sys.platform!="win32":
        os.chmod(root/"p1c9c_base_server.py",0o644)

def read_marker(root,name,actor):
    path=root/"signals"/name
    end=time.monotonic()+34
    while time.monotonic()<end:
        if path.is_file() and not path.is_symlink():
            return json.loads(path.read_text(encoding="utf8"))
        if actor.poll() is not None:
            err=root/"signals"/"p1c10a.error.txt"
            detail=(err.read_text(encoding="utf8")[:3300]
                    if err.is_file() else "NO_ORIGINAL_APP_TRACE")
            raise RuntimeError("P1C10A_REAL_APP_EXITED_"+detail)
        time.sleep(.07)
    raise RuntimeError("P1C10A_REAL_APP_MARKER_TIMEOUT_"+name)

def issue(root,code,token):
    return request(endpoint_for(root),{
        "op":"p1c10a_issue","digest":lab.lab.lab.digest(code),
        "auth_digest":lab.lab.lab.digest(token),
    },timeout=5)

def receipt(root,code,secret):
    return request(endpoint_for(root),{
        "op":"p1c9c_receipt","digest":lab.lab.lab.digest(code),
        "auth_digest":secret,
    },timeout=5)

def snapshot(root):
    result=request(endpoint_for(root),{"op":"p1c9c_snapshot"},timeout=5)
    if result.get("ok") is not True:
        raise RuntimeError("P1C10A_SUPERVISOR_SNAPSHOT_DENIED")
    return result["value"]

def assert_receipt(root,code,secret,expected):
    row=receipt(root,code,secret)
    return (row.get("ok") is True and
            row.get("durable") is True and
            row.get("value")==expected)

def scenario(ids,crash):
    temp,root,vault,ipc,public=baseline.make_fixture()
    service=actor=None
    checks=0
    label="CRASH" if crash else "FENCE"
    def yes(name,truth):
        nonlocal checks
        if truth is not True:
            raise RuntimeError("P1C10A_"+label+"_FAILED_"+name)
        checks+=1
        print("P1C10A_"+label+"_"+name+"=PASS",flush=True)
    try:
        stage(root,ids)
        ids.configure(root,vault,ipc,public)
        service=ids.start_service(root)
        initial=baseline.wait_ready(service,root)
        yes("REAL_OS_SERVICE_OPEN",
            initial["mode"]=="OPEN" and
            initial["approved"] is False and
            initial["migration_authorized"] is False)
        state=snapshot(root)
        yes("ONLY_DISPOSABLE_UNUSED_ACCEPT_FIXTURE",
            state["invitations"]=={
                "pending":13,"accepted":0,"revoked":0} and
            state["accept_receipts"]==0 and
            state["active_couples"]==1)

        actor=lab.lab.lab.start_actor(ids,root)
        entered=read_marker(root,"p1c10a.enrolled.json",actor)
        yes("ORIGINAL_HTTP_WORKER_REAL_PID",
            entered["eight_native_intents"] is True and
            type(entered["actor_pid"]) is int and
            entered["actor_pid"]>1)
        yes("APP_CANNOT_SELF_ISSUE_CAPABILITY",
            entered["app_cannot_issue"] is True)
        yes("LEGACY_UNRESERVED_WRITE_DENIED",
            entered["old_unreserved_write_denied"] is True)
        yes("GENERIC_SQL_ALWAYS_DENIED",
            entered["generic_sql_denied"] is True)
        yes("APP_OS_VAULT_ACCESS_DENIED",
            entered["vault_denied"] is True)

        grants={}
        for code in CODES:
            token=(TOKEN_M if code==SWAP
                   else TOKEN_RACE if code in (RACE_ONE,RACE_TWO)
                   else TOKEN_F)
            grants[code]=issue(root,code,token)
        yes("EIGHT_REAL_SUPERVISOR_ISSUED_UUID_RESERVATIONS",
            all(item.get("ok") is True and
                isinstance(item.get("value"),dict) and
                set(item["value"])=={"grant","reserved_couple_id"}
                for item in grants.values()) and
            len({item["value"]["grant"] for item in grants.values()})==8 and
            len({item["value"]["reserved_couple_id"]
                 for item in grants.values()})==8)
        handoff={code:item["value"] for code,item in grants.items()}
        with (root/"signals"/"p1c10a.grants.json").open(
                "x",encoding="utf8") as file:
            json.dump(handoff,file)
            file.flush();os.fsync(file.fileno())

        before=read_marker(root,"p1c10a.before.json",actor)
        yes("ORIGINAL_FASTAPI_ACCEPT_ROUTE_ACTUALLY_RESPONDS_200",
            before["real_original_main_accept_status"]==200)
        yes("OTHER_APP_PID_CANNOT_REDEEM_GRANT",
            before["other_app_pid_cannot_redeem_grant"] is True)
        yes("UNCHANGED_ORIGINAL_BUSINESS_FUNCTION_EXECUTES",
            before["original_business_function_executed"] is True)
        yes("MAIN_AUTH_401_AND_EXTRA_BODY_422",
            before["real_auth_401"] is True and
            before["extra_body_422"] is True)
        yes("MAIN_ROLE_ASSIGNMENT_MATCHES_UNMODIFIED_ORIGINAL",
            before["swapped_roles"] is True)
        yes("TWO_REAL_HTTP_INVITES_ONE_ACCEPTOR_ONE_WINNER",
            before["two_invites_single_winner"] is True)
        yes("ALL_THREE_PRECOMMIT_FAULTS_FAIL_CLOSED_503",
            before["all_three_faults_503"] is True)
        yes("ORIGINAL_MAIN_GET_ME_ROUTE_STILL_200",
            before["original_main_get_couple_200"] is True)
        yes("EXACT_SQLALCHEMY_INTERPRETER_NOT_GENERIC",
            before["original_orm_allowed_only_exact_statements"] is True)
        yes("ACTUAL_ORIGINAL_MAIN_NEVER_CREATES_REAL_DB_ENGINE",
            before["real_db_engine_created"] is False)
        yes("OS_VAULT_NOT_EXPOSED",
            before["os_vault_denied"] is True)
        success=before["original_main_response"]

        after=snapshot(root)
        expected={
            "invitations":{"pending":10,"accepted":3,"revoked":0},
            "active_couples":4,"linked_flags":6,
            "accept_receipts":3,"mode":"OPEN",
        }
        yes("FOUR_TABLES_AND_RECEIPTS_ATOMICALLY_COMMITTED",
            after==expected)
        yes("ORIGINAL_MAIN_COUPLE_ID_EQUALS_DURABLE_RECEIPT",
            assert_receipt(root,GOOD,handoff[GOOD]["grant"],success) and
            success["couple_id"]==handoff[GOOD]["reserved_couple_id"])
        yes("ORIGINAL_MAIN_SWAPPED_ROLE_RECEIPT_DURABLE",
            receipt(root,SWAP,handoff[SWAP]["grant"]).get("ok") is True)
        win=before["racing_winner"]
        lose=RACE_TWO if win==RACE_ONE else RACE_ONE
        yes("ONLY_RACE_WINNER_HAS_DURABLE_RECEIPT",
            receipt(root,win,handoff[win]["grant"]).get("ok") is True and
            receipt(root,lose,handoff[lose]["grant"]).get("ok") is False)
        yes("NO_PRECOMMIT_FAULT_HAS_PERSISTENT_SUCCESS_RECEIPT",
            all(receipt(root,c,handoff[c]["grant"]).get("ok") is False
                for c in (FAIL_AFTER_INVITE,FAIL_AFTER_USER,
                          FAIL_AFTER_COUPLE)))
        status=baseline.check_supervisor(root,"status")
        pid=status.get("test_service_pid")
        yes("ACTUAL_DB_SERVICE_KERNEL_PID_ATTESTED",
            type(pid) is int and pid>1)

        if crash:
            if sys.platform.startswith("linux"):
                proc=Path("/proc")/str(pid)
                yes("REAL_OS_SERVICE_UID_AND_COMMAND_ATTESTED",
                    proc.is_dir() and
                    proc.stat().st_uid==ids.account_ids["service"] and
                    str(root/"service_server.py").encode()
                    in (proc/"cmdline").read_bytes())
            service.kill()
            yes("DISPOSABLE_SERVICE_KILLED",service.wait(8) is not None)
            service.close();service=None
            if sys.platform.startswith("linux"):
                proc=Path("/proc")/str(pid)
                if (proc.is_dir() and str(root/"service_server.py").encode()
                        in (proc/"cmdline").read_bytes()):
                    subprocess.run(["sudo","-n","kill","-KILL",str(pid)],
                                   capture_output=True,timeout=5,check=False)
            yes("ACTUAL_NATIVE_SERVICE_UNREACHABLE",lab.lab.check_dead(root))
            (root/"signals"/"p1c10a.fence.json").write_text(
                '{"kind":"crash"}',encoding="utf8")
            result=read_marker(root,"p1c10a.after.json",actor)
            yes("ORIGINAL_MAIN_ROUTE_DENIED_ON_SERVICE_LOSS",
                result["original_main_route_fenced_status"]==503)
            yes("ORIGINAL_APP_EXITS_CLEANLY",actor.wait(15)==0)
            actor.close();actor=None
            if sys.platform.startswith("linux"):
                from run_lab import command
                command(["sudo","-n","rm","--",str(root/"ipc"/"service.sock")])
            service=ids.start_service(root)
            restarted=baseline.wait_ready(service,root)
            yes("RESTART_STAYS_LOCKOUT",restarted["mode"]=="LOCKOUT")
            expected["mode"]="LOCKOUT"
            yes("ALL_ORIGINAL_MAIN_BUSINESS_RESULTS_DURABLE",
                snapshot(root)==expected)
            yes("TRUSTED_ORIGINAL_MAIN_COUPLE_RECOVERY_IN_LOCKOUT",
                assert_receipt(root,GOOD,handoff[GOOD]["grant"],success))
            yes("NO_NEW_HTTP_GRANT_ALLOWED_IN_LOCKOUT",
                issue(root,SPARE,TOKEN_F).get("ok") is False)
        else:
            yes("TRUSTED_SUPERVISOR_FENCE",
                baseline.check_supervisor(root,"fence")=="FENCED")
            (root/"signals"/"p1c10a.fence.json").write_text(
                '{"kind":"fence"}',encoding="utf8")
            result=read_marker(root,"p1c10a.after.json",actor)
            yes("ORIGINAL_MAIN_ACCEPT_DENIED_BY_FENCE",
                result["original_main_route_fenced_status"]==503)
            yes("ORIGINAL_APP_EXITS_CLEANLY",actor.wait(15)==0)
            actor.close();actor=None
            yes("SUPERVISOR_READ_ONLY_RECEIPT_IN_FENCE",
                assert_receipt(root,GOOD,handoff[GOOD]["grant"],success))
            yes("SUPERVISOR_ACK_LOCKOUT",
                baseline.check_supervisor(root,"ack")=="LOCKOUT")
            expected["mode"]="LOCKOUT"
            yes("LOCKOUT_PRESERVES_FOUR_TABLE_ATOMIC_RESULT",
                snapshot(root)==expected)
        last=baseline.check_supervisor(root,"status")
        yes("PRODUCTION_OR_MIGRATION_STILL_UNAUTHORIZED",
            last["mode"]=="LOCKOUT" and
            last["approved"] is False and
            last["migration_authorized"] is False)
        yes("TRUSTED_STOP_ONLY",
            baseline.check_supervisor(root,"stop")=="STOPPING")
        yes("SERVICE_STOPPED",service.wait(8)==0)
    finally:
        if actor is not None:
            if actor.poll() is None:actor.kill()
            actor.close()
        if service is not None:
            if service.poll() is None:service.kill()
            service.close()
        try:ids.restore_cleanup(root,vault,ipc)
        finally:temp.cleanup()
    yes("NO_DISPOSABLE_DATA_LEFT",not root.exists())
    return checks

def execute():
    baseline.ci_only()
    identities=baseline.Identities()
    identities.setup()
    try:
        if len(set(identities.account_ids.values()))!=3:
            raise RuntimeError("P1C10A_NOT_THREE_DISTINCT_NATIVE_IDENTITIES")
        fence=scenario(identities,False)
        crash=scenario(identities,True)
    finally:
        identities.cleanup()
    print("P1C10A_FENCE_CHECKS="+str(fence)+" PASS",flush=True)
    print("P1C10A_CRASH_CHECKS="+str(crash)+" PASS",flush=True)
    print("P1C10A_RELEASE_GATES_OPEN=9",flush=True)
    print("P1C10A_V1_0=NO-GO",flush=True)

if __name__=="__main__":
    execute()
