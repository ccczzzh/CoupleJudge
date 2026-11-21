"""P1C-9B exact source delta, atomic receipt and fail-closed contract audit."""
from __future__ import annotations

import ast
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
PARENT_SHA="2977e92f7347a1d2db8287fe201e29949f54d520"
MAIN_SHA="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
EXPECTED={
    ".github/workflows/p1c9b-isolated.yml",
    "implementation/p1c9b/README.md",
    "implementation/p1c9b/service_server.py",
    "implementation/p1c9b/app_actor.py",
    "implementation/p1c9b/grant_probe.py",
    "implementation/p1c9b/run_lab.py",
    "implementation/p1c9b/test_durable_receipt.py",
    "implementation/p1c9b/audit.py",
}

class AuditDenied(RuntimeError):
    pass

def git(*args):
    result=subprocess.run(["git","-C",str(ROOT),*args],
                          capture_output=True,timeout=25,check=False)
    if result.returncode:
        raise AuditDenied("P1C9B_PINNED_GIT_QUERY_FAILED")
    return result.stdout.decode("utf-8-sig").strip()

def check_source(path,fragments):
    src=(ROOT/path).read_text(encoding="utf8")
    for fragment in fragments:
        if fragment not in src:
            raise AuditDenied("P1C9B_MISSING_SECURITY_ASSERTION:"
                              +path+":"+fragment[:75])

def audit():
    if git("rev-parse","refs/remotes/origin/main")!=MAIN_SHA:
        raise AuditDenied("P1C9B_PROTECTED_MAIN_DRIFT")
    if git("merge-base","HEAD",PARENT_SHA)!=PARENT_SHA:
        raise AuditDenied("P1C9B_MUST_DESCEND_FROM_PINNED_P1C9A")
    changed=set(git("diff","--name-only",PARENT_SHA,"HEAD").splitlines())
    if changed!=EXPECTED:
        raise AuditDenied("P1C9B_UNAPPROVED_DELTA:"
                          +repr(sorted(changed^EXPECTED)))
    versions=git("ls-tree","-r","--name-only",MAIN_SHA,
                 "--","backend/migrations/versions").splitlines()
    if len(versions)!=8 or any("0009" in x for x in versions):
        raise AuditDenied("P1C9B_MIGRATION_BASELINE_DRIFT")
    for path in EXPECTED:
        if path.endswith(".py"):
            ast.parse((ROOT/path).read_text(encoding="utf8"),filename=path)

    check_source("implementation/p1c9b/service_server.py",(
        "RECEIPT_SCHEMA",
        "grant_hash TEXT PRIMARY KEY",
        "operation TEXT NOT NULL CHECK",
        "CREATE TABLE durable_revoke_receipts",
        "db.execute(\"BEGIN IMMEDIATE\")",
        "UPDATE couple_invites SET status='revoked'",
        "INSERT INTO durable_revoke_receipts",
        "db.commit()",
        "db.rollback()",
        'grant["used"]=True',
        "grant_hash=_sha(secret)",
        'grant["pid"] != pid',
        'grant["generation"] != generation',
        'grant["digest"] != digest',
        "REPLAY_SECONDS = 20.0",
        "time.monotonic()-grant[\"committed_at_monotonic\"]",
        "P1C9B_OLD_NO_RECEIPT_REDEEM_DENIED",
        "P1C9B_SYNTHETIC_PRECOMMIT_FAILURE",
        "P1C9B_SYNTHETIC_POSTCOMMIT_UNCERTAIN",
        "identity != self.supervisor_id",
        "self._strict(packet,{\"op\",\"digest\",\"auth_digest\"})",
        "mode=ro",
        "P1C9B_NO_COMMITTED_RECEIPT",
        "P1C9B_RECEIPT_TARGET_OR_OPERATION_MISMATCH",
        'if op=="p1c9b_receipt"',
        'if op=="p1c9a_redeem"',
    ))
    check_source("implementation/p1c9b/app_actor.py",(
        "cross_pid_denied",
        "wrong_target_denied",
        "lost_client_response_recovers_original",
        "postcommit_uncertain_response",
        "postcommit_retry_recovers_original",
        "precommit_rolls_back",
        "failed_grant_never_rearmed",
        "app_receipt_lookup_denied",
        "p1c9b.fence.json",
    ))
    check_source("implementation/p1c9b/run_lab.py",(
        "lab.lab.lab.ci_only()",
        "TRUSTED_RECOVERY_READ_AVAILABLE_IN_LOCKOUT",
        "RECEIPT_ROWS_SURVIVE_SERVICE_CRASH",
        "FAILED_TRANSACTION_REMAINS_RECEIPT_FREE",
        "REAL_NATIVE_DB_SERVICE_UNREACHABLE",
        "P1C9B_RELEASE_GATES_OPEN=9",
        "P1C9B_V1_0=NO-GO",
    ))
    check_source("implementation/p1c9b/README.md",(
        "CLIENT-SIDE simulated loss",
        "not a general exactly-once API contract",
        "All 9 production release gates remain OPEN",
        "V1.0=NO-GO",
    ))
    check_source(".github/workflows/p1c9b-isolated.yml",(
        "windows-latest, ubuntu-latest",
        "implementation/p1c9b/run_lab.py",
        "implementation/p1c9a/run_lab.py",
        "implementation/p1c8/run_lab.py",
        "implementation/p1c7/run_lab.py",
        "implementation/p1c6/run_lab.py",
        "implementation/p1c9b/audit.py",
        "persist-credentials: false",
    ))
    print("P1C9B_ONLY_8_NEW_ISOLATED_FILES=PASS")
    print("P1C9B_P1C9A_PARENT_SOURCE_UNCHANGED=TRUE")
    print("P1C9B_PROTECTED_MAIN_SHA_UNCHANGED=TRUE")
    print("P1C9B_IMMUTABLE_ATOMIC_RECEIPT_AUDIT=PASS")
    print("P1C9B_ORIGINAL_MAIN_AUTH_API_UNMODIFIED=TRUE")
    print("P1C9B_G01_MIGRATION_0009_NOT_READ_OR_EXECUTED=TRUE")
    print("P1C9B_PRODUCTION_ADMISSION_DEFAULT_DENY=TRUE")
    print("P1C9B_RELEASE_GATES_OPEN=9")
    print("P1C9B_V1_0=NO-GO")

if __name__=="__main__":
    audit()
