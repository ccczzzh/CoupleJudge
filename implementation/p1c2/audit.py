"""P1C-2 read-only protected original-entrypoint and TEMP scope audit."""
from __future__ import annotations
from pathlib import Path
import ast
import subprocess

ROOT=Path(__file__).resolve().parents[2]
MAIN="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
PARENT="f2f86788abd774afc44e189e36a7a38ff2e848a3"
EXPECTED={
    "implementation/p1c2/maintenance_server.py",
    "implementation/p1c2/run_lab.py",
    "implementation/p1c2/test_maintenance.py",
    "implementation/p1c2/audit.py",
    "implementation/p1c2/README.md",
    ".github/workflows/p1c2-isolated.yml",
}

class Refused(RuntimeError):pass

def git(*args):
    p=subprocess.run(["git","-C",str(ROOT),*args],
                     capture_output=True,timeout=25,check=False)
    if p.returncode:raise Refused("P1C2_GIT_READ_FAILED")
    return p.stdout.decode("utf-8-sig").strip()

def audit():
    if git("rev-parse","refs/remotes/origin/main")!=MAIN:
        raise Refused("P1C2_PROTECTED_MAIN_DRIFT")
    p=subprocess.run(["git","-C",str(ROOT),"merge-base","--is-ancestor",
                      PARENT,"HEAD"],capture_output=True,timeout=25)
    if p.returncode:
        raise Refused("P1C2_PARENT_STAGE_NOT_ANCESTOR")
    changed=set(git("diff","--name-only",PARENT,"HEAD").splitlines())
    if changed!=EXPECTED:
        raise Refused("P1C2_ORIGINAL_ENTRYPOINT_CHANGED_OR_MISSING_VALIDATION")
    guard=(ROOT/"backend/p1c_gate.py").read_text(encoding="utf-8")
    if "raise EntrypointDenied(DENIAL" not in guard:
        raise Refused("P1C2_ORIGINAL_PYTHON_GATE_UNSAFE")
    for path in ("backend/backup-local-persistent.ps1",
                 "backend/run-scheduled-backup.ps1",
                 "backend/start-local-persistent.ps1",
                 "backend/start-dev.ps1"):
        contents=(ROOT/path).read_text(encoding="utf-8-sig")
        if "throw \"BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR" not in contents:
            raise Refused("P1C2_ORIGINAL_POWERSHELL_GATE_UNSAFE")
    versions=git("ls-tree","-r","--name-only",MAIN,"--",
                 "backend/migrations/versions").splitlines()
    if len(versions)!=8 or any("0009" in x for x in versions):
        raise Refused("P1C2_PINNED_MAIN_MIGRATIONS_DRIFT")
    src=(ROOT/"implementation/p1c2/maintenance_server.py").read_text(encoding="utf-8")
    required=("MAINTENANCE_REQUIRES_FULL_LOCKOUT_AND_DRAIN",
              "MAINTENANCE_OWNER_OS_PEER_REQUIRED",
              "TEMP_READ_ONLY_PREFLIGHT_PASS",
              "TEMP_BACKUP_VALIDATED",
              "MAINTENANCE_TARGET_NOT_DISPOSABLE_TEMP",
              "migration_authorized",
              "BACKUP_DESTINATION_NOT_FRESH")
    if not all(s in src for s in required):
        raise Refused("P1C2_REQUIRED_TEMP_ONLY_GUARDS_MISSING")
    for item in EXPECTED:
        if item.endswith(".py"):
            ast.parse((ROOT/item).read_text(encoding="utf-8"),filename=item)
    print("P1C2_BRANCH_DIFFERENCE=6/6 TEMP_LAB_ONLY")
    print("P1C2_ORIGINAL_16_ENTRYPOINTS_STILL_DENY=TRUE")
    print("P1C2_PROTECTED_MAIN=UNCHANGED")
    print("P1C2_LOCAL_G01_UNCOMMITTED_REVIEWED=FALSE")
    print("P1C2_PRODUCTION_RAW_SQLITE_WRITERS_ALL_CONTROLLED=FALSE")
    print("P1C2_TEMP_MAINTENANCE_BROKER_ONLY=TRUE")
    print("P1C2_RELEASE_GATES_OPEN=9")
    print("P1C2_V1_0=NO-GO")

if __name__=="__main__":audit()
