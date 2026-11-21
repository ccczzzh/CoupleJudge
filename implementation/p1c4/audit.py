"""P1C-4 protected Main/G01 and exact original-PS + TEMP branch audit."""
from __future__ import annotations
import ast
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
MAIN="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
PARENT="6e49a0bd829754957fa88309d9aad2523b077c72"
EXPECTED={
    "backend/backup-local-persistent.ps1",
    "implementation/p1c4/ps_temp_actor.py",
    "implementation/p1c4/run_lab.py",
    "implementation/p1c4/test_independent_account.py",
    "implementation/p1c4/audit.py",
    "implementation/p1c4/README.md",
    ".github/workflows/p1c4-isolated.yml",
}
class Refused(RuntimeError):pass

def git(*args):
    result=subprocess.run(["git","-C",str(ROOT),*args],
                          capture_output=True,timeout=25,check=False)
    if result.returncode:
        raise Refused("P1C4_PROTECTED_GIT_READ_FAILED")
    return result.stdout.decode("utf-8-sig").strip()

def audit():
    if git("rev-parse","refs/remotes/origin/main")!=MAIN:
        raise Refused("MAIN_SHA_DRIFT")
    p=subprocess.run(["git","-C",str(ROOT),"merge-base","--is-ancestor",
                      PARENT,"HEAD"],capture_output=True,timeout=25)
    if p.returncode:raise Refused("P1C3_NOT_ANCESTOR")
    changed=set(git("diff","--name-only",PARENT,"HEAD").splitlines())
    if changed!=EXPECTED:
        raise Refused("P1C4_UNAUTHORIZED_SOURCE_CHANGE:"+
                      repr(sorted(changed.symmetric_difference(EXPECTED))))
    original=(ROOT/"backend/backup-local-persistent.ps1").read_text(encoding="utf-8-sig")
    markers=(
        "if ($P1C4TempOnly.IsPresent)",
        "P1C4_TEMP_EXPECTS_EXACTLY_ONE_MODE",
        "implementation/p1c4/ps_temp_actor.py",
        'throw "BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR: backup_local_persistent"',
        'if ($CheckOnly.IsPresent -eq $Backup.IsPresent)',
        '"E:\\Code\\Unity Hub\\Code\\CoupleJudge_local_archive"',
    )
    if not all(t in original for t in markers):
        raise Refused("P1C4_ORIGINAL_DEFAULT_DENY_OR_LEGACY_SOURCE_LOST")
    if original.index("if ($P1C4TempOnly.IsPresent)") >= original.index(
        'throw "BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR'):
        raise Refused("P1C4_BRIDGE_NOT_BEFORE_EXISTING_DENIAL")
    if original.index('throw "BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR')>= original.index(
        '"E:\\Code\\Unity Hub\\Code\\CoupleJudge_local_archive"'):
        raise Refused("P1C4_PERSISTENT_BACKUP_CODE_MOVED_BEFORE_DENIAL")
    if "exit 0" not in original.split('throw "BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR')[0]:
        raise Refused("P1C4_TEMP_TEST_MAY_FALL_THROUGH_TO_LEGACY_BACKUP")
    for x in ("backend/start-local-persistent.ps1",
              "backend/run-scheduled-backup.ps1",
              "backend/start-dev.ps1"):
        if "BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR" not in (
                ROOT/x).read_text(encoding="utf-8-sig"):
            raise Refused("P1C4_OTHER_ORIGINAL_STARTUP_NOT_PROTECTED")
    for x in EXPECTED:
        if x.endswith(".py"):
            ast.parse((ROOT/x).read_text(encoding="utf-8"),filename=x)
    versions=git("ls-tree","-r","--name-only",MAIN,"--",
                 "backend/migrations/versions").splitlines()
    if len(versions)!=8 or any("0009" in x for x in versions):
        raise Refused("PINNED_MAIN_MIGRATION_BASELINE_DRIFT")
    print("P1C4_BRANCH_DELTA=7/7 ALLOWLIST",flush=True)
    print("P1C4_ORIGINAL_BACKUP_DEFAULT_DENY=TRUE",flush=True)
    print("P1C4_ORIGINAL_BACKUP_TEST_DISPATCH_ONLY=TRUE",flush=True)
    print("P1C4_MAIN=UNCHANGED",flush=True)
    print("P1C4_LOCAL_G01_UNCOMMITTED_REVIEWED=FALSE",flush=True)
    print("P1C4_ORIGINAL_0009_EXECUTED=FALSE",flush=True)
    print("P1C4_SAME_USER_RAW_SQLITE_BYPASS=OPEN",flush=True)
    print("P1C4_PRODUCTION_GATES_OPEN=9",flush=True)
    print("P1C4_V1_0=NO-GO",flush=True)
if __name__=="__main__":audit()
