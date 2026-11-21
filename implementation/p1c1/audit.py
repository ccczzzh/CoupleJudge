"""P1C-1 read-only original-entrypoint patch boundary audit.

P1B-4 parent is pinned; P1C-1 changes ONLY original external execution
entrances and isolated validation. Neither Main nor G01 can be updated or
executed as part of this audit. All nine real release gates stay OPEN.
"""
from __future__ import annotations
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
MAIN="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
PARENT="e06d559745fd525f2ddb9391da81a47775d1086a"
PATCHED_ORIGINAL={
    "backend/backup-local-persistent.ps1",
    "backend/run-scheduled-backup.ps1",
    "backend/start-local-persistent.ps1",
    "backend/start-dev.ps1",
    "backend/migrations/env.py",
    "backend/migrations_mysql/env.py",
    "backend/scripts/init_local_db.py",
    "backend/scripts/baseline_existing_db.py",
    "backend/scripts/upgrade_step12.py",
    "backend/scripts/upgrade_step13.py",
    "backend/scripts/upgrade_step14.py",
    "backend/scripts/upgrade_step15.py",
    "backend/scripts/upgrade_step18.py",
    "backend/scripts/upgrade_step22_8.py",
    "backend/scripts/upgrade_step22_9_7.py",
    "backend/Dockerfile",
}
OTHER_ALLOWED={
    "backend/p1c_gate.py",
    "implementation/p1c1/test_original_entrypoints.py",
    "implementation/p1c1/audit.py",
    "implementation/p1c1/README.md",
    ".github/workflows/p1c1-isolated.yml",
}
ALL=PATCHED_ORIGINAL|OTHER_ALLOWED
class Refused(RuntimeError):pass

def git(*args):
    p=subprocess.run(["git","-C",str(ROOT),*args],
                     capture_output=True,timeout=25,check=False)
    if p.returncode:
        raise Refused("P1C1_PINNED_GIT_READ_FAILED")
    try:return p.stdout.decode("utf-8-sig").strip()
    except UnicodeDecodeError as exc:
        raise Refused("P1C1_NON_UTF8_SOURCE") from exc

def audit():
    if git("rev-parse","refs/remotes/origin/main")!=MAIN:
        raise Refused("P1C1_PROTECTED_MAIN_CHANGED")
    p=subprocess.run(["git","-C",str(ROOT),"merge-base","--is-ancestor",
                     PARENT,"HEAD"],capture_output=True,timeout=25,check=False)
    if p.returncode:
        raise Refused("P1C1_PARENT_NOT_ANCESTOR")
    delta=set(git("diff","--name-only",PARENT,"HEAD").splitlines())
    if delta!=ALL:
        raise Refused("P1C1_MISSING_OR_EXTRA_PATCHED_ENTRIES:"
                      +str(sorted(ALL.symmetric_difference(delta))))
    migrated=git("ls-tree","-r","--name-only",MAIN,"--",
                 "backend/migrations/versions").splitlines()
    if len(migrated)!=8 or any("0009" in x for x in migrated):
        raise Refused("P1C1_MAIN_MIGRATION_VERSIONS_CHANGED")
    original_app={
        "backend/app/main.py",
        "backend/app/database.py",
        "backend/app/dependencies.py",
        "backend/app/maintenance_admission.py",
    }
    if original_app.intersection(delta):
        raise Refused("P1C1_STAGE_MODIFIED_APP_MAIN")
    guard=(ROOT/"backend/p1c_gate.py").read_text(encoding="utf-8")
    if "raise EntrypointDenied(" not in guard or "os.environ" in guard:
        raise Refused("P1C1_DEFAULT_DENY_BROKEN")
    print("P1C1_ORIGINAL_ENTRYPOINTS_PATCHED="+str(len(PATCHED_ORIGINAL))+"/16")
    print("P1C1_VALIDATION_AND_GUARD_FILES="+str(len(OTHER_ALLOWED))+"/5")
    print("P1C1_MAIN=UNCHANGED")
    print("P1C1_G01_LOCAL_UNCOMMITTED_REVIEWED=FALSE")
    print("P1C1_MIGRATIONS_EXECUTED=FALSE")
    print("P1C1_ORIGINAL_EXTERNAL_ENTRYPOINTS_ALLOW=FALSE")
    print("P1C1_ALL_POSSIBLE_RAW_DBAPI_WRITERS_CONTROLLED=FALSE")
    print("P1C1_INTERLOCK_PRODUCTION_APPROVED=FALSE")
    print("P1C1_RELEASE_GATES_OPEN=9")
    print("P1C1_V1_0=NO-GO")
if __name__=="__main__":audit()
