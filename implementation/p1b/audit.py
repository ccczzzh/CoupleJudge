"""P1B real Main integration source audit: staging-only, NO production access.

Original Main is protected. This branch contains an actual source patch in
three application entrypoints; it may not be merged while coordinator is
missing. G01 uncommitted tree is inaccessible from GitHub and unreviewed.
"""
from __future__ import annotations
from pathlib import Path
import subprocess

PIN = "527eb915b20258047a8a9d4bfec2f2ef3599db8d"
ROOT = Path(__file__).resolve().parents[2]
ALLOWED = {
    "backend/app/maintenance_admission.py",
    "backend/app/database.py",
    "backend/app/dependencies.py",
    "backend/app/main.py",
    "implementation/p1b/test_admission.py",
    "implementation/p1b/audit.py",
    "implementation/p1b/README.md",
    ".github/workflows/p1b-staging.yml",
}
ORIGINAL = {
    "backend/app/database.py": "78f270b07d3e45aa616aeab1d1771ee4f6def4fd",
    "backend/app/dependencies.py": "6cc5e8e88d775123de131ce6b627763729a6ff0e",
    "backend/app/main.py": "abb8f498700e862ca08ce3723af44380a9f2e981",
    "backend/migrations/env.py": "1af2bcd60f25571cb9d56c7f7e4c5015e1cc3cf5",
    "backend/backup-local-persistent.ps1": "9fe7064b10b4fa5da85769f3b7ea58abf62adb8a",
}
class Refused(RuntimeError): pass

def git(*args):
    x=subprocess.run(["git","-C",str(ROOT),*args],capture_output=True,
                     timeout=20,check=False)
    if x.returncode:raise Refused("P1B_PINNED_GIT_READ_FAILED")
    try:return x.stdout.decode("utf-8-sig").strip()
    except UnicodeDecodeError as exc:raise Refused("P1B_NON_UTF8_SOURCE") from exc

def audit():
    if git("rev-parse","refs/remotes/origin/main") != PIN:
        raise Refused("P1B_PROTECTED_MAIN_CHANGED")
    for p,blob in ORIGINAL.items():
        if git("rev-parse",PIN+":"+p)!=blob:
            raise Refused("P1B_PROTECTED_SOURCE_PIN_DRIFT:"+p)
    changed=git("diff","--name-only",PIN,"HEAD").splitlines()
    if not changed or not set(changed).issubset(ALLOWED):
        raise Refused("P1B_UNAUTHORISED_FILE_CHANGED")
    expected={"backend/app/main.py","backend/app/database.py",
              "backend/app/dependencies.py","backend/app/maintenance_admission.py"}
    if not expected.issubset(set(changed)):
        raise Refused("P1B_REQUIRED_ENTRYPOINT_NOT_PATCHED")
    migration_tree=git("ls-tree","-r","--name-only",PIN,"--",
                       "backend/migrations/versions").splitlines()
    if len(migration_tree)!=8 or any("0009" in p for p in migration_tree):
        raise Refused("P1B_MAIN_MIGRATION_BASELINE_DRIFT")
    code=(ROOT/"backend"/"app"/"maintenance_admission.py").read_text(encoding="utf-8")
    if ("def _acquire_from_coordinator" not in code
        or "raise _unavailable()" not in code
        or "os.environ" in code):
        raise Refused("P1B_DEFAULT_DENY_BROKER_REMOVED")
    return {
        "original_entrypoints_patched_in_isolated_branch":3,
        "default_deny_admission_module_added":True,
        "real_os_authenticated_broker_implemented":False,
        "production_interlock_deployed":False,
        "local_g01_uncommitted_reviewed":False,
        "main_modified":False,
        "migration_authorized":False,
        "release_enabled":False,
        "open_release_gates":9,
        "release":"NO-GO",
    }

if __name__=="__main__":
    status=audit()
    print("P1B_ORIGINAL_MAIN_ENTRYPOINT_PATCHES=3")
    print("P1B_ACTIVE_PRODUCTION_COORDINATOR=FALSE")
    print("P1B_DEFAULT_DENY=TRUE")
    print("P1B_MAIN_PROTECTED=UNCHANGED")
    print("P1B_G01_LOCAL_WORKTREE_REVIEWED=FALSE")
    print("P1B_RELEASE_GATES_OPEN=9")
    print("P1B_RELEASE=NO-GO")
