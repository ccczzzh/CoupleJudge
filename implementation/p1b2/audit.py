"""P1B-2 read-only integration branch source boundary audit."""
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
MAIN="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
PREV="38e8f525d10e419c97122089573bfe9395333cac"
ALLOWED={
    "backend/app/maintenance_admission.py",
    "backend/app/database.py",
    "implementation/p1b/test_admission.py",
    "implementation/p1b2/README.md",
    "implementation/p1b2/lab_coordinator.py",
    "implementation/p1b2/run_lab.py",
    "implementation/p1b2/test_broker.py",
    "implementation/p1b2/audit.py",
    ".github/workflows/p1b2-isolated.yml",
}
class Refused(RuntimeError):pass
def git(*cmd):
    p=subprocess.run(["git","-C",str(ROOT),*cmd],capture_output=True,
                     timeout=20,check=False)
    if p.returncode:raise Refused("P1B2_GIT_PIN_QUERY_REFUSED")
    return p.stdout.decode("utf-8-sig").strip()

def main():
    if git("rev-parse","refs/remotes/origin/main")!=MAIN:
        raise Refused("PROTECTED_MAIN_DRIFT")
    if git("merge-base","--is-ancestor",PREV,"HEAD")!="":
        # merge-base --is-ancestor emits no stdout on success.
        raise Refused("UNEXPECTED_MERGE_BASE_OUTPUT")
    changed=git("diff","--name-only",PREV,"HEAD").splitlines()
    if not changed or not set(changed).issubset(ALLOWED):
        raise Refused("UNAUTHORIZED_BRANCH_SOURCE_DELTA")
    required={"backend/app/maintenance_admission.py","backend/app/database.py",
              "implementation/p1b2/lab_coordinator.py",
              "implementation/p1b2/run_lab.py"}
    if not required.issubset(set(changed)):
        raise Refused("REQUIRED_APP_INTEGRATION_MISSING")
    if any(x.startswith("backend/migrations/") or
           x.startswith("backend/backup") for x in changed):
        raise Refused("MIGRATION_OR_PRODUCTION_BACKUP_CHANGED")
    src=(ROOT/"backend"/"app"/"maintenance_admission.py").read_text(encoding="utf-8")
    if "def _acquire_from_coordinator" not in src or "raise _unavailable()" not in src:
        raise Refused("DEFAULT_DENY_NOT_PRESERVED")
    if "os.environ" in src:
        raise Refused("ENV_OVERRIDE_MUST_NOT_EXIST")
    original=git("ls-tree","-r","--name-only",MAIN,"--",
                 "backend/migrations/versions").splitlines()
    if len(original)!=8:raise Refused("MIGRATION_BASELINE_DRIFT")
    print("P1B2_MAIN_PROTECTED=UNCHANGED")
    print("P1B2_P1B1_STAGING_ANCESTRY=TRUE")
    print("P1B2_PRODUCTION_COORDINATOR_INSTALLED=FALSE")
    print("P1B2_G01_LOCAL_CHANGES_REVIEWED=FALSE")
    print("P1B2_NINE_RELEASE_GATES=OPEN")
    print("P1B2_RELEASE=NO-GO")
if __name__=="__main__":main()
