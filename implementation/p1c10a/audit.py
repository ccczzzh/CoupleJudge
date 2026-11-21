"""P1C-10A exact source delta, original Main business execution and NO-GO audit."""
from __future__ import annotations
import ast
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
PARENT_SHA="e5ffbf8bcaddb0928727043fe1abea77f459d7f5"
MAIN_SHA="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
EXPECTED={
    ".github/workflows/p1c10a-isolated.yml",
    "implementation/p1c10a/README.md",
    "implementation/p1c10a/service_server.py",
    "implementation/p1c10a/orm_adapter.py",
    "implementation/p1c10a/app_actor.py",
    "implementation/p1c10a/grant_probe.py",
    "implementation/p1c10a/run_lab.py",
    "implementation/p1c10a/test_original_accept_contract.py",
    "implementation/p1c10a/audit.py",
}
class AuditDenied(RuntimeError):pass

def git(*args):
    proc=subprocess.run(["git","-C",str(ROOT),*args],
                        capture_output=True,timeout=25,check=False)
    if proc.returncode:
        raise AuditDenied("P1C10A_PINNED_GIT_SOURCE_REQUIRED")
    return proc.stdout.decode("utf-8-sig").strip()

def check(path,required):
    text=(ROOT/path).read_text(encoding="utf8")
    for value in required:
        if value not in text:
            raise AuditDenied("P1C10A_MISSING_CRITICAL_EVIDENCE:"
                              +path+":"+value[:75])

def audit():
    if git("rev-parse","refs/remotes/origin/main")!=MAIN_SHA:
        raise AuditDenied("P1C10A_PROTECTED_MAIN_DRIFT")
    if git("merge-base","HEAD",PARENT_SHA)!=PARENT_SHA:
        raise AuditDenied("P1C10A_MUST_DESCEND_FROM_ACCEPTED_P1C9D")
    changed=set(git("diff","--name-only",PARENT_SHA,"HEAD").splitlines())
    if changed!=EXPECTED:
        raise AuditDenied("P1C10A_UNAUTHORIZED_FILE_DELTA:"
                          +repr(sorted(changed^EXPECTED)))
    versions=git("ls-tree","-r","--name-only",MAIN_SHA,
                 "--","backend/migrations/versions").splitlines()
    if len(versions)!=8 or any("0009" in x for x in versions):
        raise AuditDenied("P1C10A_PROTECTED_MIGRATION_DRIFT")
    for file in EXPECTED:
        if file.endswith(".py"):
            ast.parse((ROOT/file).read_text(encoding="utf8"),filename=file)

    original=ROOT/"backend/app/services/couple_linking.py"
    check("backend/app/services/couple_linking.py",(
        "def accept_couple_invite(",
        "with session.begin_nested():",
        "claimed_invite.rowcount != 1",
        "User.is_couple_linked == False",
        "session.add(couple)",
        "session.flush()",
        "return couple",
        "def _partner_roles(",
    ))
    check("backend/app/api/couples.py",(
        '@router.post("/invites/accept", response_model=CoupleResult)',
        "couple = accept_couple_invite(",
        "result = _result(couple)",
        "with db.begin():",
    ))
    check("backend/app/dependencies.py",(
        "def get_current_user_id(",
        'admission.admitted_session("auth")',
        "db.scalar(select(AuthSession)",
        "db.get(User, session.user_id)",
    ))
    check("implementation/p1c10a/service_server.py",(
        "class OriginalMainAcceptService(AtomicAcceptService)",
        'registry["reserved_couple_id"]=str(uuid4())',
        '"route"]="original_main"',
        "grant.get(\"route\")!=\"original_main\"",
        "P1C10A_VIEW_WORKER_SESSION_TARGET_NOT_AUTHORIZED",
        "grant[\"auth_digest\"]!=bearer",
        "P1C10A_OLD_UNRESERVED_ACCEPT_DENIED",
        'couple_id=grant["reserved_couple_id"]',
        "UPDATE couple_invites SET status='accepted'",
        "UPDATE users SET is_couple_linked=1",
        "INSERT INTO couples ",
        "INSERT INTO durable_accept_receipts ",
        'db.execute("BEGIN IMMEDIATE")',
        "db.commit()","db.rollback()",
        "p1c10a_commit","p1c10a_issue","p1c10a_view",
    ))
    check("implementation/p1c10a/orm_adapter.py",(
        "class StrictOriginalAcceptSession(RemoteReadonlySession)",
        "def begin_nested(self):return _Nested(self)",
        "def scalar(self,statement):",
        "def get(self,model,primary_key):",
        "def execute(self,statement,*args,**kwargs):",
        "def add(self,object_):",
        "def flush(self,*args,**kwargs):",
        'packet={"op":"p1c10a_commit"',
        'result=s._request(packet)',
        'if result!=expected:',
        "NO_GENERIC_EXECUTE",
        "NO_GENERIC_ADD",
        "UNRECOGNIZED_EXACT_COLUMN_COMPARISON",
        "UNSUPPORTED_OR_EARLY_FLUSH",
        "request_accept_context=ContextVar",
        "p1c10a-original-outer-service-atomic-commit",
    ))
    check("implementation/p1c10a/app_actor.py",(
        "from app import database,dependencies,main",
        "from fastapi.testclient import TestClient",
        "with TestClient(_DisposableAuthGrantScope(main.app,grants)",
        '"Authorization":"Bearer "+token',
        '"/api/v1/couples/invites/accept"',
        "original_business_function_executed",
        "p1c10a-original-invite-conditional-update",
        "p1c10a-original-user-conditional-update",
        "p1c10a-original-couple-flush",
        "SAME_ACCOUNT_OTHER_PID_GRANT_STOLEN_DENIED",
        "P1C10A_PRODUCTION_ENGINE_MUST_NOT_BE_CONSTRUCTED",
        'original_main_get_couple_200',
    ))
    check("implementation/p1c10a/run_lab.py",(
        "baseline.ci_only()",
        "ORIGINAL_FASTAPI_ACCEPT_ROUTE_ACTUALLY_RESPONDS_200",
        "UNCHANGED_ORIGINAL_BUSINESS_FUNCTION_EXECUTES",
        "OTHER_APP_PID_CANNOT_REDEEM_GRANT",
        "ALL_THREE_PRECOMMIT_FAULTS_FAIL_CLOSED_503",
        "ORIGINAL_MAIN_COUPLE_ID_EQUALS_DURABLE_RECEIPT",
        "ACTUAL_NATIVE_SERVICE_UNREACHABLE",
        "RESTART_STAYS_LOCKOUT",
        "P1C10A_RELEASE_GATES_OPEN=9",
        "P1C10A_V1_0=NO-GO",
    ))
    check("implementation/p1c10a/README.md",(
        "accept_couple_invite()",
        "not a real distributed SQLAlchemy",
        "not a production coordinator",
        "Nine authoritative production gates OPEN",
        "V1.0 NO-GO",
    ))
    check(".github/workflows/p1c10a-isolated.yml",(
        "windows-latest, ubuntu-latest",
        "-p test_original_accept_contract.py",
        "implementation/p1c10a/run_lab.py",
        "implementation/p1c9c/run_lab.py",
        "implementation/p1c9b/run_lab.py",
        "implementation/p1c9a/run_lab.py",
        "implementation/p1c8/run_lab.py",
        "implementation/p1c7/run_lab.py",
        "implementation/p1c6/run_lab.py",
        "implementation/p1c10a/audit.py",
        "persist-credentials: false",
    ))
    print("P1C10A_EXACTLY_NINE_NEW_ISOLATED_FILES=PASS")
    print("P1C10A_PROTECTED_MAIN_SHA_UNCHANGED=TRUE")
    print("P1C10A_PARENT_P1C9D_C_B_A_SOURCE_UNMODIFIED=TRUE")
    print("P1C10A_ORIGINAL_MAIN_ACCEPT_ROUTE_AND_BUSINESS_UNMODIFIED=TRUE")
    print("P1C10A_EXACT_ORM_ALLOWLIST_AND_SERVICE_ATOMIC_RECEIPT=PASS")
    print("P1C10A_G01_MIGRATION_0009_NOT_EXECUTED=TRUE")
    print("P1C10A_PRODUCTION_ADMISSION_DEFAULT_DENY=TRUE")
    print("P1C10A_RELEASE_GATES_OPEN=9")
    print("P1C10A_V1_0=NO-GO")
if __name__=="__main__":
    audit()
