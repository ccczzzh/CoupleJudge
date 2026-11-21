"""P1C-9B native Windows/Linux actual OS-account durable receipt integration.

The full test is restricted to ephemeral GitHub runners and synthetic TEMP
SQLite. It never reads or writes Main, user G01, migration 0009 or production.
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

if Path(p1c6.__file__).resolve() != (P1C6/"run_lab.py").resolve():
    raise RuntimeError("P1C9B_WRONG_KERNEL_IDENTITY_HELPER")
P1C9A=ROOT/"implementation"/"p1c9a"
spec=importlib.util.spec_from_file_location("p1c9a_ci_support",P1C9A/"run_lab.py")
if spec is None or spec.loader is None:
    raise RuntimeError("P1C9B_MISSING_PINNED_P1C9A_LAB")
lab=importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
from native_transport import PeerError,request,endpoint_for

GOOD="ABCDEFGHJKLM"
UNCERTAIN="HJKLMNPQRSTU"
FAIL="WXYZ23456789"

def marker(root,name,actor):
    path=root/"signals"/name
    deadline=time.monotonic()+30
    while time.monotonic()<deadline:
        if path.is_file() and not path.is_symlink():
            return json.loads(path.read_text(encoding="utf8"))
        status=actor.poll()
        if status is not None:
            file=root/"signals"/"p1c9b.error.txt"
            error=file.read_text(encoding="utf8")[:2300] if file.is_file() else "NO_ACTOR_ERROR_MARKER"
            raise RuntimeError("P1C9B_NATIVE_ACTOR_DIED_"+str(status)+":"+error)
        time.sleep(.07)
    raise RuntimeError("P1C9B_ACTOR_MARKER_TIMEOUT_"+name)

def stage(root,ids):
    lab.stage(root,ids)
    shutil.copyfile(root/"service_server.py",root/"p1c9a_base_server.py")
    for name in ("service_server.py","app_actor.py","grant_probe.py"):
        shutil.copyfile(HERE/name,root/name)
    if sys.platform!="win32":
        for name in ("p1c9a_base_server.py","service_server.py",
                     "app_actor.py","grant_probe.py"):
            os.chmod(root/name,0o644)

def receipt(root,code,grant):
    return request(endpoint_for(root),{
        "op":"p1c9b_receipt",
        "digest":lab.digest(code),
        "auth_digest":grant,
    })

def count(root):
    return request(endpoint_for(root),{"op":"p1c9b_receipt_count"})

def assert_receipt(root,code,grant):
    value=receipt(root,code,grant)
    return (value.get("ok") is True and value.get("value")=={
        "result":"REVOKED","operation":"couple.invite.revoke",
        "committed":True,"durable":True,
    })

def check_dead(root,timeout=2):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        try:
            request(endpoint_for(root),{"op":"status"},timeout=.35)
        except (OSError,ValueError,PeerError):
            return True
        time.sleep(.10)
    return False

def scenario(ids,crash):
    temp,root,vault,ipc,public=lab.lab.lab.make_fixture()
    svc=None
    actor=None
    number=0
    kind="CRASH" if crash else "FENCE"

    def yes(label,predicate):
        nonlocal number
        if predicate is not True:
            raise RuntimeError("P1C9B_"+kind+"_FAILED_"+label)
        number+=1
        print("P1C9B_"+kind+"_"+label+"=PASS",flush=True)

    try:
        stage(root,ids)
        ids.configure(root,vault,ipc,public)
        svc=ids.start_service(root)
        initial=lab.lab.lab.wait_ready(svc,root)
        yes("DISPOSABLE_KERNEL_OS_DB_SERVICE",
            initial["mode"]=="OPEN" and
            initial["test_invite_counts"]=={"pending":3,"revoked":0}
            and initial["approved"] is False
            and initial["migration_authorized"] is False)
        yes("NO_RECEIPT_ON_NEW_FIXTURE",
            count(root)=={"ok":True,"value":0})

        actor=lab.start_actor(ids,root)
        enrolled=marker(root,"p1c9b.enrolled.json",actor)
        yes("REAL_OS_APP_INTENT",
            enrolled["three_intents"] is True and
            type(enrolled["actor_pid"]) is int and
            enrolled["actor_pid"]>0)
        yes("NO_UNTRUSTED_ISSUER_RECEIPT_OR_BEARER",
            enrolled["all_unauthorized_denied"] is True)
        yes("OS_VAULT_ACL_REMAINS_PRIVATE",
            enrolled["vault_denied"] is True)

        other=lab.issue(root,GOOD,lab.TOKEN_B)
        yes("SUPERVISOR_REJECTS_NON_OWNER",
            other.get("ok") is False)
        result={
            "good":lab.issue(root,GOOD,lab.TOKEN_A),
            "uncertain":lab.issue(root,UNCERTAIN,lab.TOKEN_A),
            "fail":lab.issue(root,FAIL,lab.TOKEN_A),
        }
        yes("THREE_EXACT_TRUSTED_ONE_USE_ISSUANCES",
            all(v.get("ok") is True for v in result.values()) and
            len(set(v.get("value") for v in result.values()))==3)
        grants={name:r["value"] for name,r in result.items()}
        with (root/"signals"/"p1c9b.grants.json").open("x",encoding="utf8") as f:
            json.dump(grants,f)
            f.flush()
            os.fsync(f.fileno())

        before=marker(root,"p1c9b.before.json",actor)
        for k,label in (
            ("cross_pid_denied","STOLEN_GRANT_OTHER_PID_DENIED"),
            ("wrong_target_denied","OPERATION_TARGET_BOUND"),
            ("lost_client_response_recovers_original",
             "DISCARDED_IPC_REPLY_RETRY_STABLE"),
            ("postcommit_uncertain_response",
             "POSTCOMMIT_SYNTHETIC_UNCERTAIN_REPLY"),
            ("postcommit_retry_recovers_original",
             "AMBIGUOUS_COMMIT_RESULT_RECOVERED"),
            ("precommit_rolls_back","PRECOMMIT_FAILURE_NO_PARTIAL_RESULT"),
            ("failed_grant_never_rearmed","FAILED_GRANT_NOT_REARMED"),
            ("app_receipt_lookup_denied","AUDIT_RECEIPT_SUPERVISOR_ONLY"),
        ):
            yes(label,before[k] is True)
        state=lab.lab.lab.check_supervisor(root,"status")
        real_pid=state.get("test_service_pid")
        yes("REAL_SERVICE_PID_ATTESTED",
            type(real_pid) is int and real_pid>1)
        yes("TWO_COMMITS_ONE_PENDING",
            state["test_invite_counts"]=={"pending":1,"revoked":2})
        yes("EXACTLY_TWO_DURABLE_RECEIPTS",
            count(root)=={"ok":True,"value":2})
        yes("SUCCESS_RECEIPT_RECOVERABLE",
            assert_receipt(root,GOOD,grants["good"]))
        yes("UNCERTAIN_RESPONSE_DURABLE_RECEIPT_RECOVERABLE",
            assert_receipt(root,UNCERTAIN,grants["uncertain"]))
        yes("PRECOMMIT_ROLLBACK_HAS_NO_RECEIPT",
            receipt(root,FAIL,grants["fail"]).get("ok") is False)
        yes("RECEIPT_KEY_TARGET_BINDING",
            receipt(root,FAIL,grants["good"]).get("ok") is False)
        yes("UNKNOWN_RECEIPT_HASH_DENIED",
            receipt(root,GOOD,"f"*64).get("ok") is False)

        if crash:
            if sys.platform.startswith("linux"):
                proc=Path("/proc")/str(real_pid)
                yes("ACTUAL_SERVICE_UID_AND_CMDLINE",
                    proc.is_dir() and
                    proc.stat().st_uid==ids.account_ids["service"] and
                    str(root/"service_server.py").encode() in
                    (proc/"cmdline").read_bytes())
            svc.kill()
            yes("KILLED_DISPOSABLE_SERVICE",svc.wait(8) is not None)
            svc.close()
            svc=None
            if sys.platform.startswith("linux"):
                proc=Path("/proc")/str(real_pid)
                if (proc.is_dir() and str(root/"service_server.py").encode()
                        in (proc/"cmdline").read_bytes()):
                    subprocess.run(["sudo","-n","kill","-KILL",str(real_pid)],
                                   capture_output=True,timeout=5,check=False)
            yes("REAL_NATIVE_DB_SERVICE_UNREACHABLE",check_dead(root))
            (root/"signals"/"p1c9b.fence.json").write_text(
                '{"kind":"crash"}',encoding="utf8")
            after=marker(root,"p1c9b.after.json",actor)
            yes("APP_CANNOT_MUTATE_WHEN_SERVICE_DEAD",
                after["worker_write_denied"] is True)
            yes("APP_ACTOR_EXITED",actor.wait(15)==0)
            actor.close();actor=None
            if sys.platform.startswith("linux"):
                from run_lab import command
                command(["sudo","-n","rm","--",str(root/"ipc"/"service.sock")])
            svc=ids.start_service(root)
            restarted=lab.lab.lab.wait_ready(svc,root)
            yes("RESTART_ALWAYS_LOCKOUT",
                restarted["mode"]=="LOCKOUT")
            yes("COMMITTED_TWO_INVITES_SURVIVED",
                restarted["test_invite_counts"]=={"pending":1,"revoked":2})
            yes("RECEIPT_ROWS_SURVIVE_SERVICE_CRASH",
                count(root)=={"ok":True,"value":2})
            yes("TRUSTED_RECOVERY_READ_AVAILABLE_IN_LOCKOUT",
                assert_receipt(root,GOOD,grants["good"]) and
                assert_receipt(root,UNCERTAIN,grants["uncertain"]))
            yes("FAILED_TRANSACTION_REMAINS_RECEIPT_FREE",
                receipt(root,FAIL,grants["fail"]).get("ok") is False)
            yes("NO_NEW_ISSUANCE_IN_LOCKOUT",
                lab.issue(root,GOOD,lab.TOKEN_A).get("ok") is False)
            yes("APP_ACCOUNT_LOCKOUT_DENIES_READ_AND_WRITE",
                ids.app_process(root,"count")==41)
        else:
            yes("OS_SUPERVISOR_FENCE",
                lab.lab.lab.check_supervisor(root,"fence")=="FENCED")
            (root/"signals"/"p1c9b.fence.json").write_text(
                '{"kind":"fence"}',encoding="utf8")
            after=marker(root,"p1c9b.after.json",actor)
            yes("WORKER_REQUEST_DENIED_AFTER_FENCE",
                after["worker_write_denied"] is True)
            yes("APP_ACTOR_EXITED",actor.wait(15)==0)
            actor.close();actor=None
            yes("SUPERVISOR_RECEIPTS_READABLE_IN_FENCE",
                assert_receipt(root,GOOD,grants["good"]))
            yes("SUPERVISOR_ACK_LOCKOUT",
                lab.lab.lab.check_supervisor(root,"ack")=="LOCKOUT")
            yes("SUPERVISOR_RECEIPTS_READABLE_IN_LOCKOUT",
                assert_receipt(root,UNCERTAIN,grants["uncertain"]))

        final=lab.lab.lab.check_supervisor(root,"status")
        yes("NO_RELEASE_OR_MIGRATION_AUTHORITY",
            final["mode"]=="LOCKOUT" and
            final["approved"] is False and
            final["migration_authorized"] is False)
        yes("TRUSTED_STOP",
            lab.lab.lab.check_supervisor(root,"stop")=="STOPPING")
        yes("SERVICE_STOPPED_CLEANLY",svc.wait(8)==0)
    finally:
        if actor is not None:
            if actor.poll() is None:
                actor.kill()
            actor.close()
        if svc is not None:
            if svc.poll() is None:
                svc.kill()
            svc.close()
        try:
            ids.restore_cleanup(root,vault,ipc)
        finally:
            temp.cleanup()
    yes("DISPOSABLE_ROOT_REMOVED",not root.exists())
    return number

def execute():
    lab.lab.lab.ci_only()
    ids=lab.lab.lab.Identities()
    ids.setup()
    try:
        if len(set(ids.account_ids.values()))!=3:
            raise RuntimeError("P1C9B_THREE_DISTINCT_OS_PRINCIPALS_REQUIRED")
        fence=scenario(ids,False)
        crash=scenario(ids,True)
    finally:
        ids.cleanup()
    print("P1C9B_FENCE_CHECKS="+str(fence)+" PASS",flush=True)
    print("P1C9B_CRASH_CHECKS="+str(crash)+" PASS",flush=True)
    print("P1C9B_RELEASE_GATES_OPEN=9",flush=True)
    print("P1C9B_V1_0=NO-GO",flush=True)

if __name__=="__main__":
    execute()
