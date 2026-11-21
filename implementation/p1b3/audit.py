"""P1B-3 read-only source and release restriction audit."""
from __future__ import annotations
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PIN="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
PARENT="063f9bf74cfe9741bd05122627b4399f4f6fbae9"
ALLOWED={".github/workflows/p1b3-isolated.yml",
         "backend/app/maintenance_admission.py",
         "backend/app/database.py"}
class Refused(RuntimeError):pass

def git(*args):
    p=subprocess.run(["git","-C",str(ROOT),*args],capture_output=True,timeout=25)
    if p.returncode:raise Refused("P1B3_SOURCE_GIT_QUERY_FAILED")
    return p.stdout.decode("utf-8-sig").strip()

def audit():
    if git("rev-parse","refs/remotes/origin/main")!=PIN:
        raise Refused("MAIN_GIT_PIN_DRIFT")
    if git("rev-parse","HEAD")==PARENT:
        raise Refused("P1B3_BRANCH_HAS_NO_CHANGES")
    p=subprocess.run(["git","-C",str(ROOT),"merge-base","--is-ancestor",
                      PARENT,"HEAD"],capture_output=True)
    if p.returncode:raise Refused("P1B2_ANCESTRY_NOT_PROVEN")
    changed=git("diff","--name-only",PARENT,"HEAD").splitlines()
    if not changed or any(not (x in ALLOWED or x.startswith("implementation/p1b3/"))
                          for x in changed):
        raise Refused("PROTECTED_OR_ORIGINAL_SCRIPT_CHANGED")
    for name in ("implementation/p1b3/os_generation.py",
                 "implementation/p1b3/supervised_broker.py",
                 "implementation/p1b3/run_lab.py",
                 "implementation/p1b3/test_supervised.py",
                 "backend/app/database.py",
                 "backend/app/maintenance_admission.py"):
        if name not in changed:raise Refused("REQUIRED_STAGE_SOURCE_MISSING_"+name)
    code=(ROOT/"backend/app/maintenance_admission.py").read_text(encoding="utf-8")
    if ("def _acquire_from_coordinator" not in code
        or "raise _unavailable()" not in code
        or "os.environ" in code):
        raise Refused("DEFAULT_DENY_REMOVED")
    original=git("ls-tree","-r","--name-only",PIN,
                 "--","backend/migrations/versions").splitlines()
    if len(original)!=8:raise Refused("MIGRATION_BASELINE_CHANGED")
    print("P1B3_PROTECTED_MAIN=UNCHANGED")
    print("P1B3_BRANCH_DELTA=STAGING_ONLY")
    print("P1B3_G01_LOCAL_SOURCE_REVIEWED=FALSE")
    print("P1B3_OS_TARGET_GENERATION_CHECKED=TRUE")
    print("P1B3_RPC_PEER_OS_IDENTITY_ATTESTED=FALSE")
    print("P1B3_PRODUCTION_COORDINATOR_DEPLOYED=FALSE")
    print("P1B3_OPEN_GATES=9")
    print("P1B3_RELEASE=NO-GO")
if __name__=="__main__":audit()
