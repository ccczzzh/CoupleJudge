"""P1C-7 source audit: real Main untouched, exactly-one transport extension."""
from __future__ import annotations
import ast
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
MAIN="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
PARENT="f2e42a3f3a0298e223a586d3459f392760b6e578"
EXPECTED={
    "implementation/p1c6/native_transport.py",
    "implementation/p1c7/service_server.py",
    "implementation/p1c7/orm_adapter.py",
    "implementation/p1c7/app_actor.py",
    "implementation/p1c7/run_lab.py",
    "implementation/p1c7/test_orm_mapping.py",
    "implementation/p1c7/audit.py",
    "implementation/p1c7/README.md",
    ".github/workflows/p1c7-isolated.yml",
}

class Refused(RuntimeError):pass
def git(*args):
    p=subprocess.run(["git","-C",str(ROOT),*args],
                     capture_output=True,timeout=25,check=False)
    if p.returncode:raise Refused("PINNED_GIT_READ_FAILED")
    return p.stdout.decode("utf-8-sig").strip()

def audit():
    if git("rev-parse","refs/remotes/origin/main")!=MAIN:
        raise Refused("P1C7_PROTECTED_MAIN_DRIFT")
    p=subprocess.run(["git","-C",str(ROOT),"merge-base","--is-ancestor",
                      PARENT,"HEAD"],capture_output=True,timeout=25)
    if p.returncode:raise Refused("P1C6_PARENT_NOT_ANCESTOR")
    changed=set(git("diff","--name-only",PARENT,"HEAD").splitlines())
    if changed!=EXPECTED:
        raise Refused("UNAUTHORIZED_STAGING_DELTA:"+repr(sorted(changed^EXPECTED)))
    originals=[
        "backend/app/main.py",
        "backend/app/database.py",
        "backend/app/dependencies.py",
        "backend/app/maintenance_admission.py",
        "backend/app/api/couples.py",
        "backend/app/api/auth.py",
        "backend/backup-local-persistent.ps1",
        "backend/migrations/env.py",
        "backend/migrations_mysql/env.py",
    ]
    if any(x in changed for x in originals):
        raise Refused("REAL_ORIGINAL_ENTRYPOINT_WAS_MODIFIED")
    for path in EXPECTED:
        if path.endswith(".py"):
            ast.parse((ROOT/path).read_text(encoding="utf-8"),filename=path)
    src=(ROOT/"backend/app/maintenance_admission.py").read_text(encoding="utf-8")
    if ('raise _unavailable()' not in src or
        'NO operational production coordinator' not in src):
        raise Refused("PRODUCTION_DEFAULT_DENY_NOT_PRESERVED")
    real_auth=(ROOT/"backend/app/dependencies.py").read_text(encoding="utf-8")
    real_db=(ROOT/"backend/app/database.py").read_text(encoding="utf-8")
    real_route=(ROOT/"backend/app/api/couples.py").read_text(encoding="utf-8")
    if (not all(x in real_auth for x in ("admitted_session(\"auth\")","select(AuthSession)","db.get(User"))
        or 'begin_session("api")' not in real_db
        or "@router.get(\"/me\"" not in real_route):
        raise Refused("SOURCE_PINNED_MAIN_AUTH_OR_API_CHANGED")
    adapter=(ROOT/"implementation/p1c7/orm_adapter.py").read_text(encoding="utf-8")
    for phrase in ("UNRECOGNIZED_SQLALCHEMY_COMPARISON",
                   "NO_GENERAL_EXECUTE","NO_REMOTE_TRANSACTION",
                   "active_couple","lookup_auth_session"):
        if phrase not in adapter:raise Refused("TYPED_REMOTE_ADAPTER_FAIL_OPEN")
    versions=git("ls-tree","-r","--name-only",MAIN,"--",
                 "backend/migrations/versions").splitlines()
    if len(versions)!=8 or any("0009" in p for p in versions):
        raise Refused("MAIN_MIGRATION_BASELINE_DRIFT")
    print("P1C7_BRANCH_DELTA=9/9 TEST_ONLY_ALLOWLIST")
    print("P1C7_ACTUAL_MAIN_API_AUTH_SOURCE_MODIFIED=FALSE")
    print("P1C7_ORIGINAL_DEFAULT_DENY=TRUE")
    print("P1C7_PRODUCTION_DBAPI_ROUTING_CHANGED=FALSE")
    print("P1C7_G01_LOCAL_SOURCE_REVIEWED=FALSE")
    print("P1C7_GENERIC_ORM_TRANSPORT=UNSUPPORTED")
    print("P1C7_MAIN_SHA_UNCHANGED=TRUE")
    print("P1C7_RELEASE_GATES_OPEN=9")
    print("P1C7_V1_0=NO-GO")

if __name__=="__main__":audit()
