"""Exercise the UNCHANGED original FastAPI invite revoke API as a real app OS UID/SID.

The only test substitutions are admission and the disposable session factory,
matching P1C-7's isolated technique. The real route, bearer dependency and
revoke_couple_invite() function execute unchanged. Nothing is deployed.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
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
from orm_adapter import session_factory, request_auth_digest

TOKEN_A = "A" * 43
TOKEN_B = "B" * 43
INVITE = "ABCDEFGHJKLM"
FAIL_INVITE = "WXYZ23456789"
RACE_INVITE = "HJKLMNPQRSTU"
EXPIRED_TOKEN = "D" * 43
REVOKED_TOKEN = "E" * 43
INVITER = "11111111-1111-4111-8111-111111111111"
OTHER = "22222222-2222-4222-8222-222222222222"


class _DisposableRequestAuthScope:
    """Supply the ORIGINAL request bearer digest to downstream worker threads.

    This wrapper exists ONLY in the ephemeral TestClient process: it does not
    change, patch or register any middleware in Main's production ASGI app.
    Every request has an independent ContextVar value, including concurrent
    requests and FastAPI's async-to-sync worker thread hops.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        candidates = [value for key, value in scope.get("headers", ())
                      if key.lower() == b"authorization"]
        token = None
        if len(candidates) == 1 and candidates[0].startswith(b"Bearer "):
            candidate = candidates[0][7:]
            if (len(candidate) == 43 and all(
                    48 <= c <= 57 or 65 <= c <= 90 or 97 <= c <= 122
                    or c in (45, 95) for c in candidate)):
                token = candidate
        value = sha256(token).hexdigest() if token else None
        bound = request_auth_digest.set(value)
        try:
            return await self.app(scope, receive, send)
        finally:
            request_auth_digest.reset(bound)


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
        with TestClient(_DisposableRequestAuthScope(main.app),
                        raise_server_exceptions=False) as client:
            def revoke(code, token=TOKEN_A):
                headers = {"Authorization": "Bearer " + token} if token else {}
                return client.post("/api/v1/couples/invites/revoke",
                                   json={"code": code}, headers=headers)

            unauthorized = revoke(INVITE, TOKEN_B)
            if unauthorized.status_code != 403:
                raise RuntimeError("P1C8_NON_OWNER_NOT_FORBIDDEN")

            anonymous = revoke(INVITE, None)
            unknown = revoke(INVITE, "C" * 43)
            expired = revoke(FAIL_INVITE, EXPIRED_TOKEN)
            revoked = revoke(FAIL_INVITE, REVOKED_TOKEN)
            if (anonymous.status_code, unknown.status_code,
                    expired.status_code, revoked.status_code) != (401, 401, 401, 401):
                raise RuntimeError("P1C8C_INVALID_SESSION_MAIN_NOT_DENIED")

            # Direct service preflight must verify the valid original
            # session hash, yet rollback this synthetic fault fixture.
            preflight = request(endpoint_for(ROOT), {
                "op": "revoke_invite_atomic",
                "digest": digest(FAIL_INVITE),
                "auth_digest": digest(TOKEN_A),
            })
            if preflight.get("error") != "P1C8_SYNTHETIC_PRECOMMIT_FAILURE":
                raise RuntimeError("P1C8C_SERVICE_OWNER_PREFLIGHT_FAILED:" +
                                   str(preflight)[:140])
            good = revoke(INVITE)
            if good.status_code != 204:
                raise RuntimeError("P1C8_REAL_MAIN_REVOKE_FAILED:" +
                                   str(good.status_code) + ":" +
                                   good.text[:100] +
                                   ":event_suffix=" + repr(events[-14:]))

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

            # Native app-account IPC may claim any user_id. The dedicated
            # service must NOT accept those claims; it derives actor from a
            # live, non-revoked auth_sessions row inside BEGIN IMMEDIATE.
            invalid_packets = {
                "forged_user_id": {
                    "op": "revoke_invite_atomic",
                    "digest": digest(FAIL_INVITE), "user_id": INVITER},
                "other_users_bearer": {
                    "op": "revoke_invite_atomic",
                    "digest": digest(FAIL_INVITE),
                    "auth_digest": digest(TOKEN_B)},
                "expired_session": {
                    "op": "revoke_invite_atomic",
                    "digest": digest(FAIL_INVITE),
                    "auth_digest": digest(EXPIRED_TOKEN)},
                "revoked_session": {
                    "op": "revoke_invite_atomic",
                    "digest": digest(FAIL_INVITE),
                    "auth_digest": digest(REVOKED_TOKEN)},
                "unknown_session": {
                    "op": "revoke_invite_atomic",
                    "digest": digest(FAIL_INVITE),
                    "auth_digest": digest("C" * 43)},
                "invalid_hash": {
                    "op": "revoke_invite_atomic",
                    "digest": digest(FAIL_INVITE),
                    "auth_digest": "not-a-digest"},
                "sql_injection_field": {
                    "op": "revoke_invite_atomic",
                    "digest": digest(FAIL_INVITE),
                    "auth_digest": digest(TOKEN_A),
                    "sql": "DELETE FROM users"},
                "role_spoof": {
                    "op": "revoke_invite_atomic",
                    "digest": digest(FAIL_INVITE),
                    "auth_digest": digest(TOKEN_A),
                    "role": "supervisor"},
                "actor_spoof_with_valid_token": {
                    "op": "revoke_invite_atomic",
                    "digest": digest(FAIL_INVITE),
                    "auth_digest": digest(TOKEN_B), "user_id": INVITER},
            }
            for label, packet in invalid_packets.items():
                result = request(endpoint_for(ROOT), packet)
                if result.get("ok") is not False:
                    raise RuntimeError("P1C8C_SERVICE_AUTH_BYPASS:" + label)

            # Two concurrent original Main API requests race to revoke one
            # untouched synthetic invite. The service serializes writes;
            # exactly one request may return 204, irrespective of an
            # intervening lookup/commit gap in the application process.
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(revoke, RACE_INVITE) for _ in range(2)]
                race_status = [future.result(timeout=14).status_code
                               for future in futures]
            if (race_status.count(204) != 1
                    or not all(code in (204, 400, 503)
                               for code in race_status)):
                raise RuntimeError("P1C8C_CONCURRENT_DOUBLE_REVOKE:" +
                                   repr(race_status))
            race_replay = revoke(RACE_INVITE)
            if race_replay.status_code != 400:
                raise RuntimeError("P1C8C_RACE_REPLAY_ACCEPTED")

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
                "anonymous": 401, "unknown_token": 401,
                "expired_session": 401, "revoked_session": 401,
                "concurrent_single_commit": True,
                "service_auth_rejects_9_spoofs": True, "duplicate": 400,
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
