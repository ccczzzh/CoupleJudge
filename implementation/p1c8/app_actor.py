"""Exercise the UNCHANGED original FastAPI invite revoke API as a real app OS UID/SID.

The only test substitutions are admission and the disposable session factory,
matching P1C-7's isolated technique. The real route, bearer dependency and
revoke_couple_invite() function execute unchanged. Nothing is deployed.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT))
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select
from app import database, dependencies, main, maintenance_admission as admission
from app.models import User
from native_transport import request, endpoint_for
from orm_adapter import session_factory

TOKEN_A = "A" * 43
TOKEN_B = "B" * 43
INVITE = "ABCDEFGHJKLM"
FAIL_INVITE = "WXYZ23456789"
INVITER = "11111111-1111-4111-8111-111111111111"
OTHER = "22222222-2222-4222-8222-222222222222"


def emit(name, result):
    with (ROOT / "signals" / name).open("x", encoding="utf8") as stream:
        json.dump(result, stream, sort_keys=True)
        stream.flush()
        os.fsync(stream.fileno())


def await_signal(name, timeout=18):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if (ROOT / "signals" / name).is_file():
            return
        time.sleep(.08)
    raise RuntimeError("P1C8_SUPERVISOR_SIGNAL_TIMEOUT")


def digest(code):
    return sha256(code.encode("ascii")).hexdigest()


def run():
    if not ROOT.name.startswith("BTWN_P1C6_"):
        raise RuntimeError("P1C8_DISPOSABLE_CI_ROOT_ONLY")
    events = []
    grants = []

    def issue(role):
        if role not in ("auth", "api"):
            raise admission._unavailable()
        events.append("acquire:" + role)
        grant = admission.AdmissionGrant(
            role, os.getpid(), "a" * 24, str(uuid4()).replace("-", ""))
        grants.append(grant)
        return grant

    def release(grant):
        if grant not in grants:
            raise RuntimeError("P1C8_UNKNOWN_LEASE_RELEASE")
        grants.remove(grant)
        events.append("release:" + grant.role)

    def verify(grant):
        if grant not in grants:
            raise admission._unavailable()

    factory = session_factory(ROOT, events)
    with patch.object(admission, "_acquire_from_coordinator", side_effect=issue), \
         patch.object(admission, "_release_to_coordinator", side_effect=release), \
         patch.object(admission, "_verify_with_coordinator", side_effect=verify), \
         patch.object(admission, "readiness", return_value=None), \
         patch.object(database, "_session_factory", return_value=factory), \
         patch.object(dependencies, "_session_factory", return_value=factory), \
         patch.object(database, "create_engine", side_effect=AssertionError(
             "P1C8_FORBID_REAL_ENGINE")):
        with TestClient(main.app, raise_server_exceptions=False) as client:
            def revoke(code, token=TOKEN_A):
                headers = {"Authorization": "Bearer " + token} if token else {}
                return client.post("/api/v1/couples/invites/revoke",
                                   json={"code": code}, headers=headers)

            unauthorized = revoke(INVITE, TOKEN_B)
            if unauthorized.status_code != 403:
                raise RuntimeError("P1C8_NON_OWNER_NOT_FORBIDDEN")

            anonymous = revoke(INVITE, None)
            unknown = revoke(INVITE, "C" * 43)
            if (anonymous.status_code, unknown.status_code) != (401, 401):
                raise RuntimeError("P1C8_UNAUTHENTICATED_WRITE_NOT_DENIED")

            good = revoke(INVITE)
            if good.status_code != 204:
                raise RuntimeError("P1C8_REAL_MAIN_REVOKE_FAILED:" +
                                   str(good.status_code) + ":" + good.text[:100])

            repeat = revoke(INVITE)
            if repeat.status_code != 400:
                raise RuntimeError("P1C8_REPLAY_ACCEPTED")

            failed = revoke(FAIL_INVITE)
            if failed.status_code != 503:
                raise RuntimeError("P1C8_PRECOMMIT_FAULT_NOT_FAILED_CLOSED:" +
                                   str(failed.status_code))

            snapshot = request(endpoint_for(ROOT), {
                "op": "lookup_invite", "digest": digest(FAIL_INVITE)})
            if (snapshot.get("ok") is not True or
                    snapshot.get("value", {}).get("status") != "pending"):
                raise RuntimeError("P1C8_PRECOMMIT_FAULT_NOT_ROLLED_BACK")

            read_route = client.get(
                "/api/v1/couples/me",
                headers={"Authorization": "Bearer " + TOKEN_A})
            if read_route.status_code != 200:
                raise RuntimeError("P1C8_P1C7_READONLY_REGRESSION")

            direct_wrong_actor = request(endpoint_for(ROOT), {
                "op": "revoke_invite_atomic", "digest": digest(FAIL_INVITE),
                "user_id": OTHER})
            if direct_wrong_actor.get("ok") is not False:
                raise RuntimeError("P1C8_SERVICE_OWNER_CHECK_BYPASSED")
            raw_sql = request(endpoint_for(ROOT), {
                "op": "revoke_invite_atomic", "digest": digest(FAIL_INVITE),
                "user_id": INVITER, "sql": "DELETE FROM users"})
            if raw_sql.get("ok") is not False:
                raise RuntimeError("P1C8_SQL_TEXT_ACCEPTED")

            with admission.admitted_session("api"):
                with factory() as db:
                    try:
                        db.scalar(select(User))
                    except HTTPException as exc:
                        if exc.status_code != 503:
                            raise RuntimeError("P1C8_UNKNOWN_ORM_WRONG_RESPONSE")
                    else:
                        raise RuntimeError("P1C8_GENERIC_ORM_ACCEPTED")

            try:
                fd = os.open(ROOT / "vault" / "SERVICE_ONLY.sqlite3", os.O_RDWR)
            except PermissionError:
                pass
            else:
                os.close(fd)
                raise RuntimeError("P1C8_APP_DIRECT_SQLITE_OPENED")

            required = (
                "acquire:auth", "release:auth", "acquire:api", "release:api",
                "typed-auth-query", "typed-user-exists",
                "p1c8-typed-invite-lookup", "p1c8-flush-staged-only",
                "p1c8-service-atomic-commit", "p1c8-discard",
                "session-close:api", "session-close:auth",
            )
            if not all(event in events for event in required) or grants:
                raise RuntimeError("P1C8_MAIN_TRANSACTION_OR_LEASE_INCOMPLETE")

            emit("p1c8.before.json", {
                "original_main_revoke": 204, "non_owner": 403,
                "anonymous": 401, "unknown_token": 401, "duplicate": 400,
                "precommit_failure": 503, "rollback_pending": True,
                "original_read_route": 200, "real_engine": False,
                "direct_sqlite_denied": True, "sql_and_unknown_orm_denied": True,
            })

            await_signal("p1c8.fence.signal")
            fenced = revoke(FAIL_INVITE)
            if fenced.status_code != 503 or grants:
                raise RuntimeError("P1C8_FENCE_DID_NOT_DENY_REAL_ROUTE")
            emit("p1c8.after.json", {
                "fenced_main_route": fenced.status_code,
                "real_engine": False,
            })
    print("P1C8_REAL_MAIN_REVOKE_AUTH_BUSINESS_FN=PASS", flush=True)
    print("P1C8_TEST_ONLY_STAGED_TRANSACTION=TRUE", flush=True)
    print("P1C8_PRODUCTION_ENGINE_CREATED=FALSE", flush=True)


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:
        # Cross-account Windows subprocesses do not inherit console output.
        # Expose an error marker ONLY in this disposable CI signals folder,
        # never inside the protected service vault or user data.
        try:
            import traceback
            error = traceback.format_exc(limit=9)
            path = ROOT / "signals" / "p1c8.error.txt"
            with path.open("x", encoding="utf8") as stream:
                stream.write(error[:3500])
                stream.flush()
                os.fsync(stream.fileno())
        except (OSError, ValueError):
            pass
        print("P1C8_APP_ACTOR_FAIL=" + str(exc)[:170], file=sys.stderr,
              flush=True)
        raise SystemExit(94)
