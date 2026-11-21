"""P1C-9C exact-source, original-semantic, four-table and safety gate audit."""
from __future__ import annotations
import ast
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
PARENT_SHA="6f2c2cdfc8a4b32e3c53befadcabb91ac410fdfc"
MAIN_SHA="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
EXPECTED={
    ".github/workflows/p1c9c-isolated.yml",
    "implementation/p1c9c/README.md",
    "implementation/p1c9c/service_server.py",
    "implementation/p1c9c/app_actor.py",
    "implementation/p1c9c/grant_probe.py",
    "implementation/p1c9c/run_lab.py",
    "implementation/p1c9c/test_accept_contract.py",
    "implementation/p1c9c/audit.py",
}

class AuditDenied(RuntimeError):pass

def git(*args):
    p=subprocess.run(["git","-C",str(ROOT),*args],
                     capture_output=True,timeout=25,check=False)
    if p.returncode:
        raise AuditDenied("P1C9C_PINNED_GIT_BASELINE_REQUIRED")
    return p.stdout.decode("utf-8-sig").strip()

def required(path,fragments):
    data=(ROOT/path).read_text(encoding="utf8")
    for marker in fragments:
        if marker not in data:
            raise AuditDenied("P1C9C_SECURITY_OR_EVIDENCE_MARKER_MISSING:"+
                              path+":"+marker[:85])

def audit():
    if git("rev-parse","refs/remotes/origin/main")!=MAIN_SHA:
        raise AuditDenied("P1C9C_PROTECTED_MAIN_DRIFT")
    if git("merge-base","HEAD",PARENT_SHA)!=PARENT_SHA:
        raise AuditDenied("P1C9C_NOT_DESCENDED_FROM_ACCEPTED_P1C9B")
    changed=set(git("diff","--name-only",PARENT_SHA,"HEAD").splitlines())
    if changed!=EXPECTED:
        raise AuditDenied("P1C9C_UNAUTHORIZED_SOURCE_DELTA:"+
                          repr(sorted(changed^EXPECTED)))
    migration=git("ls-tree","-r","--name-only",MAIN_SHA,
                  "--","backend/migrations/versions").splitlines()
    if len(migration)!=8 or any("0009" in item for item in migration):
        raise AuditDenied("P1C9C_PINNED_MIGRATION_BASELINE_DRIFT")
    for file in EXPECTED:
        if file.endswith(".py"):
            ast.parse((ROOT/file).read_text(encoding="utf8"),filename=file)
    original=(ROOT/"backend/app/services/couple_linking.py").read_text(
        encoding="utf8")
    for marker in ("def accept_couple_invite(","with session.begin_nested():",
                   "claimed_invite.rowcount != 1",
                   "User.is_couple_linked == False",
                   "def _partner_roles(","session.add(couple)"):
        if marker not in original:
            raise AuditDenied("P1C9C_ORIGINAL_BUSINESS_SOURCE_CHANGED")

    required("implementation/p1c9c/service_server.py",(
        "class AtomicAcceptService(DurableRevokeService)",
        "self._upgrade_fixture(db)",
        "durable_accept_receipts",
        "grant_hash TEXT PRIMARY KEY",
        "invite_hash TEXT NOT NULL UNIQUE",
        "self._user_eligible(db,inviter)",
        "self._user_eligible(db,actor)",
        "self._roles(inviter,actor,sx_inviter,sx_acceptor)",
        'grant["pid"]!=pid',
        'grant["generation"]!=generation',
        'grant["op"]!=OP',
        'grant["used"]=True',
        'db.execute("BEGIN IMMEDIATE")',
        "UPDATE couple_invites SET status='accepted'",
        "UPDATE users SET is_couple_linked=1",
        "INSERT INTO couples ",
        "INSERT INTO durable_accept_receipts ",
        "db.commit()",
        "db.rollback()",
        "FAIL_AFTER_INVITE",
        "FAIL_AFTER_USER",
        "FAIL_AFTER_COUPLE",
        "P1C9C_CONCURRENT_USER_CLAIM",
        "P1C9C_CONCURRENT_INVITE_CLAIM",
        "P1C9C_ALREADY_IN_ACTIVE_COUPLE",
        "P1C9C_RECEIPT_BUSINESS_STATE_MISMATCH",
        "P1C9C_SUPERVISOR_ONLY_RECEIPT",
        "P1C9C_NO_TRUSTED_ACCEPT_GRANT",
        'if op=="p1c9c_accept"',
        'if op=="p1c9c_receipt"',
    ))
    required("implementation/p1c9c/app_actor.py",(
        "ThreadPoolExecutor(max_workers=2)",
        "three_full_rollbacks",
        "same_account_other_pid_denied",
        "racing_single_winner",
        "replay_same_couple",
        "female_male_role",
        "p1c9c.fence.json",
    ))
    required("implementation/p1c9c/run_lab.py",(
        "baseline.ci_only()",
        "ACTUAL_NATIVE_DB_SERVICE_UNREACHABLE",
        "THREE_PRECOMMIT_FAULTS_HAVE_NO_RECEIPT",
        "ALL_BUSINESS_ROWS_SURVIVE_RESTART",
        "TRUSTED_RECEIPTS_SURVIVE_CRASH",
        "NO_NEW_TRUSTED_ISSUANCE_IN_LOCKOUT",
        "P1C9C_RELEASE_GATES_OPEN=9",
        "P1C9C_V1_0=NO-GO",
    ))
    required("implementation/p1c9c/README.md",(
        "does **not** run the original",
        "not** wired",
        "All 9 production release gates remain OPEN",
        "CoupleJudge V1.0 NO-GO",
    ))
    required(".github/workflows/p1c9c-isolated.yml",(
        "windows-latest, ubuntu-latest",
        "implementation/p1c9c/run_lab.py",
        "implementation/p1c9c/test_accept_contract.py",
        "implementation/p1c9b/run_lab.py",
        "implementation/p1c9a/run_lab.py",
        "implementation/p1c8/run_lab.py",
        "implementation/p1c7/run_lab.py",
        "implementation/p1c6/run_lab.py",
        "implementation/p1c9c/audit.py",
        "persist-credentials: false",
    ))
    print("P1C9C_EXACTLY_8_NEW_ISOLATED_FILES=PASS")
    print("P1C9C_PINNED_P1C9B_PARENT_UNMODIFIED=TRUE")
    print("P1C9C_PROTECTED_MAIN_SHA_UNCHANGED=TRUE")
    print("P1C9C_FOUR_TABLE_TRANSACTION_SOURCE_AUDIT=PASS")
    print("P1C9C_ORIGINAL_MAIN_ACCEPT_ROUTE_UNMODIFIED=TRUE")
    print("P1C9C_G01_AND_MIGRATION_0009_UNTOUCHED=TRUE")
    print("P1C9C_PRODUCTION_DEFAULT_DENY_PRESERVED=TRUE")
    print("P1C9C_RELEASE_GATES_OPEN=9")
    print("P1C9C_V1_0=NO-GO")

if __name__=="__main__":
    audit()
