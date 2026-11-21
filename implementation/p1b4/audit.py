"""P1B-4 protected-source and default-deny gate audit (read-only)."""
from __future__ import annotations
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
MAIN="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
PREV="35fafcf16656aff6bbb732b03793937cde882855"
EXPECTED={
    "implementation/p1b4/native_ipc.py",
    "implementation/p1b4/run_lab.py",
    "implementation/p1b4/test_native_peer.py",
    "implementation/p1b4/README.md",
    "implementation/p1b4/audit.py",
    ".github/workflows/p1b4-isolated.yml",
}
class Refused(RuntimeError):pass

def run_git(*args):
    proc=subprocess.run(["git","-C",str(ROOT),*args],capture_output=True,timeout=25)
    if proc.returncode:raise Refused("P1B4_GIT_READ_FAILED")
    return proc.stdout.decode("utf-8-sig").strip()

def audit():
    if run_git("rev-parse","refs/remotes/origin/main")!=MAIN:
        raise Refused("PROTECTED_MAIN_DRIFT")
    p=subprocess.run(["git","-C",str(ROOT),"merge-base","--is-ancestor",
                      PREV,"HEAD"],capture_output=True,timeout=25)
    if p.returncode:raise Refused("P1B3_ANCESTRY_NOT_PROVEN")
    changed=set(run_git("diff","--name-only",PREV,"HEAD").splitlines())
    if changed!=EXPECTED:
        raise Refused("UNAUTHORIZED_SOURCE_DELTA_OR_MISSING_FILE")
    orig=run_git("ls-tree","-r","--name-only",MAIN,"--",
                 "backend/migrations/versions").splitlines()
    if len(orig)!=8 or any("0009" in x for x in orig):
        raise Refused("PUBLIC_MIGRATION_BASELINE_CHANGED")
    default=(ROOT/"backend/app/maintenance_admission.py").read_text(encoding="utf-8")
    if ("raise _unavailable()" not in default
        or "def _acquire_from_coordinator" not in default
        or "os.environ" in default):
        raise Refused("DEFAULT_DENY_PRODUCTION_ENTRYPOINT_REMOVED")
    ipc=(ROOT/"implementation/p1b4/native_ipc.py").read_text(encoding="utf-8")
    anchors=("SO_PEERCRED","GetNamedPipeClientProcessId","peer_pid_native",
             "recv_bytes(MAX_MESSAGE)","KERNEL_PEER_NOT_IN_SUPERVISED_ROSTER",
             "UNAUTHORIZED_RPC_OPERATION","migration_authorized")
    if not all(x in ipc for x in anchors):
        raise Refused("OS_NATIVE_GUARD_ANCHOR_MISSING")
    print("P1B4_STAGING_BRANCH_DIFF=6/6 VALIDATION_AND_IPC_ONLY")
    print("P1B4_MAIN=UNCHANGED")
    print("P1B4_G01_LOCAL_SOURCE_RECHECKED=FALSE")
    print("P1B4_NATIVE_KERNEL_PEER_METHODS=WINDOWS_PIPE_AND_LINUX_PEERCRED")
    print("P1B4_ORIGINAL_BACKUP_OR_MIGRATION_EXECUTED=FALSE")
    print("P1B4_REAL_PRODUCTION_INTERLOCK_DEPLOYED=FALSE")
    print("P1B4_RELEASE_GATES_OPEN=9")
    print("P1B4_V1_0=NO-GO")
if __name__=="__main__":audit()
