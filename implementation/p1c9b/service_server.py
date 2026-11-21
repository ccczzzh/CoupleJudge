"""P1C-9B disposable durable result/conditional-write service.

Extends P1C-9A's kernel PID-bound opaque one-use grant, without changing
or enabling original Main. One conditional invitation UPDATE and one immutable
operation receipt INSERT commit in the SAME SQLite BEGIN IMMEDIATE transaction.
Only native supervisor may recover receipt in FENCED / restart LOCKOUT.

No general SQL / ORM, migration, backup, customer data, or production gateway.
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
import sqlite3
import sys
import time

from p1c9a_base_server import (
    WorkerBoundGrantService, Refused, _authenticated_actor, _sha,
    _sha256_digest
)
from native_transport import PeerError

OPERATION = "couple.invite.revoke"
REPLAY_SECONDS = 20.0
RECEIPT_SCHEMA = (
    "CREATE TABLE durable_revoke_receipts ("
    "grant_hash TEXT PRIMARY KEY NOT NULL, "
    "invite_hash TEXT NOT NULL, "
    "actor_id TEXT NOT NULL, "
    "operation TEXT NOT NULL CHECK(operation='couple.invite.revoke'), "
    "worker_pid INTEGER NOT NULL, "
    "worker_generation INTEGER NOT NULL, "
    "result TEXT NOT NULL CHECK(result='REVOKED'), "
    "committed_at TEXT NOT NULL)"
)

class DurableRevokeService(WorkerBoundGrantService):
    def _initialize(self):
        super()._initialize()
        if self.mode != "OPEN":
            # A previously crashed instance can inspect the existing
            # immutable receipt table in LOCKOUT, never create it anew.
            return
        with closing(sqlite3.connect(self.db.as_uri() + "?mode=rw",
                                     uri=True, timeout=4)) as db:
            db.execute(RECEIPT_SCHEMA)
            db.commit()

    def _count(self):
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=rw",
                                     uri=True, timeout=4)) as db:
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise Refused("P1C9B_SQLITE_INTEGRITY_FAILED")
            tables = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if tables != {"events","users","auth_sessions",
                          "couples","couple_invites",
                          "durable_revoke_receipts"}:
                raise Refused("P1C9B_EXACT_SYNTHETIC_SCHEMA_REQUIRED")
            return db.execute("SELECT COUNT(*) FROM events").fetchone()[0]

    @staticmethod
    def _receipt_row(db, grant_hash):
        return db.execute(
            "SELECT invite_hash,actor_id,operation,worker_pid,"
            "worker_generation,result,committed_at "
            "FROM durable_revoke_receipts WHERE grant_hash=?",
            (grant_hash,)).fetchone()

    def _trusted_receipt(self, identity, pid, generation, packet):
        # This is a read-only audit capability for the genuine supervisor.
        # In particular, supervisor may inspect after crash/LOCKOUT;
        # no untrusted app can call it and no receipt query grants writes.
        if (identity != self.supervisor_id or type(pid) is not int or pid<=0
                or type(generation) is not int or generation<=0):
            raise Refused("P1C9B_RECEIPT_SUPERVISOR_OS_ONLY")
        self._strict(packet, {"op","digest","auth_digest"})
        digest=_sha256_digest(packet["digest"],"P1C9B_RECEIPT_TARGET_REQUIRED")
        secret=_sha256_digest(packet["auth_digest"],
                              "P1C9B_RECEIPT_CAPABILITY_REQUIRED")
        grant_hash=_sha(secret)
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro",
                                     uri=True,timeout=4)) as db:
            receipt=self._receipt_row(db,grant_hash)
        if receipt is None:
            raise Refused("P1C9B_NO_COMMITTED_RECEIPT")
        if receipt[0]!=digest or receipt[2]!=OPERATION or receipt[5]!="REVOKED":
            raise Refused("P1C9B_RECEIPT_TARGET_OR_OPERATION_MISMATCH")
        return {"ok":True,"value":{
            "result":"REVOKED","operation":OPERATION,
            "committed":True,"durable":True,
        }}

    def dispatch(self, identity, pid, packet, generation):
        op=packet["op"]
        if op=="p1c9a_redeem":
            # The old grant redemption would mutate without a receipt;
            # it must not bypass P1C-9B's atomic receipt requirement.
            raise Refused("P1C9B_OLD_NO_RECEIPT_REDEEM_DENIED")
        if op=="p1c9b_receipt":
            return self._trusted_receipt(identity,pid,generation,packet)
        if op=="p1c9b_receipt_count":
            if (identity!=self.supervisor_id or type(pid) is not int or pid<=0
                    or type(generation) is not int or generation<=0):
                raise Refused("P1C9B_RECEIPT_COUNT_SUPERVISOR_ONLY")
            self._strict(packet,{"op"})
            with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro",
                                         uri=True,timeout=4)) as db:
                count=db.execute(
                    "SELECT COUNT(*) FROM durable_revoke_receipts").fetchone()[0]
            return {"ok":True,"value":count}
        if op!="p1c9b_commit":
            return super().dispatch(identity,pid,packet,generation)

        self._app_peer(identity,pid,generation)
        self._strict(packet,{"op","digest","auth_digest"})
        digest=_sha256_digest(packet["digest"],"P1C9B_EXACT_TARGET_REQUIRED")
        secret=_sha256_digest(packet["auth_digest"],
                              "P1C9B_EXACT_GRANT_REQUIRED")
        grant_hash=_sha(secret)
        grant=self._grants.get(grant_hash)
        if grant is None:
            raise Refused("P1C9B_NOT_ISSUED_BY_TRUSTED_SUPERVISOR")
        if (grant["pid"] != pid or grant["generation"] != generation
                or grant["digest"] != digest or grant["op"] != OPERATION):
            raise Refused("P1C9B_KERNEL_WORKER_OR_OPERATION_MISMATCH")

        # Replaying a *committed* request from its very same live OS worker
        # returns the original result; no new UPDATE, no extra receipt.
        # Only a bounded window allows in-process replay. After a crash,
        # LOCKOUT makes all app requests fail, while read-only supervisor
        # recovery still works using the durable receipt.
        if grant["used"]:
            if (grant.get("committed_at_monotonic") is None or
                    time.monotonic()-grant["committed_at_monotonic"] >
                    REPLAY_SECONDS):
                raise Refused("P1C9B_ALREADY_CONSUMED_NO_ACTIVE_REPLAY")
            with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro",
                                         uri=True,timeout=4)) as db:
                receipt=self._receipt_row(db,grant_hash)
            if (receipt is None or receipt[0]!=digest
                    or receipt[1]!=grant["actor"]
                    or receipt[2]!=OPERATION
                    or receipt[3]!=pid or receipt[4]!=generation
                    or receipt[5]!="REVOKED"):
                raise Refused("P1C9B_NO_MATCHING_DURABLE_RESULT")
            return {"ok":True,"value":"REVOKED","replayed":True}

        if time.monotonic()>=grant["expires"]:
            grant["used"]=True
            self._consumed.add(grant_hash)
            raise Refused("P1C9B_UNCOMMITTED_GRANT_EXPIRED")

        # Use-once even on failure, never auto-rearm a credential.
        grant["used"]=True
        self._consumed.add(grant_hash)

        with closing(sqlite3.connect(self.db.as_uri()+"?mode=rw",
                                     uri=True,timeout=4,
                                     isolation_level=None)) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                actor=_authenticated_actor(db,grant["auth_digest"])
                if actor!=grant["actor"]:
                    raise Refused("P1C9B_SESSION_PRINCIPAL_CHANGED")
                existing=self._receipt_row(db,grant_hash)
                if existing is not None:
                    raise Refused("P1C9B_DUPLICATE_RECEIPT_BEFORE_MUTATION")
                invite=db.execute(
                    "SELECT inviter_user_id,status FROM couple_invites "
                    "WHERE code_hash=?", (digest,)).fetchone()
                if invite is None or invite[0]!=actor:
                    raise Refused("P1C9B_INVITE_NOT_OWNED_BY_AUTH_ACTOR")
                if invite[1]!="pending":
                    raise Refused("P1C9B_INVITE_ALREADY_FINISHED")
                change=db.execute(
                    "UPDATE couple_invites SET status='revoked' "
                    "WHERE code_hash=? AND inviter_user_id=? "
                    "AND status='pending'",(digest,actor))
                if change.rowcount!=1:
                    raise Refused("P1C9B_CONCURRENT_CLAIM_DENIED")
                if digest==_sha("WXYZ23456789"):
                    raise Refused("P1C9B_SYNTHETIC_PRECOMMIT_FAILURE")
                committed_at=datetime.now(timezone.utc).isoformat()
                db.execute(
                    "INSERT INTO durable_revoke_receipts "
                    "(grant_hash,invite_hash,actor_id,operation,"
                    "worker_pid,worker_generation,result,committed_at) "
                    "VALUES (?,?,?,?,?,?,?,?)",
                    (grant_hash,digest,actor,OPERATION,pid,generation,
                     "REVOKED",committed_at))
                db.commit()
            except BaseException:
                db.rollback()
                raise

        grant["committed_at_monotonic"]=time.monotonic()
        # Fixed fixture-only post-COMMIT ambiguous transport response.
        # It is an ERROR RESPONSE, not literally a dropped pipe; client
        # may also deliberately discard a real success reply in tests.
        # Both recover from the same authoritative durable receipt.
        if digest==_sha("HJKLMNPQRSTU"):
            return {"ok":False,"error":"P1C9B_SYNTHETIC_POSTCOMMIT_UNCERTAIN"}
        return {"ok":True,"value":"REVOKED","replayed":False}


def run(argv):
    if len(argv)!=5:
        raise Refused("P1C9B_EXACT_TEST_ONLY_CLI")
    root,app,supervisor,service=argv[1:]
    if sys.platform.startswith("linux"):
        app,supervisor,service=int(app),int(supervisor),None
    elif sys.platform!="win32":
        raise Refused("P1C9B_UNSUPPORTED_OS")
    DurableRevokeService(root,app,supervisor,service).serve()
    return 0


if __name__=="__main__":
    try:
        raise SystemExit(run(sys.argv))
    except (Refused,PeerError,sqlite3.Error,OSError,ValueError) as exc:
        print("P1C9B_ISOLATED_SERVICE_FAIL="+str(exc)[:125],
              file=sys.stderr,flush=True)
        raise SystemExit(92)
