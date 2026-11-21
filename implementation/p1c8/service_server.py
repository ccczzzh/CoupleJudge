"""P1C-8 isolated fixture service: one real invite-revoke business write.

Extends P1C-7's OS-identity checked native IPC service, not the Main database.
Only fixed typed hashes and UUIDs cross the IPC boundary. All writes happen
inside BEGIN IMMEDIATE/COMMIT under the dedicated service OS principal.
Unknown commands, SQL strings, roles, paths and app control operations fail.
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
import sqlite3
import sys
from uuid import UUID

from p1c7_base_server import RouteFixtureService, Refused
from native_transport import PeerError

VALID_CODE = "ABCDEFGHJKLM"
FAIL_CODE = "WXYZ23456789"
RACE_CODE = "HJKLMNPQRSTU"
INVITER = "11111111-1111-4111-8111-111111111111"
OTHER = "22222222-2222-4222-8222-222222222222"
OTHER_TOKEN = "B" * 43
EXPIRED_TOKEN = "D" * 43
REVOKED_TOKEN = "E" * 43


def _sha(value):
    return sha256(value.encode("ascii")).hexdigest()


def _sha256_digest(value, error):
    if (type(value) is not str or len(value) != 64
            or any(c not in "0123456789abcdef" for c in value)):
        raise Refused(error)
    return value


def _digest(packet, operation):
    # A forged user_id is never an admissible substitute for authentication.
    expected = ({"op", "digest"} if operation == "lookup_invite"
                else {"op", "digest", "auth_digest"})
    if set(packet) != expected:
        raise Refused("P1C8_EXACT_TYPED_PACKET_REQUIRED")
    digest = _sha256_digest(packet.get("digest"),
                            "P1C8_STRICT_INVITE_HASH_REQUIRED")
    if operation == "revoke_invite_atomic":
        _sha256_digest(packet.get("auth_digest"),
                        "P1C8_AUTH_SESSION_DIGEST_REQUIRED")
    return digest


def _authenticated_actor(db, auth_digest):
    # Independently authenticate against service-owned records INSIDE the
    # same BEGIN IMMEDIATE transaction as the eventual conditional UPDATE.
    # App-supplied UUIDs and status flags are never trusted for writes.
    now = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
    row = db.execute(
        "SELECT a.user_id FROM auth_sessions AS a "
        "INNER JOIN users AS u ON u.user_id=a.user_id "
        "WHERE a.token_hash=? AND a.revoked_at IS NULL "
        "AND a.expires_at > ?",
        (auth_digest, now)).fetchone()
    if row is None:
        raise Refused("P1C8_AUTH_SESSION_NOT_LIVE")
    try:
        actor = str(UUID(row[0]))
    except (ValueError, TypeError, AttributeError) as exc:
        raise Refused("P1C8_AUTH_SESSION_USER_INVALID") from exc
    if actor != row[0]:
        raise Refused("P1C8_AUTH_SESSION_USER_NONCANONICAL")
    return actor


class AtomicInviteService(RouteFixtureService):
    def _initialize(self):
        super()._initialize()
        if self.mode != "OPEN":
            return
        with closing(sqlite3.connect(self.db.as_uri() + "?mode=rw",
                                     uri=True, timeout=4)) as db:
            db.execute("CREATE TABLE couple_invites ("
                       "code_hash TEXT PRIMARY KEY, "
                       "inviter_user_id TEXT NOT NULL, "
                       "status TEXT NOT NULL CHECK "
                       "(status IN ('pending','revoked')))")
            db.executemany("INSERT INTO couple_invites VALUES (?,?,?)", [
                (_sha(VALID_CODE), INVITER, "pending"),
                (_sha(FAIL_CODE), INVITER, "pending"),
                (_sha(RACE_CODE), INVITER, "pending"),
            ])
            db.execute(
                "INSERT INTO auth_sessions(token_hash,user_id,expires_at,revoked_at) "
                "VALUES (?,?,?,NULL)",
                (_sha(OTHER_TOKEN), OTHER, "2099-01-01T00:00:00"),
            )
            # The Main auth dependency rejects both of these synthetic
            # sessions, and the service must reject them *independently*.
            db.executemany(
                "INSERT INTO auth_sessions"
                "(token_hash,user_id,expires_at,revoked_at) VALUES (?,?,?,?)",
                [
                    (_sha(EXPIRED_TOKEN), INVITER, "2000-01-01T00:00:00", None),
                    (_sha(REVOKED_TOKEN), INVITER, "2099-01-01T00:00:00",
                     "2026-01-01T00:00:00"),
                ])
            db.commit()

    def _count(self):
        with closing(sqlite3.connect(self.db.as_uri() + "?mode=rw",
                                     uri=True, timeout=4)) as db:
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise Refused("P1C8_DB_INTEGRITY_FAILED")
            names = {r[0] for r in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if names != {"events", "users", "auth_sessions",
                         "couples", "couple_invites"}:
                raise Refused("P1C8_EXACT_FIXTURE_SCHEMA_REQUIRED")
            return db.execute("SELECT COUNT(*) FROM events").fetchone()[0]

    def _invite_counts(self):
        with closing(sqlite3.connect(self.db.as_uri() + "?mode=rw",
                                     uri=True, timeout=4)) as db:
            return {
                state: db.execute(
                    "SELECT count(*) FROM couple_invites WHERE status=?",
                    (state,)).fetchone()[0]
                for state in ("pending", "revoked")
            }

    def dispatch(self, identity, pid, packet, generation):
        op = packet["op"]
        if op == "status":
            result = super().dispatch(identity, pid, packet, generation)
            if identity == self.supervisor_id and result.get("ok") is True:
                result["value"]["test_invite_counts"] = self._invite_counts()
            return result
        if op not in ("lookup_invite", "revoke_invite_atomic"):
            return super().dispatch(identity, pid, packet, generation)
        if (identity != self.app_id or type(pid) is not int or pid <= 0
                or type(generation) is not int or generation <= 0):
            raise Refused("P1C8_REAL_APP_OS_PEER_REQUIRED")
        if self.mode != "OPEN":
            raise Refused("P1C8_APP_WRITE_OR_READ_FENCED")
        digest = _digest(packet, op)
        if op == "lookup_invite":
            with closing(sqlite3.connect(self.db.as_uri() + "?mode=rw",
                                         uri=True, timeout=4)) as db:
                row = db.execute(
                    "SELECT inviter_user_id,status FROM couple_invites "
                    "WHERE code_hash=?", (digest,)).fetchone()
            return {"ok": True, "value": None if row is None else {
                "inviter_user_id": row[0], "status": row[1],
                "code_hash": digest,
            }}

        # No identity is accepted from the app packet. The service derives
        # the actor from its own active, non-revoked session records.
        auth_digest = packet["auth_digest"]
        # The service's final conditional update is authoritative even if
        # the application observed an earlier pending snapshot.
        with closing(sqlite3.connect(self.db.as_uri() + "?mode=rw",
                                     uri=True, timeout=4,
                                     isolation_level=None)) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                actor = _authenticated_actor(db, auth_digest)
                row = db.execute(
                    "SELECT inviter_user_id,status FROM couple_invites "
                    "WHERE code_hash=?", (digest,)).fetchone()
                if row is None:
                    raise Refused("P1C8_INVITE_NOT_FOUND")
                if row[0] != actor:
                    raise Refused("P1C8_OWNER_MISMATCH")
                if row[1] != "pending":
                    raise Refused("P1C8_ALREADY_FINISHED")
                # All rows affected and predicate are checked by the service.
                changed = db.execute(
                    "UPDATE couple_invites SET status='revoked' "
                    "WHERE code_hash=? AND inviter_user_id=? "
                    "AND status='pending'", (digest, actor))
                if changed.rowcount != 1:
                    raise Refused("P1C8_CONCURRENT_CLAIM_DENIED")
                # Deterministic, synthetic, service-side fault injection;
                # no client-supplied flag can trigger or disable it.
                if digest == _sha(FAIL_CODE):
                    raise Refused("P1C8_SYNTHETIC_PRECOMMIT_FAILURE")
                db.commit()
            except BaseException:
                db.rollback()
                raise
        return {"ok": True, "value": "REVOKED"}


def run(argv):
    if len(argv) != 5:
        raise Refused("P1C8_EXACT_CI_ARGUMENTS")
    root, app, supervisor, service = argv[1:]
    if sys.platform.startswith("linux"):
        app, supervisor, service = int(app), int(supervisor), None
    elif sys.platform != "win32":
        raise Refused("P1C8_UNSUPPORTED_OS")
    AtomicInviteService(root, app, supervisor, service).serve()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(run(sys.argv))
    except (Refused, PeerError, sqlite3.Error, OSError, ValueError) as exc:
        print("P1C8_SERVICE_FAIL=" + str(exc)[:125],
              file=sys.stderr, flush=True)
        raise SystemExit(92)
