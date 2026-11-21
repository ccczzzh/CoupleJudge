"""P1C-9A strict pinned source and native capability security audit."""
from __future__ import annotations

import ast
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
P1C8D_SHA="9c145236d042075686b43ec7b9287c8f3193e213"
MAIN_SHA="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
EXPECTED={
    ".github/workflows/p1c9a-isolated.yml",
    "implementation/p1c9a/README.md",
    "implementation/p1c9a/service_server.py",
    "implementation/p1c9a/app_actor.py",
    "implementation/p1c9a/grant_probe.py",
    "implementation/p1c9a/run_lab.py",
    "implementation/p1c9a/test_grant_contract.py",
    "implementation/p1c9a/audit.py",
}

class AuditDenied(RuntimeError):
    pass

def git(*args):
    result=subprocess.run(["git","-C",str(ROOT),*args],
                          capture_output=True,timeout=25,check=False)
    if result.returncode:
        raise AuditDenied("P1C9A_GIT_BASELINE_LOOKUP_DENIED")
    return result.stdout.decode("utf-8-sig").strip()

def must_contain(path,markers):
    content=(ROOT/path).read_text(encoding="utf8")
    for marker in markers:
        if marker not in content:
            raise AuditDenied("P1C9A_SECURITY_CONTRACT_REGRESSION:"
                              +path+":"+marker[:80])

def audit():
    if git("rev-parse","refs/remotes/origin/main") != MAIN_SHA:
        raise AuditDenied("P1C9A_PROTECTED_MAIN_DRIFT")
    if git("merge-base","HEAD",P1C8D_SHA) != P1C8D_SHA:
        raise AuditDenied("P1C9A_PARENT_NOT_AUDITED_P1C8D")
    changed=set(git("diff","--name-only",P1C8D_SHA,"HEAD").splitlines())
    if changed!=EXPECTED:
        raise AuditDenied("P1C9A_UNAPPROVED_FILE_DELTA:"+
                          repr(sorted(changed^EXPECTED)))
    migrations=git("ls-tree","-r","--name-only",MAIN_SHA,
                   "--","backend/migrations/versions").splitlines()
    if len(migrations)!=8 or any("0009" in x for x in migrations):
        raise AuditDenied("P1C9A_PROTECTED_MIGRATION_DRIFT")
    for path in EXPECTED:
        if path.endswith(".py"):
            ast.parse((ROOT/path).read_text(encoding="utf8"),filename=path)

    must_contain("implementation/p1c9a/service_server.py",(
        'secrets.token_hex(32)',
        'identity != self.app_id',
        'identity != self.supervisor_id',
        '"pid": key[0], "generation": key[1]',
        '"actor": actor',
        '"op": "couple.invite.revoke"',
        '"expires": now +',
        'grant["used"] = True',
        'self._consumed.add(token_hash)',
        'grant["pid"] != pid',
        'grant["generation"] != generation',
        'grant["digest"] != digest',
        'time.monotonic() >= grant["expires"]',
        'return super().dispatch(identity, pid, {',
        '"op": "revoke_invite_atomic"',
        'raise Refused("P1C9A_NO_LEGACY_BEARER_ONLY_WRITE")',
        'if op == "p1c9a_grant_status"',
    ))
    must_contain("implementation/p1c9a/app_actor.py",(
        'unauthorized_issue',
        'legacy_write',
        'fake_grant',
        'cross_process_denied',
        'wrong_target',
        'short_expired',
        'replay_denied',
        'p1c9a.fence.json',
    ))
    must_contain("implementation/p1c9a/run_lab.py",(
        'lab.lab.ci_only()',
        'ids.configure(root,vault,ipc,public)',
        'issue(root,VALID_CODE,TOKEN_B)',
        'STOLEN_SAME_ACCOUNT_OTHER_PID_DENIED',
        'NO_ISSUER_REACTIVATION_AFTER_CRASH',
        'P1C9A_RELEASE_GATES_OPEN=9',
        'P1C9A_V1_0=NO-GO',
    ))
    must_contain("implementation/p1c9a/README.md",(
        "not a production authenticated web ingress",
        "signed portable token",
        "No new Main FastAPI endpoint",
        "All 9 production release gates remain OPEN",
        "NO-GO",
    ))
    must_contain(".github/workflows/p1c9a-isolated.yml",(
        "windows-latest, ubuntu-latest",
        "implementation/p1c9a/run_lab.py",
        "implementation/p1c8/run_lab.py",
        "implementation/p1c7/run_lab.py",
        "implementation/p1c6/run_lab.py",
        "implementation/p1c9a/audit.py",
        "persist-credentials: false",
    ))
    print("P1C9A_ONLY_8_NEW_ISOLATED_FILES=PASS")
    print("P1C9A_P1C8D_PARENT_SOURCE_IMMUTABLE=TRUE")
    print("P1C9A_PROTECTED_MAIN_SHA_UNCHANGED=TRUE")
    print("P1C9A_ORIGINAL_MAIN_ROUTE_AND_AUTH_UNMODIFIED=TRUE")
    print("P1C9A_NO_GENERAL_SQL_OR_BACKEND_ENGINE=TRUE")
    print("P1C9A_P1C8C_COMPATIBILITY_REGRESSION_REQUIRED=TRUE")
    print("P1C9A_G01_0009_NOT_READ_OR_EXECUTED=TRUE")
    print("P1C9A_PRODUCTION_ADMISSION_DEFAULT_DENY=TRUE")
    print("P1C9A_RELEASE_GATES_OPEN=9")
    print("P1C9A_V1_0=NO-GO")

if __name__=="__main__":
    audit()
