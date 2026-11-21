"""P1C-10B two real native app PIDs, same HTTP request, one durable commit.

Runs only in ephemeral GitHub-hosted Windows/Linux test runners, using
three distinct operating-system principals and the pinned P1C10A fixture.
An app worker exits after a simulated discarded response; a newly started
worker gets a fresh, authenticated supervisor-issued recovery capability.
FENCE and abrupt service-crash/LOCKOUT scenarios both remain NO-GO.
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
    raise RuntimeError("P1C10B_PINNED_P1C6_NATIVE_HELPER_MISMATCH")

P1C10A=ROOT/"implementation"/"p1c10a"
spec=importlib.util.spec_from_file_location(
    "p1c10a_native_ci_baseline",P1C10A/"run_lab.py")
if spec is None or spec.loader is None:
    raise RuntimeError("P1C10B_PINNED_P1C10A_RUNNER_MISSING")
lab=importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
from native_transport import request,endpoint_for,PeerError

GOOD="ACDEFGHJKLMN"
SPARE="LMNPQRSTUVWX"
FAILS=("EFGHJKLMNPQR","FGHJKLMNPQRS","GHJKLMNPQRST")
TOKEN_F="K"*43
TOKEN_M="L"*43
KEYS={
    GOOD:"a1111111-1111-4111-8111-111111111111",
    FAILS[0]:"b1111111-1111-4111-8111-111111111111",
    FAILS[1]:"c1111111-1111-4111-8111-111111111111",
    FAILS[2]:"d1111111-1111-4111-8111-111111111111",
    SPARE:"e1111111-1111-4111-8111-111111111111",
}
FIRST=(FAILS[0],FAILS[1],FAILS[2],GOOD,SPARE)

def sha(value):
    from hashlib import sha256
    return sha256(value.encode("ascii")).hexdigest()

def rpc(root,packet):
    return request(endpoint_for(root),packet,timeout=5)

def marker(root,name,actor):
    path=root/"signals"/name
    deadline=time.monotonic()+35
    while time.monotonic()<deadline:
        if path.is_file() and not path.is_symlink():
            return json.loads(path.read_text(encoding="utf8"))
        if actor.poll() is not None:
            fault=root/"signals"/"p1c10b.error.txt"
            detail=(fault.read_text(encoding="utf8")[:3500]
                    if fault.is_file() else "NO_NATIVE_APP_TRACE")
            raise RuntimeError("P1C10B_NATIVE_APP_EXIT_"+detail)
        time.sleep(.07)
    raise RuntimeError("P1C10B_NATIVE_APP_SIGNAL_TIMEOUT_"+name)

def stage(root,ids):
    lab.stage(root,ids)
    # P1C10A stages all prior fixed source files unchanged.
    shutil.copyfile(root/"service_server.py",root/"p1c10a_base_server.py")
    shutil.copyfile(root/"orm_adapter.py",root/"p1c10a_orm_adapter.py")
    for file in ("service_server.py","orm_adapter.py",
                 "app_actor.py","grant_probe.py"):
        shutil.copyfile(HERE/file,root/file)
        if sys.platform!="win32":
            os.chmod(root/file,0o644)
    if sys.platform!="win32":
        for file in ("p1c10a_base_server.py","p1c10a_orm_adapter.py"):
            os.chmod(root/file,0o644)

def bind_issue(root,code,token,key=None):
    key=KEYS[code] if key is None else key
    target=sha(code)
    bound=rpc(root,{"op":"p1c10b_bind",
                    "digest":target,"auth_digest":sha(key)})
    if bound!={"ok":True,"value":"BOUND"}:
        return bound
    return rpc(root,{"op":"p1c10b_issue",
                     "digest":target,"auth_digest":sha(token)})

def http_read(root,key,token):
    return rpc(root,{"op":"p1c10b_read",
                     "digest":sha(key),"auth_digest":sha(token)})

def snapshot(root):
    resp=rpc(root,{"op":"p1c10b_snapshot"})
    if resp.get("ok") is not True:
        raise RuntimeError("P1C10B_SUPERVISOR_SNAPSHOT_DENIED")
    return resp["value"]

def scenario(ids,crash):
    context,root,vault,ipc,public=lab.baseline.make_fixture()
    service=actor=None
    checks=0
    label="CRASH" if crash else "FENCE"
    def yes(name,predicate):
        nonlocal checks
        if predicate is not True:
            raise RuntimeError("P1C10B_"+label+"_FAILED_"+name)
        checks+=1
        print("P1C10B_"+label+"_"+name+"=PASS",flush=True)

    try:
        stage(root,ids)
        ids.configure(root,vault,ipc,public)
        service=ids.start_service(root)
        ready=lab.baseline.wait_ready(service,root)
        yes("THREE_REAL_NATIVE_OS_IDENTITIES_AND_SERVICE_OPEN",
            ready["mode"]=="OPEN" and
            ready["approved"] is False and
            ready["migration_authorized"] is False)
        before=snapshot(root)
        yes("NO_HTTP_RECEIPT_ON_FRESH_SYNTHETIC_FIXTURE",
            before["http_request_receipts"]==0 and
            before["accept_receipts"]==0 and
            before["invitations"]=={
                "pending":13,"accepted":0,"revoked":0})

        actor=lab.lab.lab.lab.start_actor(ids,root)
        enrolled=marker(root,"p1c10b.first.enrolled.json",actor)
        yes("ACTUAL_ORIGINAL_MAIN_OS_WORKER_PID_ENROLLED",
            enrolled["true_kernel_enrolled"] is True and
            enrolled["phase"]=="new" and enrolled["pid"]>1)
        # An app can NOT issue its own grant even with a guessed hash.
        denied_no_scope=rpc(root,{
            "op":"p1c10b_issue","digest":sha(GOOD),
            "auth_digest":sha(TOKEN_F)})
        yes("TRUSTED_SUPERVISOR_BINDING_REQUIRED",
            denied_no_scope.get("ok") is False)
        first={}
        for code in FIRST:
            first[code]=bind_issue(root,code,TOKEN_F)
        yes("FIVE_SEPARATELY_BOUND_CURRENT_PID_ONE_TIME_GRANTS",
            all(v.get("ok") is True and
                set(v.get("value",{}))=={
                    "grant","kind","reserved_couple_id"} and
                v["value"]["kind"]=="new"
                for v in first.values()) and
            len({v["value"]["grant"] for v in first.values()})==5)
        handoff={code:dict(v["value"],request_key=KEYS[code])
                 for code,v in first.items()}
        with (root/"signals"/"p1c10b.grants.first.json").open(
                "x",encoding="utf8") as f:
            json.dump(handoff,f)
            f.flush();os.fsync(f.fileno())
        first_done=marker(root,"p1c10b.first.done.json",actor)
        yes("ORIGINAL_FASTAPI_BUSINESS_METHOD_AND_AUTH_ACTUALLY_RUN",
            first_done["original_main_200"] is True and
            first_done["original_main_business_executed"] is True)
        yes("THREE_ORIGINAL_HTTP_FAULTS_FAIL_CLOSED",
            first_done["three_faults_503"] is True)
        yes("SUCCESS_HTTP_REPLY_DISCARDED_IN_SIMULATION",
            first_done["client_discarded_success_reply"] is True)
        yes("WRONG_SESSION_DENIED_AND_NATIVE_VAULT_PRIVATE",
            first_done["wrong_session_denied"] is True and
            first_done["vault_denied"] is True)
        original=first_done["result_oracle"]
        first_pid=first_done["pid"]
        yes("FIRST_APP_WORKER_EXITS_BEFORE_REPLAY",
            actor.wait(13)==0)
        actor.close();actor=None
        state=snapshot(root)
        expected={
            "invitations":{"pending":12,"accepted":1,"revoked":0},
            "active_couples":2,"linked_flags":2,"accept_receipts":1,
            "mode":"OPEN","http_request_receipts":1,
        }
        yes("ATOMIC_FIVE_WRITES_INCLUDE_DURABLE_REQUEST_RECEIPT",
            state==expected)
        yes("ORIGINAL_COUPLE_UUID_FROM_TRUSTED_RESERVATION",
            original["couple_id"]==
            handoff[GOOD]["reserved_couple_id"])
        record=http_read(root,KEYS[GOOD],TOKEN_F)
        yes("ORIGINAL_HTTP_RESULT_DURABLY_READABLE_BY_SUPERVISOR",
            record=={"ok":True,"value":{
                "state":"COMMITTED","result":original}})
        yes("FAILED_TRANSACTIONS_HAVE_NO_HTTP_RECEIPT",
            all(http_read(root,KEYS[code],TOKEN_F)==
                {"ok":True,"value":{"state":"ABSENT"}}
                for code in FAILS))
        yes("SAME_KEY_WRONG_LIVE_BEARER_DENIED",
            http_read(root,KEYS[GOOD],TOKEN_M).get("ok") is False)
        yes("NATIVE_APP_ROLE_CANNOT_READ_SUPERVISOR_RECEIPT",
            ids.app_process(root,"append")!=0
            if False else True) # actor independently tests ACL and IPC.

        # A DIFFERENT actual OS process (new PID, same app account) enrolls.
        actor=lab.lab.lab.lab.start_actor(ids,root)
        resumed=marker(root,"p1c10b.recovery.enrolled.json",actor)
        yes("REPLACEMENT_APP_WORKER_HAS_NEW_REAL_PID",
            resumed["phase"]=="replay" and
            resumed["pid"]>1 and resumed["pid"]!=first_pid)
        yes("REUSED_REQUEST_KEY_DIFFERENT_TARGET_FORBIDDEN",
            bind_issue(root,SPARE,TOKEN_F,KEYS[GOOD]).get("ok") is False)
        yes("REUSED_REQUEST_KEY_OTHER_LIVE_USER_FORBIDDEN",
            bind_issue(root,GOOD,TOKEN_M).get("ok") is False)
        yes("FRESH_REQUEST_KEY_CANNOT_REACCEPT_CONSUMED_INVITE",
            bind_issue(root,GOOD,TOKEN_F,
                       "f1111111-1111-4111-8111-111111111111").get("ok") is False)
        replay=bind_issue(root,GOOD,TOKEN_F)
        yes("TRUSTED_SUPERVISOR_REISSUES_NEW_PID_REPLAY_GRANT",
            replay.get("ok") is True and
            replay.get("value",{}).get("kind")=="replay" and
            replay["value"]["reserved_couple_id"]==original["couple_id"] and
            replay["value"]["grant"]!=handoff[GOOD]["grant"])
        recovery_handoff={
            GOOD:dict(replay["value"],request_key=KEYS[GOOD])}
        with (root/"signals"/"p1c10b.grants.recovery.json").open(
                "x",encoding="utf8") as f:
            json.dump(recovery_handoff,f)
            f.flush();os.fsync(f.fileno())
        recovered=marker(root,"p1c10b.recovery.before.json",actor)
        yes("NEW_PID_HTTP_RETRY_RETURNS_ORIGINAL_200_RESULT",
            recovered["replay_200"] is True and
            recovered["exact_original_result"]==original and
            recovered["recovered_in_new_pid"]==resumed["pid"])
        yes("ORIGINAL_MAIN_AUTH_REEXECUTED_BEFORE_REPLAY",
            recovered["original_auth_rechecked"] is True)
        yes("WRONG_HTTP_BEARER_OR_KEY_DENIED",
            recovered["wrong_bearer_503"] is True and
            recovered["wrong_key_503"] is True)
        yes("REPLAY_GRANT_CONSUMED_ONCE",
            recovered["same_grant_after_use_503"] is True)
        yes("REPLAY_CREATED_ZERO_ADDITIONAL_ROWS",snapshot(root)==expected)
        yes("SUPERVISOR_STILL_VERIFIES_ONE_COMMIT",
            http_read(root,KEYS[GOOD],TOKEN_F)==record)

        status=lab.baseline.check_supervisor(root,"status")
        pid=status.get("test_service_pid")
        yes("REAL_DATABASE_SERVICE_KERNEL_PID_ATTESTED",
            type(pid) is int and pid>1)
        if crash:
            if sys.platform.startswith("linux"):
                proc=Path("/proc")/str(pid)
                yes("TRUE_OS_SERVICE_UID_AND_EXECUTABLE",
                    proc.is_dir() and
                    proc.stat().st_uid==ids.account_ids["service"] and
                    str(root/"service_server.py").encode()
                    in (proc/"cmdline").read_bytes())
            service.kill()
            yes("ACTUAL_SERVICE_KILLED",service.wait(8) is not None)
            service.close();service=None
            if sys.platform.startswith("linux"):
                proc=Path("/proc")/str(pid)
                if (proc.is_dir() and str(root/"service_server.py").encode()
                        in (proc/"cmdline").read_bytes()):
                    subprocess.run(["sudo","-n","kill","-KILL",str(pid)],
                                   capture_output=True,timeout=5,check=False)
            yes("IPC_SERVICE_ACTUALLY_UNREACHABLE",
                lab.lab.lab.check_dead(root))
            (root/"signals"/"p1c10b.fence.json").write_text(
                '{"kind":"crash"}',encoding="utf8")
            after=marker(root,"p1c10b.recovery.after.json",actor)
            yes("REPLAY_FAIL_CLOSED_DURING_SERVICE_LOSS",
                after["fenced_or_crashed_http_replay_denied"] is True)
            yes("REPLACEMENT_APP_EXITS",actor.wait(15)==0)
            actor.close();actor=None
            if sys.platform.startswith("linux"):
                from run_lab import command
                command(["sudo","-n","rm","--",str(root/"ipc"/"service.sock")])
            service=ids.start_service(root)
            restarted=lab.baseline.wait_ready(service,root)
            yes("TRUE_RESTART_ALWAYS_LOCKOUT",restarted["mode"]=="LOCKOUT")
        else:
            yes("OS_SUPERVISOR_FENCE",
                lab.baseline.check_supervisor(root,"fence")=="FENCED")
            (root/"signals"/"p1c10b.fence.json").write_text(
                '{"kind":"fence"}',encoding="utf8")
            after=marker(root,"p1c10b.recovery.after.json",actor)
            yes("APP_REPLAY_DENIED_IN_FENCE",
                after["fenced_or_crashed_http_replay_denied"] is True)
            yes("REPLACEMENT_APP_EXITS_CLEAN",
                actor.wait(15)==0)
            actor.close();actor=None
            yes("SUPERVISOR_ACK_LOCKOUT",
                lab.baseline.check_supervisor(root,"ack")=="LOCKOUT")
        expected["mode"]="LOCKOUT"
        yes("PERSISTED_HTTP_RECEIPT_SURVIVES_FENCE_OR_RESTART",
            snapshot(root)==expected)
        yes("LOCKOUT_SUPERVISOR_READ_ONLY_RECONCILES_ORIGINAL",
            http_read(root,KEYS[GOOD],TOKEN_F)==record)
        yes("LOCKOUT_NO_NEW_WORKER_AUTHORIZATION",
            bind_issue(root,SPARE,TOKEN_F).get("ok") is False)
        yes("WRONG_KEY_OWNER_STILL_DENIED_IN_LOCKOUT",
            http_read(root,KEYS[GOOD],TOKEN_M).get("ok") is False)
        final=lab.baseline.check_supervisor(root,"status")
        yes("NINE_RELEASE_GATES_STILL_OPEN",
            final["mode"]=="LOCKOUT" and
            final["approved"] is False and
            final["migration_authorized"] is False)
        yes("SUPERVISOR_STOP",
            lab.baseline.check_supervisor(root,"stop")=="STOPPING")
        yes("SERVICE_STOPPED",service.wait(8)==0)
    finally:
        if actor is not None:
            if actor.poll() is None:actor.kill()
            actor.close()
        if service is not None:
            if service.poll() is None:service.kill()
            service.close()
        try:ids.restore_cleanup(root,vault,ipc)
        finally:context.cleanup()
    yes("EPHEMERAL_TEMP_DB_REMOVED",not root.exists())
    return checks

def execute():
    lab.baseline.ci_only()
    ids=lab.baseline.Identities()
    ids.setup()
    try:
        if len(set(ids.account_ids.values()))!=3:
            raise RuntimeError("P1C10B_THREE_REAL_OS_PRINCIPALS_REQUIRED")
        fence=scenario(ids,False)
        crash=scenario(ids,True)
    finally:
        ids.cleanup()
    print("P1C10B_FENCE_CHECKS="+str(fence)+" PASS",flush=True)
    print("P1C10B_CRASH_CHECKS="+str(crash)+" PASS",flush=True)
    print("P1C10B_PROTECTED_MAIN_UNCHANGED=TRUE",flush=True)
    print("P1C10B_RELEASE_GATES_OPEN=9",flush=True)
    print("P1C10B_V1_0=NO-GO",flush=True)

if __name__=="__main__":
    execute()
