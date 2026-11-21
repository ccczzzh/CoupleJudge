"""P1C-7 real Main API/auth fixture service; strictly allowlisted IPC.

Subclass the *actual* P1C-6 dedicated-account native IPC service. The TEST
fixture adds a minimal auth_sessions/users/couples schema sufficient to check
the real Main get_current_user_id and GET /api/v1/couples/me route through a
separate app OS identity. This is NOT real schema migration nor generic ORM
over RPC. No arbitrary SQL, no unrestricted update, no production DB path.

The P1C6 transport authenticates OS SID/UID/PID; no claimed client role can
be trusted. The auth token is synthetic and only its SHA256 is stored.
"""
from __future__ import annotations
from contextlib import closing
from datetime import datetime, timedelta
from hashlib import sha256
import os
import sqlite3
import sys
from uuid import UUID
from p1c6_base_server import Service,Refused
from native_transport import PeerError

TOKEN="A"*43
USER_ID="11111111-1111-4111-8111-111111111111"
OTHER_ID="22222222-2222-4222-8222-222222222222"
COUPLE_ID="33333333-3333-4333-8333-333333333333"

class RouteFixtureService(Service):
    def _initialize(self):
        super()._initialize()
        if self.mode!="OPEN":return
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=rw",uri=True,timeout=4)) as db:
            db.execute("CREATE TABLE users (user_id TEXT PRIMARY KEY)")
            db.execute(
                "CREATE TABLE auth_sessions (token_hash TEXT PRIMARY KEY,"
                "user_id TEXT NOT NULL, expires_at TEXT NOT NULL, "
                "revoked_at TEXT)")
            db.execute(
                "CREATE TABLE couples (couple_id TEXT PRIMARY KEY,"
                "partner_a_id TEXT NOT NULL, partner_b_id TEXT NOT NULL,"
                "status TEXT NOT NULL)")
            db.execute("INSERT INTO users(user_id) VALUES (?)",(USER_ID,))
            db.execute("INSERT INTO users(user_id) VALUES (?)",(OTHER_ID,))
            db.execute(
                "INSERT INTO auth_sessions(token_hash,user_id,expires_at,revoked_at)"
                "VALUES (?,?,?,NULL)",
                (sha256(TOKEN.encode("ascii")).hexdigest(),USER_ID,"2099-01-01T00:00:00"))
            db.execute(
                "INSERT INTO couples(couple_id,partner_a_id,partner_b_id,status)"
                "VALUES (?,?,?,?)",(COUPLE_ID,USER_ID,OTHER_ID,"active"))
            db.commit()

    def _count(self):
        # The existing P1C6 status logic expects only the events table.
        # This restricted test service has three additional known tables.
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=rw",uri=True,timeout=4)) as db:
            if db.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
                raise Refused("P1C7_DB_INTEGRITY_FAILED")
            names={x[0] for x in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if names!={"events","users","auth_sessions","couples"}:
                raise Refused("P1C7_FIXTURE_SCHEMA_MISMATCH")
            return db.execute("SELECT count(*) FROM events").fetchone()[0]

    def dispatch(self,identity,pid,packet,generation):
        op=packet.get("op")
        if op not in ("lookup_auth_session","user_exists","active_couple"):
            return super().dispatch(identity,pid,packet,generation)
        if not isinstance(pid,int) or pid<=0 or generation<=0:
            raise Refused("OS_PEER_PROCESS_GENERATION_REQUIRED")
        if identity!=self.app_id:
            raise Refused("P1C7_ONLY_REAL_APP_OS_IDENTITY")
        if self.mode!="OPEN":
            raise Refused("APP_DB_OPERATION_FENCED")
        if "sql" in packet or "role" in packet:
            raise Refused("RAW_SQL_AND_ROLE_CLAIMS_DENIED")
        if op=="lookup_auth_session":
            digest=packet.get("digest")
            if (set(packet)!={"op","digest"} or
                type(digest) is not str or len(digest)!=64 or
                any(c not in "0123456789abcdef" for c in digest)):
                raise Refused("INVALID_TOKEN_HASH")
            with closing(sqlite3.connect(self.db.as_uri()+"?mode=rw",
                                         uri=True,timeout=4)) as db:
                row=db.execute(
                    "SELECT user_id,expires_at,revoked_at "
                    "FROM auth_sessions WHERE token_hash=?",(digest,)).fetchone()
            return {"ok":True,"value":None if row is None else {
                "user_id":row[0],"expires_at":row[1],"revoked_at":row[2]}}
        uid=packet.get("user_id")
        if (set(packet)!={"op","user_id"} or type(uid) is not str):
            raise Refused("INVALID_TYPED_UUID")
        try:normalized=str(UUID(uid))
        except (ValueError,AttributeError) as exc:
            raise Refused("INVALID_TYPED_UUID") from exc
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=rw",
                                     uri=True,timeout=4)) as db:
            if op=="user_exists":
                row=db.execute(
                    "SELECT 1 FROM users WHERE user_id=?",(normalized,)).fetchone()
                return {"ok":True,"value":row is not None}
            row=db.execute(
                "SELECT couple_id,partner_a_id,partner_b_id,status "
                "FROM couples WHERE status='active' AND "
                "(partner_a_id=? OR partner_b_id=?) LIMIT 1",
                (normalized,normalized)).fetchone()
            return {"ok":True,"value":None if row is None else {
                "couple_id":row[0],"partner_a_id":row[1],
                "partner_b_id":row[2],"status":row[3]}}


def run(argv):
    if len(argv)!=5:raise Refused("P1C7_EXACT_TEST_ARGUMENTS")
    root,app,supervisor,service=argv[1:]
    if sys.platform.startswith("linux"):
        app,supervisor=int(app),int(supervisor)
        service=None
    elif sys.platform!="win32":
        raise Refused("P1C7_UNSUPPORTED_OS")
    srv=RouteFixtureService(root,app,supervisor,service)
    srv.serve()
    return 0

if __name__=="__main__":
    try:raise SystemExit(run(sys.argv))
    except (Refused,PeerError,sqlite3.Error,OSError,ValueError) as exc:
        print("P1C7_SERVICE_FAIL="+str(exc)[:125],file=sys.stderr,flush=True)
        raise SystemExit(92)
