"""P1C-8 two-scenario REAL OS-account test: clean FENCE and power-like crash.

Only runs under ephemeral GitHub-hosted Linux/Windows CI as P1C-6 requires.
No Main/G01/0009 reads or writes, no production DB or server deployment.
"""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# Pin the import name "run_lab" to P1C-6's native OS-account helper.
# P1C-7 imports from that exact module. Without preloading, Python would
# recursively import this P1C-8 script as "run_lab" and fail before CI begins.
P1C6 = ROOT / "implementation" / "p1c6"
sys.path.insert(0, str(P1C6))
import run_lab as p1c6_ci_support

if Path(p1c6_ci_support.__file__).resolve() != (P1C6 / "run_lab.py").resolve():
    raise RuntimeError("P1C8_WRONG_NATIVE_TEST_HELPER")
P1C7 = ROOT / "implementation" / "p1c7"
spec = importlib.util.spec_from_file_location("p1c7_ci_support", P1C7 / "run_lab.py")
if spec is None or spec.loader is None:
    raise RuntimeError("P1C8_MISSING_PINNED_P1C7_CI_SUPPORT")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

from native_transport import request, endpoint_for  # P1C-6 native transport


def stage(root, ids):
    lab.setup_source(root, ids)
    shutil.copyfile(root / "service_server.py", root / "p1c7_base_server.py")
    shutil.copyfile(root / "orm_adapter.py", root / "p1c7_orm_adapter.py")
    for filename in ("service_server.py", "orm_adapter.py", "app_actor.py"):
        shutil.copyfile(HERE / filename, root / filename)
        if sys.platform != "win32":
            os.chmod(root / filename, 0o644)
    if sys.platform != "win32":
        os.chmod(root / "p1c7_base_server.py", 0o644)
        os.chmod(root / "p1c7_orm_adapter.py", 0o644)


def scenario(ids, crash):
    context, root, vault, ipc, public = lab.make_fixture()
    service = None
    actor = None
    checks = 0

    def yes(label, condition):
        nonlocal checks
        if condition is not True:
            raise RuntimeError("P1C8_TEST_FAILED_" + label)
        checks += 1
        print("P1C8_" + ("CRASH_" if crash else "FENCE_") +
              label + "=PASS", flush=True)

    try:
        stage(root, ids)
        ids.configure(root, vault, ipc, public)
        service = ids.start_service(root)
        initial = lab.wait_ready(service, root)
        yes("SEPARATE_OS_SERVICE_ACTIVE",
            initial["mode"] == "OPEN"
            and initial["test_invite_counts"] == {"pending": 3, "revoked": 0})
        yes("NO_PRODUCTION_MIGRATION",
            initial["approved"] is False
            and initial["migration_authorized"] is False)

        actor = lab.start_actor(ids, root)
        try:
            before = lab.wait_file(root, "p1c8.before.json", actor)
        except Exception as exc:
            diagnosis = root / "signals" / "p1c8.error.txt"
            details = (diagnosis.read_text(encoding="utf8")[:2400]
                       if diagnosis.is_file() else "NO_ACTOR_EXCEPTION_MARKER")
            raise RuntimeError("P1C8_ISOLATED_APP_CHILD_DIAGNOSTIC: " +
                               details) from exc
        yes("ORIGINAL_FASTAPI_BUSINESS_WRITE_204",
            before["original_main_revoke"] == 204)
        yes("ORIGINAL_AUTH_OWNER_403",
            before["non_owner"] == 403)
        yes("AUTHENTICATION_401",
            before["anonymous"] == before["unknown_token"] == 401)
        yes("EXPIRED_AND_REVOKED_SESSIONS_DENIED",
            before["expired_session"] == before["revoked_session"] == 401)
        yes("SERVICE_REJECTS_APP_USER_ID_SPOOFING",
            before["service_auth_rejects_9_spoofs"] is True)
        yes("ORIGINAL_API_CONCURRENT_SINGLE_WINNER",
            before["concurrent_single_commit"] is True)
        yes("REPLAY_REJECTED_400",
            before["duplicate"] == 400)
        yes("INJECTED_ERROR_503_ROLLBACK",
            before["precommit_failure"] == 503
            and before["rollback_pending"] is True)
        yes("P1C7_READ_ROUTE_UNCHANGED",
            before["original_read_route"] == 200)
        yes("NO_APP_DIRECT_SQLITE_OR_SQL_FALLBACK",
            before["direct_sqlite_denied"] is True
            and before["sql_and_unknown_orm_denied"] is True
            and before["real_engine"] is False)
        current = lab.check_supervisor(root, "status")
        yes("SERVICE_COMMITTED_ONLY_ONE_INVITE",
            current["test_invite_counts"] == {"pending": 1, "revoked": 2})

        if crash:
            service.kill()
            yes("SERVICE_TERMINATED_UNGRACEFULLY",
                service.wait(6) is not None)
            service.close()
            service = None
            # Send actor to observe a failed auth/API call with service absent.
            (root / "signals" / "p1c8.fence.signal").write_text(
                "P1C8_CRASH_TEST_ONLY", encoding="utf8")
            after = lab.wait_file(root, "p1c8.after.json", actor)
            yes("REAL_ROUTE_REJECTS_SERVICE_LOSS",
                after["fenced_main_route"] == 503)
            yes("APP_CHILD_EXITS_CLEANLY", actor.wait(12) == 0)
            actor.close()
            actor = None
            if sys.platform.startswith("linux"):
                # P1C-6 already audited this exact TEMP socket cleanup.
                from run_lab import command
                command(["sudo", "-n", "rm", "--",
                         str(root / "ipc" / "service.sock")])
            service = ids.start_service(root)
            restored = lab.wait_ready(service, root)
            yes("CRASH_RESTART_DEFAULT_LOCKOUT",
                restored["mode"] == "LOCKOUT")
            yes("COMMITTED_ROW_SURVIVES_CRASH",
                restored["test_invite_counts"] == {
                    "pending": 1, "revoked": 1})
            yes("APP_OPERATIONS_DENIED_AFTER_RESTART",
                ids.app_process(root, "append") == 41)
        else:
            yes("SUPERVISOR_FENCE",
                lab.check_supervisor(root, "fence") == "FENCED")
            (root / "signals" / "p1c8.fence.signal").write_text(
                "P1C8_FENCE_TEST_ONLY", encoding="utf8")
            after = lab.wait_file(root, "p1c8.after.json", actor)
            yes("REAL_ROUTE_REJECTS_FENCE",
                after["fenced_main_route"] == 503)
            yes("APP_CHILD_EXITS_CLEANLY", actor.wait(12) == 0)
            actor.close()
            actor = None
            yes("SUPERVISOR_ACK_LOCKOUT",
                lab.check_supervisor(root, "ack") == "LOCKOUT")
            locked = lab.check_supervisor(root, "status")
            yes("FENCED_STATE_PRESERVES_COMMITTED_ROWS",
                locked["test_invite_counts"] == {
                    "pending": 1, "revoked": 1})

        after_status = lab.check_supervisor(root, "status")
        yes("RELEASE_REMAINS_NO_GO",
            after_status["approved"] is False
            and after_status["migration_authorized"] is False
            and after_status["mode"] == "LOCKOUT")
        yes("SUPERVISOR_STOPS_SERVICE",
            lab.check_supervisor(root, "stop") == "STOPPING")
        yes("SERVICE_EXITS_CLEANLY", service.wait(8) == 0)

    finally:
        if actor is not None:
            if actor.poll() is None:
                actor.kill()
            actor.close()
        if service is not None:
            if service.poll() is None:
                service.kill()
            service.close()
        try:
            ids.restore_cleanup(root, vault, ipc)
        finally:
            context.cleanup()
    yes("DISPOSABLE_VAULT_REMOVED", not root.exists())
    return checks


def execute():
    lab.ci_only()
    ids = lab.Identities()
    ids.setup()
    try:
        if len(set(ids.account_ids.values())) != 3:
            raise RuntimeError("P1C8_REQUIRES_THREE_DISTINCT_OS_IDENTITIES")
        normal = scenario(ids, False)
        crash = scenario(ids, True)
    finally:
        ids.cleanup()
    print("P1C8_FENCE_SCENARIO_CHECKS=" + str(normal) + " PASS")
    print("P1C8_CRASH_SCENARIO_CHECKS=" + str(crash) + " PASS")
    print("P1C8_MAIN_AUTH_AND_REVOKE_SOURCE_MODIFIED=FALSE")
    print("P1C8_APPROVED_REAL_BACKEND_PRODUCTION=FALSE")
    print("P1C8_GENERIC_REMOTE_ORM=FALSE")
    print("P1C8_G01_AND_0009_TOUCHED=FALSE")
    print("P1C8_RELEASE_GATES_OPEN=9")
    print("P1C8_V1_0=NO-GO")


if __name__ == "__main__":
    execute()
