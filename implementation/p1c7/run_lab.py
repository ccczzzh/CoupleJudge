"""P1C-7 actual Main auth and /couples/me route under app UID/SID.

Reuses fully cross-account P1C6 OS permission preparation and native pipe.
The original backend/app tree is copied verbatim to a disposable directory,
so the actual FastAPI route, get_db, get_current_user_id and SQLAlchemy
statement structures run in a truly separate ordinary-app OS process.

The test process injects only a read-only ORM adapter and fake TEST session
grants. Native IPC still checks app OS SID/UID. Unpatched original application
remains default DENY, and a query outside the typed allowlist never executes.

No production SQLite, real WeChat login, schema migration, G01, or Main writes.
"""
from __future__ import annotations
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"implementation"/"p1c6"))
from run_lab import (Identities,make_fixture,wait_ready,check_supervisor,ci_only)
from windows_process import start_as

def wait_file(root,name,child,timeout=24):
    path=root/"signals"/name
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if child.poll() is not None:
            raise RuntimeError("P1C7_APP_CHILD_DIED_BEFORE_MARKER_"+
                               name+":"+str(child.poll()))
        if path.is_file() and not path.is_symlink():
            import json
            return json.loads(path.read_text(encoding="utf8"))
        time.sleep(.08)
    raise RuntimeError("P1C7_APP_MARKER_TIMEOUT_"+name)

def setup_source(root,identities):
    for name in ("service_server.py","orm_adapter.py","app_actor.py"):
        shutil.copyfile(HERE/name,root/name)
    shutil.copyfile(ROOT/"implementation/p1c6/service_server.py",
                    root/"p1c6_base_server.py")
    # Copy exact audited backend Python sources, no test rewrite.
    (root/"backend").mkdir()
    shutil.copytree(ROOT/"backend"/"app",root/"backend"/"app",
                    ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
    signals=root/"signals"
    signals.mkdir()
    if sys.platform=="win32":
        from run_lab import command
        # App writes ONLY test markers, never vault or service source.
        command(["icacls",str(signals),"/grant",
                 identities.names["app"]+":(OI)(CI)(M)"])
    else:
        os.chmod(signals,0o777)
        for name in ("service_server.py","orm_adapter.py","app_actor.py",
                     "p1c6_base_server.py"):
            os.chmod(root/name,0o644)

def start_actor(identities,root):
    args=[sys.executable,"-B",str(root/"app_actor.py")]
    if sys.platform=="win32":
        return start_as(identities.app,identities.app_pw,args)
    from run_lab import LinuxChild
    p=subprocess.Popen(["sudo","-n","-u",identities.app,*args],
                       stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL,start_new_session=True)
    return LinuxChild(p)

def execute():
    ci_only()
    passed=0
    def yes(name,condition):
        nonlocal passed
        if condition is not True:
            raise RuntimeError("P1C7_FAIL_CLOSED_"+name)
        passed+=1
        print("P1C7_"+name+"=PASS",flush=True)

    ids=Identities()
    ids.setup()
    yes("THREE_DISTINCT_OS_PRINCIPALS",
        len(set(ids.account_ids.values()))==3)
    temp,root,vault,ipc,public=make_fixture()
    svc=None
    actor=None
    try:
        setup_source(root,ids)
        ids.configure(root,vault,ipc,public)
        svc=ids.start_service(root)
        ready=wait_ready(svc,root)
        yes("DISTINCT_NATIVE_SERVICE_INIT",
            ready["mode"]=="OPEN" and ready["db_count"]==1)
        yes("NO_PRODUCTION_MIGRATION_AUTHORITY",
            ready["migration_authorized"] is False)
        actor=start_actor(ids,root)
        before=wait_file(root,"p1c7.before.json",actor)
        yes("ACTUAL_MAIN_ROUTE_RESPONDS_200",before["real_main_route"]==200)
        yes("MAIN_BEARER_VALIDATION_BEFORE_DB",
            before["missing_bearer"]==401 and
            before["unknown_bearer"]==401)
        yes("MAIN_INDEPENDENT_AUTH_AND_API_SCOPES",
            before["auth_and_api_separate"] is True)
        yes("UNKNOWN_SQLALCHEMY_QUERY_DEFAULT_DENY",
            before["unsupported_orm"]==503)
        yes("APP_ACCOUNT_CANNOT_OPEN_REAL_SERVICE_VAULT",
            before["app_cannot_open_db"] is True)
        yes("MAIN_ORIGINAL_ENGINE_NEVER_CONSTRUCTED",
            before["production_engine_used"] is False)
        yes("SUPERVISOR_FENCE_SERVICE",
            check_supervisor(root,"fence")=="FENCED")
        (root/"signals"/"p1c7.fence.signal").write_text("TEST_PHASE_ONLY",
                                                        encoding="utf8")
        after=wait_file(root,"p1c7.after.json",actor)
        yes("FENCE_DENIES_REAL_AUTH_AND_API_ROUTE",
            after["fenced_route_status"]==503)
        yes("NO_RAW_FALLBACK_ON_FENCE",
            after["production_engine_used"] is False)
        code=actor.wait(12)
        yes("ACTUAL_MAIN_APP_PROCESS_EXITED_CLEANLY",code==0)
        actor.close();actor=None
        yes("SUPERVISOR_ACK_LOCKOUT",
            check_supervisor(root,"ack")=="LOCKOUT")
        status=check_supervisor(root,"status")
        yes("LOCKOUT_PRESERVES_TEST_DATA",
            status["mode"]=="LOCKOUT" and status["db_count"]==1)
        yes("PRODUCTION_RELEASE_STILL_DENIED",
            status["approved"] is False and
            status["migration_authorized"] is False)
        yes("SUPERVISOR_STOPS_TEST_SERVICE",
            check_supervisor(root,"stop")=="STOPPING")
        yes("NATIVE_SERVICE_EXITED_CLEANLY",svc.wait(8)==0)
    finally:
        if actor is not None:
            if actor.poll() is None:actor.kill()
            actor.close()
        if svc is not None:
            if svc.poll() is None:svc.kill()
            svc.close()
        try:ids.restore_cleanup(root,vault,ipc)
        finally:
            temp.cleanup()
            ids.cleanup()
    yes("DISPOSABLE_MAIN_API_AND_DB_ROOT_REMOVED",not root.exists())
    print("P1C7_INTEGRATION_CHECKS="+str(passed)+"/"+str(passed)+" PASS",flush=True)
    print("P1C7_REAL_MAIN_AUTH_DEPENDENCY_AND_COUPLES_ROUTE=TRUE")
    print("P1C7_TYPED_READONLY_ORM_IPC_BRIDGE=TRUE")
    print("P1C7_GENERIC_SQLALCHEMY_ORM_OVER_IPC=FALSE")
    print("P1C7_PRODUCTION_MAIN_ENGINE_MIGRATED=FALSE")
    print("P1C7_G01_UNCOMMITTED_REVIEWED=FALSE")
    print("P1C7_RELEASE_GATES_OPEN=9")
    print("P1C7_V1_0=NO-GO")

if __name__=="__main__":execute()
