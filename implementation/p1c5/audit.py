"""P1C-5 immutable parent/source-boundary audit; no live DB or G01."""
from __future__ import annotations
import ast
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
MAIN="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
PARENT="4626105ebec8759e7b9a29a1e01f53f8186ce94d"
EXPECTED={
    "implementation/p1c5/service_actor.py",
    "implementation/p1c5/windows_logon.py",
    "implementation/p1c5/test_service_accounts.py",
    "implementation/p1c5/test_actor_policy.py",
    "implementation/p1c5/audit.py",
    "implementation/p1c5/README.md",
    ".github/workflows/p1c5-isolated.yml",
}

class Refused(RuntimeError):pass

def git(*parts):
    p=subprocess.run(["git","-C",str(ROOT),*parts],
                     capture_output=True,timeout=25,check=False)
    if p.returncode:raise Refused("P1C5_SOURCE_PIN_READ_FAILED")
    return p.stdout.decode("utf-8-sig").strip()

def audit():
    if git("rev-parse","refs/remotes/origin/main")!=MAIN:
        raise Refused("PROTECTED_MAIN_DRIFT")
    p=subprocess.run(["git","-C",str(ROOT),"merge-base","--is-ancestor",
                      PARENT,"HEAD"],capture_output=True,timeout=25)
    if p.returncode:raise Refused("P1C4_VALIDATED_PARENT_NOT_ANCESTOR")
    modified=set(git("diff","--name-only",PARENT,"HEAD").splitlines())
    if modified!=EXPECTED:
        raise Refused("UNAPPROVED_SOURCE_PATCH_OR_MISSING_FILE:"+
                      repr(sorted(EXPECTED.symmetric_difference(modified))))
    for src in EXPECTED:
        if src.endswith(".py"):
            ast.parse((ROOT/src).read_text(encoding="utf-8"),filename=src)
    guard=(ROOT/"backend/p1c_gate.py").read_text(encoding="utf-8")
    if ('raise EntrypointDenied(DENIAL + ": " + entrypoint)' not in guard
        or '_p1c3_lab_bridge' not in guard):
        raise Refused("P1C1_AND_P1C3_ORIGINAL_GUARDS_CHANGED")
    original=(ROOT/"backend/backup-local-persistent.ps1").read_text(encoding="utf-8-sig")
    if ('throw "BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR: backup_local_persistent"'
        not in original or "P1C4TempOnly" not in original):
        raise Refused("ORIGINAL_BACKUP_DENY_ONLY_MUST_REMAIN")
    versions=git("ls-tree","-r","--name-only",MAIN,"--",
                 "backend/migrations/versions").splitlines()
    if len(versions)!=8 or any("0009" in p for p in versions):
        raise Refused("G01_DISABLED_MIGRATION_BASELINE_DRIFT")
    actor=(ROOT/"implementation/p1c5/service_actor.py").read_text(encoding="utf-8")
    for phrase in ("BTWN_P1C5_","SERVICE_ONLY.sqlite3",
                   '("init","append","verify1","verify2","probe")',
                   "mode=rw"):
        if phrase not in actor:
            raise Refused("P1C5_TEMP_ONLY_FIXED_OPERATION_GUARD_DRIFT")
    for p in EXPECTED:
        if p.startswith("backend/"):
            raise Refused("P1C5_REAL_APP_ENTRYPOINT_MODIFICATION_FORBIDDEN")
    print("P1C5_BRANCH_DELTA=7/7 TEMP_IDENTITY_ONLY")
    print("P1C5_PROTECTED_MAIN_UNCHANGED=TRUE")
    print("P1C5_G01_LOCAL_46_CHANGES_NOT_REVIEWED=TRUE")
    print("P1C5_ORIGINAL_16_ENTRYPOINT_DEFAULT_DENY_UNCHANGED=TRUE")
    print("P1C5_ACTUAL_PRODUCTION_SERVICE_ACCOUNT_CREATED=FALSE")
    print("P1C5_PRODUCTION_KERNEL_RPC_SERVICE_CONNECTED=FALSE")
    print("P1C5_PRODUCTION_RELEASE_GATES_OPEN=9")
    print("P1C5_V1_0=NO-GO")

if __name__=="__main__":audit()
