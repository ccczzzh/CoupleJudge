"""P1C-9D evidence-source-only archive and production NO-GO audit."""
from __future__ import annotations

import ast
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
PARENT_SHA="2f65cf57739b165a6b6d4931c97b59ced8e64f2e"
MAIN_SHA="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
EXPECTED={
    ".github/workflows/p1c9d-isolated.yml",
    "implementation/p1c9d/README.md",
    "implementation/p1c9d/P1C9D_ACCEPTANCE.md",
    "implementation/p1c9d/P1C9D_RISK_REGISTER.md",
    "implementation/p1c9d/P1C9D_NEXT_STAGE_GATES.md",
    "implementation/p1c9d/audit.py",
}

class AuditDenied(RuntimeError):pass

def git(*args):
    p=subprocess.run(["git","-C",str(ROOT),*args],
                     capture_output=True,timeout=25,check=False)
    if p.returncode:
        raise AuditDenied("P1C9D_PINNED_GIT_AUDIT_FAILED")
    return p.stdout.decode("utf-8-sig").strip()

def require(path,markers):
    src=(ROOT/path).read_text(encoding="utf8")
    for mark in markers:
        if mark not in src:
            raise AuditDenied("P1C9D_ARCHIVAL_EVIDENCE_OR_DENY_MISSING:"
                              +path+":"+mark)

def audit():
    if git("rev-parse","refs/remotes/origin/main")!=MAIN_SHA:
        raise AuditDenied("P1C9D_PROTECTED_MAIN_CHANGED")
    if git("merge-base","HEAD",PARENT_SHA)!=PARENT_SHA:
        raise AuditDenied("P1C9D_NOT_DERIVED_FROM_ACCEPTED_P1C9C")
    changed=set(git("diff","--name-only",PARENT_SHA,"HEAD").splitlines())
    if changed!=EXPECTED:
        raise AuditDenied("P1C9D_NOT_DOCUMENTATION_ONLY_DELTA:"
                          +repr(sorted(changed^EXPECTED)))
    tracked=git("ls-tree","-r","--name-only",MAIN_SHA,
                "--","backend/migrations/versions").splitlines()
    if len(tracked)!=8 or any("0009" in x for x in tracked):
        raise AuditDenied("P1C9D_MAIN_MIGRATION_DRIFT")
    ast.parse((ROOT/"implementation/p1c9d/audit.py").read_text(
        encoding="utf8"),filename="implementation/p1c9d/audit.py")
    original=(ROOT/"backend/app/services/couple_linking.py").read_text(
        encoding="utf8")
    for part in ("def accept_couple_invite(","with session.begin_nested():",
                 "session.add(couple)","def _partner_roles("):
        if part not in original:
            raise AuditDenied("P1C9D_ORIGINAL_BUSINESS_SOURCE_DRIFT")

    require("implementation/p1c9d/P1C9D_ACCEPTANCE.md",(
        "44938210040","44938935223","44941444325",
        "2f65cf57739b165a6b6d4931c97b59ced8e64f2e",
        "136959314391","136959314655",
        "30/30 PASS","35 checks PASS",
        "38 checks PASS","37 checks PASS",
        "P1C9A_ISOLATED_ACCEPTANCE=PASS",
        "P1C9B_ISOLATED_ACCEPTANCE=PASS",
        "P1C9C_ISOLATED_ACCEPTANCE=PASS",
        "P1C9D_ARCHIVE=REQUIRES_FRESH_CI_ON_DOCUMENT_SHA",
        "P1C9_PRODUCTION_APPROVAL=DENIED",
        "P1C9_PR_MERGE=BLOCKED",
        "P1C9_RELEASE_GATES_OPEN=9",
        "P1C9_V1_0=NO-GO",
    ))
    require("implementation/p1c9d/P1C9D_RISK_REGISTER.md",(
        "C9-R01","C9-R02","C9-R03","C9-R04","C9-R05",
        "C9-R06","C9-R07","C9-R08","C9-R09","C9-R10",
        "C9-R11","C9-R12",
        "not a restatement or replacement",
        "P1C9_PRODUCTION_APPROVAL=DENIED",
        "P1C9_RELEASE_GATES_OPEN=9",
        "P1C9_V1_0=NO-GO",
    ))
    require("implementation/p1c9d/P1C9D_NEXT_STAGE_GATES.md",(
        "P1C-10A original Main accept-route adapter",
        "session.begin_nested()",
        "accept_couple_invite()",
        "No generic SQLAlchemy",
        "not approval to merge",
        "P1C9_PR_MERGE=BLOCKED",
        "P1C9_PRODUCTION_APPROVAL=DENIED",
        "P1C9_RELEASE_GATES_OPEN=9",
        "P1C9_V1_0=NO-GO",
    ))
    require("implementation/p1c9d/README.md",(
        "44941444325","not wired",
        "All 9 production release gates remain OPEN",
        "Keep the P1C-9D PR DRAFT and UNMERGED",
    ))
    require(".github/workflows/p1c9d-isolated.yml",(
        "windows-latest, ubuntu-latest",
        "implementation/p1c9c/test_accept_contract.py",
        "implementation/p1c9c/run_lab.py",
        "implementation/p1c9b/run_lab.py",
        "implementation/p1c9a/run_lab.py",
        "implementation/p1c8/run_lab.py",
        "implementation/p1c7/run_lab.py",
        "implementation/p1c6/run_lab.py",
        "implementation/p1c9d/audit.py",
        "persist-credentials: false",
    ))
    print("P1C9D_ONLY_SIX_NEW_ARCHIVAL_FILES=PASS")
    print("P1C9D_PINNED_P1C9C_SOURCE_UNMODIFIED=TRUE")
    print("P1C9D_ACCEPTANCE_EVIDENCE_AND_NO_GO_AUDITED=PASS")
    print("P1C9D_PROTECTED_MAIN_SHA_UNCHANGED=TRUE")
    print("P1C9D_G01_AND_0009_UNTOUCHED=TRUE")
    print("P1C9D_ORIGINAL_MAIN_ACCEPT_API_UNMODIFIED=TRUE")
    print("P1C9D_RELEASE_GATES_OPEN=9")
    print("P1C9D_V1_0=NO-GO")

if __name__=="__main__":
    audit()
