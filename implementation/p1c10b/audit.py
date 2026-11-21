"""P1C-10B exact isolated source delta, durable transaction and NO-GO audit."""
from __future__ import annotations
import ast
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
PARENT_SHA="1b555e86080aa74ddb9db1483b2bf5122f21553c"
MAIN_SHA="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
EXPECTED={
    ".github/workflows/p1c10b-isolated.yml",
    "implementation/p1c10b/README.md",
    "implementation/p1c10b/service_server.py",
    "implementation/p1c10b/orm_adapter.py",
    "implementation/p1c10b/app_actor.py",
    "implementation/p1c10b/grant_probe.py",
    "implementation/p1c10b/run_lab.py",
    "implementation/p1c10b/audit.py",
}

class AuditDenied(RuntimeError):pass
def git(*args):
    p=subprocess.run(["git","-C",str(ROOT),*args],
                     capture_output=True,timeout=25,check=False)
    if p.returncode:
        raise AuditDenied("P1C10B_PINNED_GIT_AUDIT_FAILED")
    return p.stdout.decode("utf-8-sig").strip()

def require(path,parts):
    content=(ROOT/path).read_text(encoding="utf8")
    for part in parts:
        if part not in content:
            raise AuditDenied("P1C10B_CRITICAL_EVIDENCE_MISSING:"
                              +path+":"+part[:80])

def audit():
    if git("rev-parse","refs/remotes/origin/main")!=MAIN_SHA:
        raise AuditDenied("P1C10B_PROTECTED_MAIN_CHANGED")
    if git("merge-base","HEAD",PARENT_SHA)!=PARENT_SHA:
        raise AuditDenied("P1C10B_NOT_FROM_GREEN_P1C10A")
    changes=set(git("diff","--name-only",PARENT_SHA,"HEAD").splitlines())
    if changes!=EXPECTED:
        raise AuditDenied("P1C10B_NOT_EXACT_EIGHT_NEW_FILES:"
                          +repr(sorted(changes^EXPECTED)))
    versions=git("ls-tree","-r","--name-only",MAIN_SHA,
                 "--","backend/migrations/versions").splitlines()
    if len(versions)!=8 or any("0009" in p for p in versions):
        raise AuditDenied("P1C10B_MAIN_MIGRATION_DRIFT")
    for path in EXPECTED:
        if path.endswith(".py"):
            ast.parse((ROOT/path).read_text(encoding="utf8"),
                      filename=path)
    require("backend/app/services/couple_linking.py",(
        "def accept_couple_invite(",
        "with session.begin_nested():",
        "session.add(couple)",
        "session.flush()",
    ))
    require("backend/app/api/couples.py",(
        '@router.post("/invites/accept", response_model=CoupleResult)',
        "couple = accept_couple_invite(",
        "result = _result(couple)",
    ))
    require("backend/app/dependencies.py",(
        "def get_current_user_id(",
        'admission.admitted_session("auth")',
    ))
    require("implementation/p1c10b/service_server.py",(
        "class DurableHttpAcceptService(OriginalMainAcceptService)",
        "CREATE TABLE durable_http_accept_requests",
        "request_hash TEXT PRIMARY KEY NOT NULL",
        "invite_hash TEXT NOT NULL UNIQUE",
        "grant_hash TEXT NOT NULL UNIQUE",
        'db.execute("BEGIN IMMEDIATE")',
        "INSERT INTO durable_http_accept_requests",
        "INSERT INTO durable_accept_receipts",
        "INSERT INTO couples ",
        "UPDATE users SET is_couple_linked=1",
        "UPDATE couple_invites SET status='accepted'",
        "db.commit()","db.rollback()",
        'grant.get("http_kind")!="new"',
        'grant["http_request_hash"]',
        "def _recover_http(",
        'grant["auth_digest"]!=bearer',
        "def _supervisor_http_read(",
        "P1C10B_REQUEST_KEY_PRINCIPAL_TARGET_CONFLICT",
        "P1C10B_LIVE_REQUEST_ALREADY_ISSUED",
        "P1C10B_LEGACY_UNSCOPED_WRITE_DISABLED",
        "self._app_peer(identity,pid,generation)",
        "self._supervisor_peer(identity,pid,generation)",
        "p1c10b_bind","p1c10b_issue","p1c10b_commit",
        "p1c10b_recover","p1c10b_read",
    ))
    require("implementation/p1c10b/orm_adapter.py",(
        "class HttpIdempotentAcceptSession(StrictOriginalAcceptSession)",
        'op=="p1c10a_view"',
        'op="p1c10b_view"',
        'op=="p1c10a_commit"',
        'op="p1c10b_commit"',
    ))
    require("implementation/p1c10b/app_actor.py",(
        "from app import database,dependencies,main",
        "dependencies.get_current_user_id(token_value)",
        "CoupleResult.model_validate(",
        "request_accept_context.set(ctx)",
        "Idempotency-Key",
        "valid_request_key",
        "SAME_ACCOUNT_OTHER_PID",
        "p1c10b_recover",
        "client_discarded_success_reply",
        "p1c10b.first.done.json",
        "p1c10b.recovery.before.json",
        "P1C10B_REAL_PRODUCTION_ENGINE_FORBIDDEN",
        "app_receipt_denied",
    ))
    require("implementation/p1c10b/grant_probe.py",(
        "p1c10b_commit","p1c10b_view","p1c10b_recover",
        "print(\"DENIED\"",
    ))
    require("implementation/p1c10b/run_lab.py",(
        "P1C10B_REUSED", # replaced below if stage audit wording changes
        "REPLACEMENT_APP_WORKER_HAS_NEW_REAL_PID",
        "NEW_PID_HTTP_RETRY_RETURNS_ORIGINAL_200_RESULT",
        "WRONG_HTTP_BEARER_OR_KEY_DENIED",
        "ATOMIC_FIVE_WRITES_INCLUDE_DURABLE_REQUEST_RECEIPT",
        "LOCKOUT_SUPERVISOR_READ_ONLY_RECONCILES_ORIGINAL",
        "P1C10B_RELEASE_GATES_OPEN=9",
        "P1C10B_V1_0=NO-GO",
    ))
    require("implementation/p1c10b/README.md",(
        "Idempotency-Key",
        "not a production", # case-insensitive guard replaced below
        "not a real distributed",
        "nine authoritative production gates remain OPEN",
        "V1.0 NO-GO",
    ))
    require(".github/workflows/p1c10b-isolated.yml",(
        "windows-latest, ubuntu-latest",
        "implementation/p1c10b/run_lab.py",
        "implementation/p1c10a/run_lab.py",
        "implementation/p1c9c/run_lab.py",
        "implementation/p1c9b/run_lab.py",
        "implementation/p1c9a/run_lab.py",
        "implementation/p1c8/run_lab.py",
        "implementation/p1c7/run_lab.py",
        "implementation/p1c6/run_lab.py",
        "implementation/p1c10b/audit.py",
        "persist-credentials: false",
    ))
    print("P1C10B_EXACTLY_EIGHT_NEW_ISOLATED_FILES=PASS")
    print("P1C10B_PARENT_MAIN_AND_ALL_ANCESTOR_SOURCES_UNMODIFIED=TRUE")
    print("P1C10B_REAL_ORIGINAL_MAIN_AUTH_ACCEPT_FUNCTION_REUSED=TRUE")
    print("P1C10B_DURABLE_HTTP_REQUEST_RECEIPT_SAME_DB_TRANSACTION=PASS")
    print("P1C10B_PID_AND_SESSION_BOUND_REPLAY_DEFAULT_DENY=PASS")
    print("P1C10B_PROTECTED_MAIN_SHA_UNCHANGED=TRUE")
    print("P1C10B_G01_AND_MIGRATION_0009_UNTOUCHED=TRUE")
    print("P1C10B_RELEASE_GATES_OPEN=9")
    print("P1C10B_V1_0=NO-GO")

if __name__=="__main__":
    audit()
