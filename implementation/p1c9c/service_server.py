"""P1C-9C: isolated, fixed-operation multi-table invitation acceptance.

Model-aligned with original backend/app/services/couple_linking.py:
pending unexpired invite -> accepted; conditional claim both unlinked users;
insert active couple; commit one durable result receipt in the SAME SQLite
BEGIN IMMEDIATE. All checks are independently enforced inside service.
No original Main routes, production DB, migration or admission are changed.

For P1C-9C only, a newly created disposable SQLite fixture is expanded;
the P1C-9B parent fixture and its own CI remain source-unchanged.
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
import secrets
import sqlite3
import sys
import time
from uuid import uuid4

from p1c9b_base_server import (
    DurableRevokeService, Refused, _authenticated_actor, _sha,
    _sha256_digest
)
from native_transport import PeerError

OP = "couple.invite.accept"
REPLAY_SECONDS = 20
INVITER_M = "44444444-4444-4444-8444-444444444444"
ACCEPTOR_F = "55555555-5555-4555-8555-555555555555"
INVITER_F = "66666666-6666-4666-8666-666666666666"
ACCEPTOR_M = "77777777-7777-4777-8777-777777777777"
RACE_INVITER_M = "88888888-8888-4888-8888-888888888888"
RACE_ACCEPTOR_F = "99999999-9999-4999-8999-999999999999"
RACE_INVITER_F = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
TOKEN_ACCEPT_F = "K" * 43
TOKEN_ACCEPT_M = "L" * 43
TOKEN_RACE_F = "N" * 43
GOOD = "ACDEFGHJKLMN"
RACE_ONE = "BCDEFGHJKLMN"
RACE_TWO = "CDEFGHJKLMNP"
SWAP = "DEFGHJKLMNPQ"
FAIL_AFTER_INVITE = "EFGHJKLMNPQR"
FAIL_AFTER_USER = "FGHJKLMNPQRS"
FAIL_AFTER_COUPLE = "GHJKLMNPQRST"
EXPIRED = "JKLMNPQRSTUV"
SELF = "KLMNPQRSTUVW"
SPARE = "LMNPQRSTUVWX"
MALE = {"male", "m", "男", "男生", "男性"}
FEMALE = {"female", "f", "女", "女生", "女性"}
RECEIPT_SCHEMA = (
    "CREATE TABLE durable_accept_receipts ("
    "grant_hash TEXT PRIMARY KEY NOT NULL, "
    "invite_hash TEXT NOT NULL UNIQUE, "
    "actor_id TEXT NOT NULL, "
    "couple_id TEXT NOT NULL UNIQUE, "
    "partner_a_id TEXT NOT NULL, "
    "partner_b_id TEXT NOT NULL, "
    "operation TEXT NOT NULL CHECK(operation='couple.invite.accept'), "
    "worker_pid INTEGER NOT NULL, worker_generation INTEGER NOT NULL, "
    "result TEXT NOT NULL CHECK(result='ACCEPTED'), "
    "committed_at TEXT NOT NULL)"
)

def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None).isoformat()

class AtomicAcceptService(DurableRevokeService):
    def _initialize(self):
        super()._initialize()
        if self.mode != "OPEN":
            return
        # Rebuild only a BRAND NEW synthetic fixture table because P1C-8
        # historically checked status IN ('pending','revoked'). This is NOT
        # an alembic migration or any user data transformation.
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=rw",
                                     uri=True, timeout=4,
                                     isolation_level=None)) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute(
                    "ALTER TABLE users ADD COLUMN sex TEXT")
                db.execute(
                    "ALTER TABLE users ADD COLUMN "
                    "is_couple_linked INTEGER NOT NULL DEFAULT 0 "
                    "CHECK(is_couple_linked IN (0,1))")
                db.execute("ALTER TABLE couples ADD COLUMN linked_date TEXT")
                db.execute(
                    "CREATE TABLE couple_invites_new ("
                    "code_hash TEXT PRIMARY KEY, "
                    "inviter_user_id TEXT NOT NULL, "
                    "status TEXT NOT NULL CHECK(status IN "
                    "('pending','accepted','revoked')), "
                    "expires_at TEXT NOT NULL, "
                    "accepted_by_user_id TEXT, used_at TEXT)")
                db.execute(
                    "INSERT INTO couple_invites_new "
                    "(code_hash,inviter_user_id,status,expires_at) "
                    "SELECT code_hash,inviter_user_id,status,"
                    "'2099-01-01T00:00:00' FROM couple_invites")
                db.execute("DROP TABLE couple_invites")
                db.execute("ALTER TABLE couple_invites_new RENAME TO couple_invites")
                db.execute(RECEIPT_SCHEMA)
                users = [
                    (INVITER_M, "male"), (ACCEPTOR_F, "female"),
                    (INVITER_F, "female"), (ACCEPTOR_M, "male"),
                    (RACE_INVITER_M, "male"),
                    (RACE_ACCEPTOR_F, "female"),
                    (RACE_INVITER_F, "female"),
                ]
                db.executemany("INSERT INTO users(user_id,sex) VALUES (?,?)",
                               users)
                db.executemany(
                    "INSERT INTO auth_sessions "
                    "(token_hash,user_id,expires_at,revoked_at) "
                    "VALUES (?,?,?,NULL)",
                    [
                        (_sha(TOKEN_ACCEPT_F),ACCEPTOR_F,"2099-01-01T00:00:00"),
                        (_sha(TOKEN_ACCEPT_M),ACCEPTOR_M,"2099-01-01T00:00:00"),
                        (_sha(TOKEN_RACE_F),RACE_ACCEPTOR_F,"2099-01-01T00:00:00"),
                    ])
                invitations = [
                    (GOOD,INVITER_M), (RACE_ONE,RACE_INVITER_M),
                    (RACE_TWO,RACE_INVITER_F), (SWAP,INVITER_F),
                    (FAIL_AFTER_INVITE,INVITER_M),
                    (FAIL_AFTER_USER,INVITER_M),
                    (FAIL_AFTER_COUPLE,INVITER_M),
                    (EXPIRED,INVITER_M), (SELF,ACCEPTOR_F),
                    (SPARE,INVITER_M),
                ]
                db.executemany(
                    "INSERT INTO couple_invites "
                    "(code_hash,inviter_user_id,status,expires_at) "
                    "VALUES (?,?,'pending',?)",
                    [(_sha(code),owner,
                      "2000-01-01T00:00:00" if code==EXPIRED
                      else "2099-01-01T00:00:00")
                     for code,owner in invitations])
                db.commit()
            except BaseException:
                db.rollback()
                raise

    def _count(self):
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=rw",
                                     uri=True,timeout=4)) as db:
            if db.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
                raise Refused("P1C9C_SQLITE_INTEGRITY_DENIED")
            tables={x[0] for x in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if tables != {
                    "events","users","auth_sessions","couples",
                    "couple_invites","durable_revoke_receipts",
                    "durable_accept_receipts"}:
                raise Refused("P1C9C_EXACT_SYNTHETIC_SCHEMA_DENIED")
            return db.execute("SELECT count(*) FROM events").fetchone()[0]

    @staticmethod
    def _user_eligible(db, user_id):
        row=db.execute(
            "SELECT sex,is_couple_linked FROM users WHERE user_id=?",
            (user_id,)).fetchone()
        if row is None:
            raise Refused("P1C9C_USER_NOT_FOUND")
        if row[1]!=0:
            raise Refused("P1C9C_ALREADY_LINKED_FLAG")
        active=db.execute(
            "SELECT 1 FROM couples WHERE status='active' "
            "AND (partner_a_id=? OR partner_b_id=?) LIMIT 1",
            (user_id,user_id)).fetchone()
        if active is not None:
            raise Refused("P1C9C_ALREADY_IN_ACTIVE_COUPLE")
        return (row[0] or "").strip().lower()

    @staticmethod
    def _roles(inviter,acceptor,inviter_sex,acceptor_sex):
        if inviter_sex in MALE and acceptor_sex in FEMALE:
            return inviter,acceptor
        if inviter_sex in FEMALE and acceptor_sex in MALE:
            return acceptor,inviter
        return inviter,acceptor

    def _receipt(self,db,grant_hash,digest):
        row=db.execute(
            "SELECT invite_hash,actor_id,couple_id,partner_a_id,"
            "partner_b_id,operation,worker_pid,worker_generation,result "
            "FROM durable_accept_receipts WHERE grant_hash=?",
            (grant_hash,)).fetchone()
        if row is None:
            raise Refused("P1C9C_NO_COMMITTED_ACCEPT_RECEIPT")
        if row[0]!=digest or row[5]!=OP or row[8]!="ACCEPTED":
            raise Refused("P1C9C_RECEIPT_OPERATION_TARGET_MISMATCH")
        invite=db.execute(
            "SELECT status,accepted_by_user_id FROM couple_invites "
            "WHERE code_hash=?",(digest,)).fetchone()
        couple=db.execute(
            "SELECT partner_a_id,partner_b_id,status FROM couples "
            "WHERE couple_id=?",(row[2],)).fetchone()
        users=db.execute(
            "SELECT COUNT(*) FROM users WHERE "
            "user_id IN (?,?) AND is_couple_linked=1",
            (row[3],row[4])).fetchone()[0]
        if (invite!=("accepted",row[1]) or
                couple!=(row[3],row[4],"active") or users!=2 or
                row[3]==row[4]):
            raise Refused("P1C9C_RECEIPT_BUSINESS_STATE_MISMATCH")
        return {"couple_id":row[2],"partner_a_id":row[3],
                "partner_b_id":row[4],"status":"active"}

    def _trusted_read(self,identity,pid,generation,packet):
        if (identity!=self.supervisor_id or type(pid) is not int
                or pid<=0 or type(generation) is not int or generation<=0):
            raise Refused("P1C9C_SUPERVISOR_ONLY_RECEIPT")
        self._strict(packet,{"op","digest","auth_digest"})
        digest=_sha256_digest(packet["digest"],"P1C9C_BAD_TARGET_DIGEST")
        secret=_sha256_digest(packet["auth_digest"],"P1C9C_BAD_RECEIPT_GRANT")
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro",
                                     uri=True,timeout=4)) as db:
            value=self._receipt(db,_sha(secret),digest)
        return {"ok":True,"value":value,"durable":True}

    def _snapshot(self,identity,pid,generation,packet):
        if (identity!=self.supervisor_id or type(pid) is not int or pid<=0
                or type(generation) is not int or generation<=0):
            raise Refused("P1C9C_SNAPSHOT_SUPERVISOR_ONLY")
        self._strict(packet,{"op"})
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro",
                                     uri=True,timeout=4)) as db:
            counts={status:db.execute(
                "SELECT count(*) FROM couple_invites WHERE status=?",
                (status,)).fetchone()[0]
                for status in ("pending","accepted","revoked")}
            couples=db.execute(
                "SELECT count(*) FROM couples WHERE status='active'").fetchone()[0]
            linked=db.execute(
                "SELECT count(*) FROM users WHERE is_couple_linked=1").fetchone()[0]
            receipt=db.execute(
                "SELECT count(*) FROM durable_accept_receipts").fetchone()[0]
            return {"ok":True,"value":{
                "invitations":counts,"active_couples":couples,
                "linked_flags":linked,"accept_receipts":receipt,
                "mode":self.mode,
            }}

    def _issue_accept(self,identity,pid,generation,packet):
        self._supervisor_peer(identity,pid,generation)
        self._strict(packet,{"op","digest","auth_digest"})
        digest=_sha256_digest(packet["digest"],"P1C9C_BAD_ISSUE_TARGET")
        auth=_sha256_digest(packet["auth_digest"],"P1C9C_BAD_ISSUE_SESSION")
        now=time.monotonic()
        eligible=[key for key,expires in self._pending.items()
                  if key[2]==digest and expires>now]
        if len(eligible)!=1 or len(self._grants)>=12:
            raise Refused("P1C9C_NO_UNAMBIGUOUS_WORKER_INTENT")
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro",
                                     uri=True,timeout=4)) as db:
            actor=_authenticated_actor(db,auth)
            row=db.execute(
                "SELECT inviter_user_id,status,expires_at "
                "FROM couple_invites WHERE code_hash=?",
                (digest,)).fetchone()
            if row is None or row[1]!="pending" or row[2]<=utcnow():
                raise Refused("P1C9C_INVITE_EXPIRED_OR_UNAVAILABLE")
            if row[0]==actor:
                raise Refused("P1C9C_SELF_INVITE_DENIED")
            self._user_eligible(db,row[0])
            self._user_eligible(db,actor)
        token=secrets.token_hex(32)
        token_hash=_sha(token)
        if token_hash in self._grants:
            raise Refused("P1C9C_RANDOM_GRANT_COLLISION")
        worker=eligible[0]
        self._pending.pop(worker)
        self._grants[token_hash]={
            "pid":worker[0],"generation":worker[1],"digest":digest,
            "actor":actor,"auth_digest":auth,"op":OP,
            "expires":now+8.0,"used":False,
        }
        return {"ok":True,"value":token}

    def _accept(self,identity,pid,generation,packet):
        self._app_peer(identity,pid,generation)
        self._strict(packet,{"op","digest","auth_digest"})
        digest=_sha256_digest(packet["digest"],"P1C9C_ACCEPT_DIGEST_REQUIRED")
        token=_sha256_digest(packet["auth_digest"],"P1C9C_ACCEPT_GRANT_REQUIRED")
        grant_hash=_sha(token)
        grant=self._grants.get(grant_hash)
        if grant is None:
            raise Refused("P1C9C_NO_TRUSTED_ACCEPT_GRANT")
        if (grant["pid"]!=pid or grant["generation"]!=generation
                or grant["digest"]!=digest or grant["op"]!=OP):
            raise Refused("P1C9C_WORKER_OR_OPERATION_BINDING_MISMATCH")
        if grant["used"]:
            if (grant.get("committed_at_monotonic") is None or
                    time.monotonic()-grant["committed_at_monotonic"]>REPLAY_SECONDS):
                raise Refused("P1C9C_CONSUMED_GRANT_NO_REPLAY")
            with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro",
                                         uri=True,timeout=4)) as db:
                row=db.execute(
                    "SELECT actor_id,worker_pid,worker_generation "
                    "FROM durable_accept_receipts WHERE grant_hash=?",
                    (grant_hash,)).fetchone()
                if row!=(grant["actor"],pid,generation):
                    raise Refused("P1C9C_RECEIPT_PRINCIPAL_MISMATCH")
                value=self._receipt(db,grant_hash,digest)
            return {"ok":True,"value":value,"replayed":True}
        if time.monotonic()>=grant["expires"]:
            grant["used"]=True
            self._consumed.add(grant_hash)
            raise Refused("P1C9C_EXPIRED_GRANT")
        grant["used"]=True
        self._consumed.add(grant_hash)
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=rw",
                                     uri=True,timeout=4,
                                     isolation_level=None)) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                actor=_authenticated_actor(db,grant["auth_digest"])
                if actor!=grant["actor"]:
                    raise Refused("P1C9C_AUTH_ACTOR_CHANGED")
                row=db.execute(
                    "SELECT inviter_user_id,status,expires_at "
                    "FROM couple_invites WHERE code_hash=?",
                    (digest,)).fetchone()
                if (row is None or row[1]!="pending"
                        or row[2]<=utcnow()):
                    raise Refused("P1C9C_NO_LIVE_PENDING_INVITE")
                inviter=row[0]
                if inviter==actor:
                    raise Refused("P1C9C_CANNOT_ACCEPT_SELF_INVITE")
                sx_inviter=self._user_eligible(db,inviter)
                sx_acceptor=self._user_eligible(db,actor)
                a,b=self._roles(inviter,actor,sx_inviter,sx_acceptor)
                current=utcnow()
                result=db.execute(
                    "UPDATE couple_invites SET status='accepted',"
                    "accepted_by_user_id=?,used_at=? "
                    "WHERE code_hash=? AND status='pending' "
                    "AND expires_at>?",
                    (actor,current,digest,current))
                if result.rowcount!=1:
                    raise Refused("P1C9C_CONCURRENT_INVITE_CLAIM")
                if digest==_sha(FAIL_AFTER_INVITE):
                    raise Refused("P1C9C_FAULT_AFTER_INVITE_CLAIM")
                for index,uid in enumerate((a,b)):
                    result=db.execute(
                        "UPDATE users SET is_couple_linked=1 "
                        "WHERE user_id=? AND is_couple_linked=0",
                        (uid,))
                    if result.rowcount!=1:
                        raise Refused("P1C9C_CONCURRENT_USER_CLAIM")
                    if index==0 and digest==_sha(FAIL_AFTER_USER):
                        raise Refused("P1C9C_FAULT_AFTER_FIRST_USER")
                couple_id=str(uuid4())
                db.execute(
                    "INSERT INTO couples "
                    "(couple_id,partner_a_id,partner_b_id,status,linked_date) "
                    "VALUES (?,?,?,'active',?)",
                    (couple_id,a,b,current))
                if digest==_sha(FAIL_AFTER_COUPLE):
                    raise Refused("P1C9C_FAULT_AFTER_COUPLE_INSERT")
                db.execute(
                    "INSERT INTO durable_accept_receipts "
                    "(grant_hash,invite_hash,actor_id,couple_id,"
                    "partner_a_id,partner_b_id,operation,worker_pid,"
                    "worker_generation,result,committed_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,'ACCEPTED',?)",
                    (grant_hash,digest,actor,couple_id,a,b,OP,pid,
                     generation,current))
                db.commit()
            except BaseException:
                db.rollback()
                raise
        grant["committed_at_monotonic"]=time.monotonic()
        return {"ok":True,"value":{
            "couple_id":couple_id,"partner_a_id":a,
            "partner_b_id":b,"status":"active"},"replayed":False}

    def dispatch(self,identity,pid,packet,generation):
        op=packet["op"]
        if op=="p1c9c_enroll":
            self._strict(packet,{"op","digest"})
            return super().dispatch(identity,pid,{
                "op":"p1c9a_enroll","digest":packet["digest"]},generation)
        if op=="p1c9c_issue":
            return self._issue_accept(identity,pid,generation,packet)
        if op=="p1c9c_accept":
            return self._accept(identity,pid,generation,packet)
        if op=="p1c9c_receipt":
            return self._trusted_read(identity,pid,generation,packet)
        if op=="p1c9c_snapshot":
            return self._snapshot(identity,pid,generation,packet)
        return super().dispatch(identity,pid,packet,generation)


def run(argv):
    if len(argv)!=5:
        raise Refused("P1C9C_EXACT_CI_ONLY_ARGS")
    root,app,supervisor,service=argv[1:]
    if sys.platform.startswith("linux"):
        app,supervisor,service=int(app),int(supervisor),None
    elif sys.platform!="win32":
        raise Refused("P1C9C_UNSUPPORTED_OS")
    AtomicAcceptService(root,app,supervisor,service).serve()
    return 0


if __name__=="__main__":
    try:
        raise SystemExit(run(sys.argv))
    except (Refused,PeerError,sqlite3.Error,OSError,ValueError) as exc:
        print("P1C9C_TEST_SERVICE_FAIL="+str(exc)[:120],
              file=sys.stderr,flush=True)
        raise SystemExit(92)
