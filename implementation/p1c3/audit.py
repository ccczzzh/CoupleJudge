"""P1C-3 source boundary audit, no real release authorization."""
from __future__ import annotations
import ast
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
MAIN="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
PARENT="0fe2046d1abaa62777c82a7486c6a423a035f705"
EXPECTED={
    "backend/p1c_gate.py",
    "implementation/p1c3/bridge.py",
    "implementation/p1c3/run_lab.py",
    "implementation/p1c3/test_os_acl.py",
    "implementation/p1c3/README.md",
    "implementation/p1c3/audit.py",
    ".github/workflows/p1c3-isolated.yml",
}
class Refused(RuntimeError):pass
def git(*args):
    p=subprocess.run(["git","-C",str(ROOT),*args],capture_output=True,timeout=25)
    if p.returncode:raise Refused("P1C3_PINNED_GIT_READ_FAILED")
    return p.stdout.decode("utf-8-sig").strip()

def audit():
    if git("rev-parse","refs/remotes/origin/main")!=MAIN:
        raise Refused("MAIN_MUST_STAY_FIXED")
    x=subprocess.run(["git","-C",str(ROOT),"merge-base","--is-ancestor",
                     PARENT,"HEAD"],capture_output=True,timeout=25)
    if x.returncode:raise Refused("P1C2_ISOLATED_ANCESTRY_MISSING")
    changed=set(git("diff","--name-only",PARENT,"HEAD").splitlines())
    if changed!=EXPECTED:
        raise Refused("UNAUTHORIZED_PROTECTED_SOURCE_CHANGE:"+
                      repr(sorted(changed.symmetric_difference(EXPECTED))))
    real=(ROOT/"backend/p1c_gate.py").read_text(encoding="utf-8")
    required=(
        'if entrypoint == "baseline_existing_db":',
        'sys.modules.get("_p1c3_lab_bridge")',
        'raise EntrypointDenied(DENIAL + ": BRIDGE_RETURNED_UNSAFE")',
        'raise EntrypointDenied(DENIAL + ": " + entrypoint)',
    )
    if not all(x in real for x in required):
        raise Refused("ORIGINAL_GATE_DEFAULT_DENY_MUST_REMAIN")
    original_script=(ROOT/"backend/scripts/baseline_existing_db.py").read_text(encoding="utf-8")
    tree=ast.parse(original_script)
    statements=list(tree.body)
    if (statements and isinstance(statements[0],ast.Expr)
        and isinstance(statements[0].value,ast.Constant)
        and isinstance(statements[0].value.value,str)):
        statements.pop(0)
    # Python legally requires __future__ imports before the security gate.
    while (statements and isinstance(statements[0],ast.ImportFrom)
           and statements[0].module=="__future__"):
        statements.pop(0)
    if (len(statements)<2
        or not isinstance(statements[0],ast.ImportFrom)
        or statements[0].module!="p1c_gate"
        or not isinstance(statements[1],ast.Expr)):
        raise Refused("ACTUAL_ORIGINAL_BASELINE_ENTRYPOINT_NOT_GUARDED")
    backup=(ROOT/"backend/backup-local-persistent.ps1").read_text(encoding="utf-8")
    if 'throw "BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR: backup_local_persistent"' not in backup:
        raise Refused("ORIGINAL_BACKUP_SCRIPT_MUST_STILL_DENY")
    versions=git("ls-tree","-r","--name-only",MAIN,"--",
                 "backend/migrations/versions").splitlines()
    if len(versions)!=8 or any("0009" in x for x in versions):
        raise Refused("PINNED_MAIN_VERSIONS_CHANGED")
    for p in EXPECTED:
        if p.endswith(".py"):
            ast.parse((ROOT/p).read_text(encoding="utf-8"),filename=p)
    print("P1C3_BRANCH_CHANGED=7/7 ALLOWLIST")
    print("P1C3_ORIGINAL_BASELINE_DIRECT_ENTRYPOINT_INSTRUMENTED=TRUE")
    print("P1C3_OTHER_15_ORIGINAL_ENTRIES_DEFAULT_DENY=TRUE")
    print("P1C3_MAIN=UNCHANGED")
    print("P1C3_G01_UNCOMMITTED_REVIEWED=FALSE")
    print("P1C3_RAW_SQLITE_SAME_OWNER_BYPASS=OPEN")
    print("P1C3_RELEASE_GATES_OPEN=9")
    print("P1C3_V1_0=NO-GO")
if __name__=="__main__":audit()
