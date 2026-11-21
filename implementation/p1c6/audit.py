"""P1C-6 protected Main, parent commit, no production source changes audit."""
from __future__ import annotations
import ast
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
MAIN="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
PARENT="43699d2c14f40c3775bd0194377b5f9ff4770867"
EXPECTED={
    "implementation/p1c6/native_transport.py",
    "implementation/p1c6/service_server.py",
    "implementation/p1c6/service_client.py",
    "implementation/p1c6/windows_process.py",
    "implementation/p1c6/run_lab.py",
    "implementation/p1c6/test_policy.py",
    "implementation/p1c6/audit.py",
    "implementation/p1c6/README.md",
    ".github/workflows/p1c6-isolated.yml",
}
class Refused(RuntimeError):pass

def git(*args):
    p=subprocess.run(["git","-C",str(ROOT),*args],
                     capture_output=True,timeout=25,check=False)
    if p.returncode:raise Refused("GIT_READ_FAILED")
    return p.stdout.decode("utf-8-sig").strip()

def audit():
    if git("rev-parse","refs/remotes/origin/main")!=MAIN:
        raise Refused("PROTECTED_MAIN_SHA_DRIFT")
    p=subprocess.run(["git","-C",str(ROOT),"merge-base","--is-ancestor",
                      PARENT,"HEAD"],capture_output=True,timeout=25)
    if p.returncode:raise Refused("P1C5_ANCESTRY_MISSING")
    changed=set(git("diff","--name-only",PARENT,"HEAD").splitlines())
    if changed!=EXPECTED:
        raise Refused("UNAUTHORIZED_P1C6_DELTA:"+
                      repr(sorted(changed.symmetric_difference(EXPECTED))))
    for path in EXPECTED:
        if path.endswith(".py"):
            ast.parse((ROOT/path).read_text(encoding="utf-8"),filename=path)
    originals=[
        "backend/backup-local-persistent.ps1",
        "backend/run-scheduled-backup.ps1",
        "backend/start-local-persistent.ps1",
        "backend/start-dev.ps1",
        "backend/p1c_gate.py",
        "backend/Dockerfile",
        "backend/migrations/env.py",
        "backend/migrations_mysql/env.py",
    ]
    if any(p in changed for p in originals):
        raise Refused("PRODUCTION_ORIGINAL_EXECUTION_ENTRY_MODIFIED")
    backup=(ROOT/originals[0]).read_text(encoding="utf-8")
    if 'throw "BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR' not in backup:
        raise Refused("ORIGINAL_BACKUP_DEFAULT_DENY_REMOVED")
    if "raise EntrypointDenied(" not in (ROOT/"backend/p1c_gate.py").read_text(encoding="utf-8"):
        raise Refused("PYTHON_PRODUCTION_ORIGINAL_GATE_REMOVED")
    versions=git("ls-tree","-r","--name-only",MAIN,"--",
                 "backend/migrations/versions").splitlines()
    if len(versions)!=8 or any("0009" in x for x in versions):
        raise Refused("PUBLIC_MIGRATION_BASELINE_CHANGED")
    code=(ROOT/"implementation/p1c6/service_server.py").read_text(encoding="utf-8")
    for anchor in ("APP_DB_OPERATION_FENCED",
                   "UNKNOWN_OPERATION_NO_ARBITRARY_SQL",
                   "SUPERVISOR_MUST_NOT_BYPASS_APP_DB_ROLE",
                   'self.mode="LOCKOUT"',
                   "migration_authorized"):
        if anchor not in code:
            raise Refused("SERVICE_ISOLATED_FAIL_CLOSED_ANCHOR_MISSING")
    pipe=(ROOT/"implementation/p1c6/native_transport.py").read_text(encoding="utf-8")
    for anchor in ("SO_PEERCRED","GetNamedPipeClientProcessId",
                   "ImpersonateNamedPipeClient","GetTokenInformation",
                   "ConvertStringSecurityDescriptorToSecurityDescriptorW",
                   "MAX_FRAME=4096"):
        if anchor not in pipe:
            raise Refused("KERNEL_OS_PEER_IDENTITY_ANCHOR_MISSING")
    print("P1C6_STAGE_SOURCE_DELTA=9/9 VALIDATION_ONLY")
    print("P1C6_MAIN_UNCHANGED=TRUE")
    print("P1C6_G01_LOCAL_46_FILES_REVIEWED=FALSE")
    print("P1C6_ORIGINAL_EXTERNAL_ENTRYPOINTS_DEFAULT_DENY=TRUE")
    print("P1C6_REAL_MAIN_API_DATABASE_ROUTING_UPDATED=FALSE")
    print("P1C6_PRODUCTION_SQLITE_SERVICE_DEPLOYED=FALSE")
    print("P1C6_RELEASE_GATES_OPEN=9")
    print("P1C6_V1_0=NO-GO")

if __name__=="__main__":audit()
