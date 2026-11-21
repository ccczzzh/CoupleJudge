"""P1C-8 auditable allowlist; refuse Main drift, migration or broad API edits."""
from __future__ import annotations

import ast
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
MAIN_SHA = "527eb915b20258047a8a9d4bfec2f2ef3599db8d"
P1C7_SHA = "70c7190bb35c8422737e32c9e86c1f4e857c98f1"
EXPECTED = {
    "implementation/p1c6/native_transport.py",
    ".github/workflows/p1c8-isolated.yml",
    "implementation/p1c8/README.md",
    "implementation/p1c8/audit.py",
    "implementation/p1c8/service_server.py",
    "implementation/p1c8/orm_adapter.py",
    "implementation/p1c8/app_actor.py",
    "implementation/p1c8/run_lab.py",
    "implementation/p1c8/test_write_contract.py",
    "implementation/p1c8/test_service_auth.py",
    "implementation/p1c8/P1C8D_ACCEPTANCE.md",
    "implementation/p1c8/P1C8D_RISK_REGISTER.md",
    "implementation/p1c8/P1C8D_NEXT_STAGE_GATES.md",
}


class AuditDenied(RuntimeError):
    pass


def git(*args):
    process = subprocess.run(
        ["git", "-C", str(ROOT), *args],
        capture_output=True, timeout=25, check=False)
    if process.returncode:
        raise AuditDenied("P1C8_PINNED_GIT_READ_DENIED")
    return process.stdout.decode("utf-8-sig").strip()


def audit():
    if git("rev-parse", "refs/remotes/origin/main") != MAIN_SHA:
        raise AuditDenied("P1C8_PROTECTED_MAIN_DRIFT")
    if git("merge-base", "HEAD", P1C7_SHA) != P1C7_SHA:
        raise AuditDenied("P1C8_PARENT_NOT_PINNED_P1C7")
    files = set(git("diff", "--name-only", P1C7_SHA, "HEAD").splitlines())
    if files != EXPECTED:
        raise AuditDenied(
            "P1C8_UNAPPROVED_DELTA:" + repr(sorted(files ^ EXPECTED)))
    versions = git(
        "ls-tree", "-r", "--name-only", MAIN_SHA, "--",
        "backend/migrations/versions").splitlines()
    if len(versions) != 8 or any("0009" in path for path in versions):
        raise AuditDenied("P1C8_MIGRATION_BASELINE_DRIFT")

    for path in EXPECTED:
        if path.endswith(".py"):
            ast.parse((ROOT / path).read_text(encoding="utf8"),
                      filename=path)
    # Exactly the prior Windows response-flush fix, plus a one-field
    # parser allowlist extension for the service-owned session digest.
    # No identity, ACL, packet size, role or service check may be removed.
    change = git("diff", "--unified=0", P1C7_SHA, "HEAD", "--",
                 "implementation/p1c6/native_transport.py")
    added = [line[1:].strip() for line in change.splitlines()
             if line.startswith("+") and not line.startswith("+++")]
    removed = [line[1:].strip() for line in change.splitlines()
               if line.startswith("-") and not line.startswith("---")]
    expected_removed = [
        'if (type(packet) is not dict or not set(packet).issubset({"op","role","sql","digest","user_id"})'
    ]
    expected_added = [
        'if (type(packet) is not dict or not set(packet).issubset({"op","role","sql","digest","user_id","auth_digest"})',
        "k.FlushFileBuffers.argtypes=(wintypes.HANDLE,)",
        "k.FlushFileBuffers.restype=wintypes.BOOL",
        "# Windows can discard unread bytes on DisconnectNamedPipe.",
        "# Flush the response before closing even for denied requests.",
        'if not k.FlushFileBuffers(handle):',
        'raise PeerError("WINDOWS_PIPE_RESPONSE_FLUSH_FAILED")',
    ]
    if removed != expected_removed or added != expected_added:
        raise AuditDenied("P1C8_UNAUTHORIZED_NATIVE_TRANSPORT_CHANGE")

    original_route = (ROOT / "backend/app/api/couples.py").read_text(
        encoding="utf8")
    original_service = (ROOT / "backend/app/services/couple_linking.py").read_text(
        encoding="utf8")
    original_auth = (ROOT / "backend/app/dependencies.py").read_text(
        encoding="utf8")
    default_deny = (ROOT / "backend/app/maintenance_admission.py").read_text(
        encoding="utf8")
    if ("""@router.post("/invites/revoke", status_code=204)""" not in original_route
            or "revoke_couple_invite(db," not in original_route
            or "def revoke_couple_invite(" not in original_service
            or 'with admission.admitted_session("auth"):' not in original_auth
            or "NO operational production coordinator" not in default_deny
            or "raise _unavailable()" not in default_deny):
        raise AuditDenied("P1C8_ORIGINAL_MAIN_CONTRACT_DRIFT")

    server = (ROOT / "implementation/p1c8/service_server.py").read_text(
        encoding="utf8")
    adapter = (ROOT / "implementation/p1c8/orm_adapter.py").read_text(
        encoding="utf8")
    for text in ("BEGIN IMMEDIATE", "db.rollback()", "db.commit()",
                 "P1C8_SYNTHETIC_PRECOMMIT_FAILURE",
                 "P1C8_OWNER_MISMATCH", "P1C8_ALREADY_FINISHED"):
        if text not in server:
            raise AuditDenied("P1C8_SERVICE_ATOMICITY_REGRESSION:" + text)
    for text in ("NO_GENERIC_EXECUTE", "NO_GENERIC_ADD",
                 "NO_DIRECT_COMMIT", "NO_REMOTE_SAVEPOINTS",
                 "revoke_invite_atomic", "P1C8_ONLY_PENDING_TO_REVOKED",
                 "request_auth_digest = ContextVar",
                 '"auth_digest": self._auth_digest'):
        if text not in adapter:
            raise AuditDenied("P1C8_ADAPTER_ALLOWLIST_REGRESSION:" + text)
    for text in ('INNER JOIN users AS u', 'a.revoked_at IS NULL',
                 'a.expires_at > ?', 'actor = _authenticated_actor(db, auth_digest)',
                 '{"op", "digest", "auth_digest"}', "BEGIN IMMEDIATE"):
        if text not in server:
            raise AuditDenied("P1C8C_SERVICE_AUTH_PROVENANCE_REGRESSION:" + text)
    if ('"user_id": self._staged["actor"]' in adapter
            or 'actor = _uuid(packet.get("user_id"))' in server):
        raise AuditDenied("P1C8C_UNTRUSTED_APP_USER_ID_REINTRODUCED")

    # Stage D archives a fixed evidence baseline rather than claiming
    # production-readiness from a synthetic CI run. All links and explicit
    # denial decisions are required on both operating systems.
    document_contract = {
        "P1C8D_ACCEPTANCE.md": (
            "44936492312",
            "85a50f92127b46c3eb3528fe667777fd64e291be",
            "136944129506", "136944129898",
            "10/10 PASS", "20/20 PASS", "22/22 PASS", "23/23 PASS",
            "19/19 PASS", "41/41 PASS",
            "P1C8_ISOLATED_ACCEPTANCE=PASS",
            "P1C8_PRODUCTION_APPROVAL=DENIED",
            "P1C8_PR8_MERGE=BLOCKED",
            "P1C8_RELEASE_GATES_OPEN=9",
            "P1C8_V1_0=NO-GO",
        ),
        "P1C8D_RISK_REGISTER.md": (
            "R-01", "R-02", "R-03", "R-04", "R-05", "R-06",
            "R-07", "R-08", "R-09", "R-10", "R-11",
            "unassigned", "bearer-equivalent", "NO-GO",
            "P1C8_RELEASE_GATES_OPEN=9",
        ),
        "P1C8D_NEXT_STAGE_GATES.md": (
            "proposed", "not authorize", "P1C8_PR8_MERGE=BLOCKED",
            "P1C8_PRODUCTION_APPROVAL=DENIED",
            "P1C8_RELEASE_GATES_OPEN=9",
            "P1C8_V1_0=NO-GO",
            "Official P1C-9 scope",
        ),
    }
    for filename, required in document_contract.items():
        report = (ROOT / "implementation/p1c8" / filename).read_text(
            encoding="utf8")
        for marker in required:
            if marker not in report:
                raise AuditDenied("P1C8D_EVIDENCE_OR_NO_GO_MISSING:"
                                  + filename + ":" + marker)

    print("P1C8D_THREE_SIGNOFF_DOCS_SOURCE_AUDITED=PASS")
    print("P1C8D_ISOLATED_DELTA=12_P1C8_FILES_1_STRICT_NATIVE_IPC_FIX")
    print("P1C8_PROTECTED_MAIN_SHA_UNCHANGED=TRUE")
    print("P1C8_ORIGINAL_ROUTE_AUTH_BUSINESS_SOURCE_MODIFIED=FALSE")
    print("P1C8_P1C7_SOURCE_MODIFIED=FALSE")
    print("P1C8_G01_0009_NOT_READ_OR_EXECUTED=TRUE")
    print("P1C8_GENERIC_REMOTE_SQL_OR_TRANSACTION=UNSUPPORTED")
    print("P1C8_PRODUCTION_ADMISSION_DEFAULT_DENY=TRUE")
    print("P1C8_RELEASE_GATES_OPEN=9")
    print("P1C8_V1_0=NO-GO")


if __name__ == "__main__":
    audit()
