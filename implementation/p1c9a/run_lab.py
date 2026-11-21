"""P1C-9A REAL OS-account supervisor grant and worker PID binding lab.

Windows named-pipe peer kernel SID/PID and Linux SO_PEERCRED UID/PID are
verified by P1C6 native transport. All OS accounts and private SQLite data
are disposable; this script refuses developer machines.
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
    raise RuntimeError("P1C9A_WRONG_OS_IDENTITY_HELPER")

P1C8=ROOT/"implementation"/"p1c8"
spec=importlib.util.spec_from_file_location("p1c8_ci_support",P1C8/"run_lab.py")
if spec is None or spec.loader is None:
    raise RuntimeError("P1C9A_MISSING_PINNED_P1C8_TEST_RUNNER")
lab=importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
from native_transport import PeerError, request, endpoint_for
from windows_process import start_as

TOKEN_A="A"*43
TOKEN_B="B"*43
VALID_CODE="ABCDEFGHJKLM"
RACE_CODE="HJKLMNPQRSTU"
FAIL_CODE="WXYZ23456789"

def digest(value):
    from hashlib import sha256
    return sha256(value.encode("ascii")).hexdigest()

def stage(root,identities):
    lab.stage(root,identities)
    # Reuse P1C8's exact service and native IPC baseline unmodified as
    # the parent. Only NEW code lives in implementation/p1c9a.
    shutil.copyfile(root/"service_server.py",root/"p1c8_base_server.py")
    for name in ("service_server.py","app_actor.py","grant_probe.py"):
        shutil.copyfile(HERE/name,root/name)
    if sys.platform!="win32":
        for name in ("p1c8_base_server.py",
                     "service_server.py","app_actor.py","grant_probe.py"):
            os.chmod(root/name,0o644)

def start_actor(ids,root):
    args=[sys.executable,"-B",str(root/"app_actor.py"),"--actor"]
    if sys.platform=="win32":
        return start_as(ids.app,ids.app_pw,args)
    p=subprocess.Popen(["sudo","-n","-u",ids.app,*args],
                       stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL,
                       start_new_session=True)
    return p1c6.LinuxChild(p)

def read_marker(root,name,actor):
    # Unlike the P1C7 reader, check the durable marker FIRST. The P1C9A
    # actor writes its final marker and immediately exits successfully.
    # Observing exit(0) before checking the already-written marker would
    # incorrectly report an OS process failure on fast Linux runners.
    target=root/"signals"/name
    deadline=time.monotonic()+28
    while time.monotonic()<deadline:
        if target.is_file() and not target.is_symlink():
            return json.loads(target.read_text(encoding="utf8"))
        exitcode=actor.poll()
        if exitcode is not None:
            error=root/"signals"/"p1c9a.error.txt"
            details=(error.read_text(encoding="utf8")[:2000]
                     if error.is_file() else "NO_ACTOR_ERROR_MARKER")
            raise RuntimeError("P1C9A_NATIVE_APP_EXIT_"+
                               str(exitcode)+":"+details)
        time.sleep(.06)
    raise RuntimeError("P1C9A_NATIVE_APP_MARKER_TIMEOUT_"+name)

def issue(root,code,token,short=False):
    op="p1c9a_issue_short" if short else "p1c9a_issue"
    return request(endpoint_for(root),{
        "op":op,"digest":digest(code),
        "auth_digest":digest(token),
    })

def scenario(ids,crash):
    temp,root,vault,ipc,public=lab.lab.make_fixture()
    service=None
    actor=None
    checks=0
    mode="CRASH" if crash else "FENCE"

    def yes(key,ok):
        nonlocal checks
        if ok is not True:
            raise RuntimeError("P1C9A_"+mode+"_FAILED_"+key)
        checks+=1
        print("P1C9A_"+mode+"_"+key+"=PASS",flush=True)
    try:
        stage(root,ids)
        ids.configure(root,vault,ipc,public)
        service=ids.start_service(root)
        initial=lab.lab.wait_ready(service,root)
        yes("NATIVE_SEPARATE_ACCOUNT_SERVICE",
            initial["mode"]=="OPEN" and
            initial["test_invite_counts"]=={"pending":3,"revoked":0})
        yes("NO_PRODUCTION_MIGRATION",
            initial["approved"] is False and
            initial["migration_authorized"] is False)

        actor=start_actor(ids,root)
        enrolled=read_marker(root,"p1c9a.enrolled.json",actor)
        yes("APP_TRUE_KERNEL_WORKER_ENROLLED",
            enrolled["enrollments"]==3 and
            type(enrolled["actor_pid"]) is int and
            enrolled["actor_pid"]>0)
        yes("APP_CANNOT_MINT_APPROVAL",
            enrolled["app_issue_denied"] is True)
        yes("LEGACY_BEARER_ONLY_WRITE_DISABLED",
            enrolled["legacy_bearer_only_denied"] is True)
        yes("FAKE_CAPABILITY_DENIED",
            enrolled["random_grant_denied"] is True)
        yes("APP_NATIVE_VAULT_ACL_DENY",
            enrolled["direct_vault_denied"] is True)

        # The separate trusted supervisor is the ONLY authority capable
        # of handing the service a synthetic authenticated write intent.
        invalid=issue(root,VALID_CODE,TOKEN_B)
        yes("SUPERVISOR_CANNOT_AUTHORIZE_NON_OWNER",
            invalid.get("ok") is False)
        short_token=issue(root,FAIL_CODE,TOKEN_A,short=True)
        valid=issue(root,VALID_CODE,TOKEN_A)
        spare=issue(root,RACE_CODE,TOKEN_A)
        grants={"valid":valid.get("value"),
                "spare":spare.get("value"),
                "short":short_token.get("value")}
        yes("SUPERVISOR_ISSUED_THREE_EXACT_GRANTS",
            all(x.get("ok") is True for x in (valid,spare,short_token)) and
            all(type(t) is str and len(t)==64 for t in grants.values()) and
            len(set(grants.values()))==3)
        # Test-only supervisor-to-actor handoff. The service never sends
        # bearer session hashes or writes authorization grants to app RPCs.
        with (root/"signals"/"p1c9a.grants.json").open("x",encoding="utf8") as f:
            json.dump(grants,f)
            f.flush()
            os.fsync(f.fileno())
        grants.clear()  # do not accidentally print capability material

        before=read_marker(root,"p1c9a.before.json",actor)
        for label,key in (
            ("INVITE_TARGET_BOUND","wrong_target"),
            ("STOLEN_SAME_ACCOUNT_OTHER_PID_DENIED","cross_process_denied"),
            ("SHORT_EXPIRATION_ENFORCED","expired_denied"),
            ("SINGLE_AUTHORIZED_COMMIT","one_commit"),
            ("SINGLE_USE_REPLAY_DENIED","replay_denied"),
            ("SPARE_UNCONSUMED_FOR_FAULT","unused_spare"),
        ):
            yes(label,before[key] is True)
        status=lab.lab.check_supervisor(root,"status")
        actual_service_pid=status.get("test_service_pid")
        yes("NATIVE_SERVICE_ACTUAL_PID_ATTESTED",
            type(actual_service_pid) is int and actual_service_pid>1)
        yes("ONLY_ONE_TEST_INVITE_REVOKED",
            status["test_invite_counts"]=={"pending":2,"revoked":1})
        counts=request(endpoint_for(root),{"op":"p1c9a_grant_status"})
        yes("SERVICE_GRANT_REGISTRY_ACCOUNTED",
            counts.get("ok") is True and
            counts.get("value",{}).get("issued")==3 and
            counts["value"]["used"]==2 and
            counts["value"]["pending"]==0)

        if crash:
            # A Linux sudo launcher may exit before its real nobody child
            # dies. Attest service-owned PID and executable BEFORE killing,
            # then ensure the actual DB service is absent (not only sudo).
            if sys.platform.startswith("linux"):
                proc=Path("/proc")/str(actual_service_pid)
                yes("ACTUAL_SERVICE_EXECUTABLE_AND_UID_VERIFIED",
                    proc.is_dir() and
                    proc.stat().st_uid==ids.account_ids["service"] and
                    str(root/"service_server.py").encode() in
                    (proc/"cmdline").read_bytes())
            service.kill()
            yes("SERVICE_KILLED_WITH_UNUSED_GRANT",
                service.wait(8) is not None)
            service.close()
            service=None
            if sys.platform.startswith("linux"):
                proc=Path("/proc")/str(actual_service_pid)
                if proc.is_dir():
                    # The recorded PID was kernel-verified above and is
                    # confined to this disposable CI-owned service.
                    if str(root/"service_server.py").encode() in (proc/"cmdline").read_bytes():
                        subprocess.run(["sudo","-n","kill","-KILL",
                                        str(actual_service_pid)],
                                       capture_output=True,timeout=5,
                                       check=False)
            gone=False
            for _ in range(12):
                try:
                    request(endpoint_for(root),{"op":"status"},timeout=.5)
                except (OSError,ValueError,PeerError):
                    gone=True
                    break
                time.sleep(.12)
            yes("ACTUAL_OS_DB_SERVICE_UNREACHABLE",gone)
            (root/"signals"/"p1c9a.fence.json").write_text(
                '{"kind":"crash"}',encoding="utf8")
            after=read_marker(root,"p1c9a.after.json",actor)
            yes("WORKER_REDEEM_AFTER_CRASH_DENIED",
                after["post_fence_or_crash_denied"] is True)
            yes("APP_EXIT_CLEAN",
                actor.wait(15)==0)
            actor.close();actor=None
            if sys.platform.startswith("linux"):
                from run_lab import command
                command(["sudo","-n","rm","--",str(root/"ipc"/"service.sock")])
            service=ids.start_service(root)
            restored=lab.lab.wait_ready(service,root)
            yes("RESTART_ENTERS_LOCKOUT",
                restored["mode"]=="LOCKOUT")
            yes("COMMITTED_STATE_SURVIVES_CRASH",
                restored["test_invite_counts"]=={"pending":2,"revoked":1})
            yes("NO_ISSUER_REACTIVATION_AFTER_CRASH",
                issue(root,RACE_CODE,TOKEN_A).get("ok") is False)
        else:
            yes("SUPERVISOR_FENCE",
                lab.lab.check_supervisor(root,"fence")=="FENCED")
            (root/"signals"/"p1c9a.fence.json").write_text(
                '{"kind":"fence"}',encoding="utf8")
            after=read_marker(root,"p1c9a.after.json",actor)
            yes("UNUSED_GRANT_REJECTED_AFTER_FENCE",
                after["post_fence_or_crash_denied"] is True)
            yes("APP_EXIT_CLEAN",actor.wait(15)==0)
            actor.close();actor=None
            yes("FENCE_ACK_LOCKOUT",
                lab.lab.check_supervisor(root,"ack")=="LOCKOUT")

        final=lab.lab.check_supervisor(root,"status")
        yes("PRODUCTION_AUTHORIZATION_STAYS_NO_GO",
            final["mode"]=="LOCKOUT" and
            final["approved"] is False and
            final["migration_authorized"] is False)
        yes("SERVICE_STOP",
            lab.lab.check_supervisor(root,"stop")=="STOPPING")
        yes("SERVICE_EXIT_CLEAN",service.wait(8)==0)
    finally:
        if actor is not None:
            if actor.poll() is None:
                actor.kill()
            actor.close()
        if service is not None:
            if service.poll() is None:
                service.kill()
            service.close()
        try:
            ids.restore_cleanup(root,vault,ipc)
        finally:
            temp.cleanup()
    yes("DISPOSABLE_ROOT_REMOVED",not root.exists())
    return checks

def execute():
    lab.lab.ci_only()
    ids=lab.lab.Identities()
    ids.setup()
    try:
        if len(set(ids.account_ids.values()))!=3:
            raise RuntimeError("P1C9A_DISTINCT_SERVICE_APP_SUPERVISOR_REQUIRED")
        fence=scenario(ids,False)
        crash=scenario(ids,True)
    finally:
        ids.cleanup()
    print("P1C9A_FENCE_CHECKS="+str(fence)+" PASS",flush=True)
    print("P1C9A_CRASH_CHECKS="+str(crash)+" PASS",flush=True)
    print("P1C9A_RELEASE_GATES_OPEN=9",flush=True)
    print("P1C9A_V1_0=NO-GO",flush=True)

if __name__=="__main__":
    execute()
