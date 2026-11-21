"""P1C-8 isolated fixture service: one real invite-revoke business write.

Extends P1C-7's OS-identity checked native IPC service, not the Main database.
Only fixed typed hashes and UUIDs cross the IPC boundary. All writes happen
inside BEGIN IMMEDIATE/COMMIT under the dedicated service OS principal.
Unknown commands, SQL strings, roles, paths and app control operations fail.
"""
from __future__ import annotations

from contextlib import closing
from hashlib import sha256
import sqlite3
import sys
from uuid import UUID

from p1c7_base_server import RouteFixtureService, Refused
from native_transport import PeerError

VALID_CODE = "ABCDEFGHJKLM"
FAIL_CODE = "WXYZ23456789"
INVITER = "11111111-1111-4111-8111-111111111111"
OTHER = "22222222-2222-4222-8222-222222222222"
OTHER_TOKEN = "B" * 43


def _sha(value):
    return sha256(value.encode("ascii")).hexdigest()


def _digest(packet, operation):
    expected = {"op", "digest"} if operation == "lookup_invite" else {
        "op", "digest", "user_id"
    }
    digest = packet.get("digest")
    if (set(packet) != expected or type(digest) is not str
            or len(digest) != 64
            or any(c not in "0123456789abcdef" for c in digest)):
        raise Refused("P1C8_STRICT_INVITE_HASH_REQUIRED")
    return digest


def _uuid(value):
    if type(value) is not str:
        raise Refused("P1C8_TYPED_ACTOR_UUID_REQUIRED")
    try:
        converted = str(UUID(value))
    except (TypeError, ValueError, AttributeError) as exc:
        raise Refused("P1C8_INVALID_ACTOR_UUID") from exc
    if converted != value:
        raise Refused("P1C8_CANONICAL_ACTOR_UUID_REQUIRED")
    return converted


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
            ])
            db.execute(
                "INSERT INTO auth_sessions(token_hash,user_id,expires_at,revoked_at) "
                "VALUES (?,?,?,NULL)",
                (_sha(OTHER_TOKEN), OTHER, "2099-01-01T00:00:00"),
            )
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

        actor = _uuid(packet.get("user_id"))
        # The service's final conditional update is authoritative even if
        # the application observed an earlier pending snapshot.
        with closing(sqlite3.connect(self.db.as_uri() + "?mode=rw",
                                     uri=True, timeout=4,
                                     isolation_level=None)) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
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
