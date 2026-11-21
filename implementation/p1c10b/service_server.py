"""P1C-10B test-only HTTP request identity, persistence and trusted recovery.

The exact unchanged Main FastAPI accept route and original business service
still execute on NEW requests through the strict P1C10A SQLAlchemy adapter.
A separate synthetic issuer binds canonical HTTP Idempotency-Key digest,
session, target, native worker PID/generation and one-use grant. On the
authoritatively COMMITTED result, the SAME SQLite transaction stores an
HTTP-request receipt. Recovery uses a NEW worker capability; no bearer-only
or request-ID-only read/write. FENCE/restart LOCKOUT stays default-denied
for app reads/writes. Trusted supervisor may audit persisted results read-only.

Never production: issuer/handoff and ASGI replay branch are synthetic.
"""
from __future__ import annotations

from contextlib import closing
import secrets
import sqlite3
import sys
import time

from p1c10a_base_server import (
    OriginalMainAcceptService, AtomicAcceptService, Refused, PeerError,
    _sha, _sha256_digest, _authenticated_actor, OP, utcnow,
    REPLAY_SECONDS, FAIL_AFTER_INVITE, FAIL_AFTER_USER,
    FAIL_AFTER_COUPLE,
)

SCHEMA=(
    "CREATE TABLE durable_http_accept_requests ("
    "request_hash TEXT PRIMARY KEY NOT NULL,"
    "invite_hash TEXT NOT NULL UNIQUE,"
    "actor_id TEXT NOT NULL,"
    "bearer_digest TEXT NOT NULL,"
    "grant_hash TEXT NOT NULL UNIQUE,"
    "couple_id TEXT NOT NULL UNIQUE,"
    "partner_a_id TEXT NOT NULL,"
    "partner_b_id TEXT NOT NULL,"
    "operation TEXT NOT NULL CHECK(operation='couple.invite.accept'),"
    "result TEXT NOT NULL CHECK(result='COMMITTED'),"
    "committed_at TEXT NOT NULL)"
)

class DurableHttpAcceptService(OriginalMainAcceptService):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self._scopes={}
        self._inflight={}

    @staticmethod
    def _upgrade_fixture(db):
        # Called only on the brand-new disposable P1C9C fixture. NO 0009.
        AtomicAcceptService._upgrade_fixture(db)
        db.execute(SCHEMA)
        db.commit()

    def _count(self):
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro",
                                     uri=True,timeout=4)) as db:
            if db.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
                raise Refused("P1C10B_DB_INTEGRITY_DENIED")
            tables={r[0] for r in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            expected={"events","users","auth_sessions","couples",
                      "couple_invites","durable_revoke_receipts",
                      "durable_accept_receipts","durable_http_accept_requests"}
            if tables!=expected:
                raise Refused("P1C10B_EXACT_TEMP_SCHEMA_DENIED")
            return db.execute("SELECT count(*) FROM events").fetchone()[0]

    def _stored(self,db,request_hash,invite_digest,actor,auth_digest):
        row=db.execute(
            "SELECT invite_hash,actor_id,bearer_digest,grant_hash,"
            "couple_id,partner_a_id,partner_b_id,operation,result "
            "FROM durable_http_accept_requests WHERE request_hash=?",
            (request_hash,)).fetchone()
        if row is None:
            return None
        if (row[0]!=invite_digest or row[1]!=actor or
                row[2]!=auth_digest or row[7]!=OP or
                row[8]!="COMMITTED"):
            raise Refused("P1C10B_REQUEST_KEY_PRINCIPAL_TARGET_CONFLICT")
        value=self._receipt(db,row[3],invite_digest)
        if value!={"couple_id":row[4],"partner_a_id":row[5],
                   "partner_b_id":row[6],"status":"active"}:
            raise Refused("P1C10B_HTTP_RECEIPT_CORRUPTED")
        return value

    def _bind_request(self,identity,pid,generation,packet):
        self._supervisor_peer(identity,pid,generation)
        self._strict(packet,{"op","digest","auth_digest"})
        target=_sha256_digest(packet["digest"],"P1C10B_BAD_REQUEST_TARGET")
        request_hash=_sha256_digest(
            packet["auth_digest"],"P1C10B_BAD_IDEMPOTENCY_HASH")
        key=(pid,generation,target)
        now=time.monotonic()
        for k,(h,t) in list(self._scopes.items()):
            if t<=now:
                self._scopes.pop(k,None)
        if len(self._scopes)>=12 or key in self._scopes:
            raise Refused("P1C10B_SCOPE_CONFLICT_OR_CAP")
        self._scopes[key]=(request_hash,now+5.0)
        return {"ok":True,"value":"BOUND"}

    def _issue_http(self,identity,pid,generation,packet):
        self._supervisor_peer(identity,pid,generation)
        self._strict(packet,{"op","digest","auth_digest"})
        target=_sha256_digest(packet["digest"],"P1C10B_BAD_ISSUE_TARGET")
        auth=_sha256_digest(packet["auth_digest"],"P1C10B_BAD_ISSUE_AUTH")
        key=(pid,generation,target)
        scoped=self._scopes.pop(key,None)
        if scoped is None or scoped[1]<=time.monotonic():
            raise Refused("P1C10B_NO_LIVE_TRUSTED_REQUEST_BINDING")
        request_hash=scoped[0]
        eligible=[worker for worker,expires in self._pending.items()
                  if worker[2]==target and expires>time.monotonic()]
        if len(eligible)!=1:
            raise Refused("P1C10B_NO_UNAMBIGUOUS_CURRENT_OS_WORKER")
        active=self._inflight.get(request_hash)
        if active is not None:
            old=self._grants.get(active)
            if (old is not None and not old["used"] and
                    time.monotonic()<old["expires"]):
                raise Refused("P1C10B_LIVE_REQUEST_ALREADY_ISSUED")
            self._inflight.pop(request_hash,None)
        if len(self._grants)>=12:
            raise Refused("P1C10B_GRANT_CAP_DENIED")
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro",
                                     uri=True,timeout=4)) as db:
            actor=_authenticated_actor(db,auth)
            row=db.execute(
                "SELECT invite_hash,actor_id,bearer_digest FROM "
                "durable_http_accept_requests WHERE request_hash=?",
                (request_hash,)).fetchone()
            if row is not None:
                value=self._stored(db,request_hash,target,actor,auth)
                kind="replay"
            else:
                invitation=db.execute(
                    "SELECT inviter_user_id,status,expires_at FROM "
                    "couple_invites WHERE code_hash=?",
                    (target,)).fetchone()
                if (invitation is None or invitation[1]!="pending"
                        or invitation[2]<=utcnow()
                        or invitation[0]==actor):
                    raise Refused("P1C10B_NEW_INVITE_UNAVAILABLE")
                self._user_eligible(db,invitation[0])
                self._user_eligible(db,actor)
                kind="new"
        if kind=="new":
            result=super()._issue_main(identity,pid,generation,{
                "op":"p1c10a_issue","digest":target,"auth_digest":auth})
            if result.get("ok") is not True:
                raise Refused("P1C10B_ORIGINAL_ISSUE_FAILED")
            token=result["value"]["grant"]
            couple_id=result["value"]["reserved_couple_id"]
        else:
            # Fresh grant belongs to the *new* kernel PID/generation, not
            # the original worker (which may have already exited).
            worker=eligible[0]
            self._pending.pop(worker,None)
            token=secrets.token_hex(32)
            if _sha(token) in self._grants:
                raise Refused("P1C10B_RANDOM_GRANT_COLLISION")
            couple_id=value["couple_id"]
            self._grants[_sha(token)]={
                "pid":worker[0],"generation":worker[1],"digest":target,
                "actor":actor,"auth_digest":auth,"op":OP,
                "expires":time.monotonic()+8.0,"used":False,
                "route":"original_main","reserved_couple_id":couple_id,
            }
        grant=self._grants[_sha(token)]
        grant["http_kind"]=kind
        grant["http_request_hash"]=request_hash
        self._inflight[request_hash]=_sha(token)
        return {"ok":True,"value":{
            "grant":token,"reserved_couple_id":couple_id,"kind":kind}}

    def _view_http(self,identity,pid,generation,packet):
        self._app_peer(identity,pid,generation)
        self._strict(packet,{"op","digest","auth_digest"})
        token=_sha256_digest(packet["auth_digest"],"P1C10B_VIEW_GRANT_REQUIRED")
        grant=self._grants.get(_sha(token))
        if grant is None or grant.get("http_kind")!="new":
            raise Refused("P1C10B_ONLY_NEW_REQUEST_CAN_PREVIEW")
        return super()._view(identity,pid,generation,{
            "op":"p1c10a_view","digest":packet["digest"],
            "auth_digest":token,
        })

    def _commit_http(self,identity,pid,generation,packet):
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
        if (grant.get("route")!="original_main" or
                grant.get("http_kind")!="new" or
                type(grant.get("http_request_hash")) is not str or
                type(grant.get("reserved_couple_id")) is not str):
            raise Refused("P1C10A_UNTRUSTED_ROUTE_GRANT")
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
                if db.execute(
                    "SELECT 1 FROM durable_http_accept_requests "
                    "WHERE request_hash=?",
                    (grant["http_request_hash"],)).fetchone():
                    raise Refused("P1C10B_DUPLICATE_REQUEST_CANNOT_WRITE")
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
                couple_id=grant["reserved_couple_id"]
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
                db.execute(
                    "INSERT INTO durable_http_accept_requests "
                    "(request_hash,invite_hash,actor_id,bearer_digest,"
                    "grant_hash,couple_id,partner_a_id,partner_b_id,"
                    "operation,result,committed_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,'COMMITTED',?)",
                    (grant["http_request_hash"],digest,actor,
                     grant["auth_digest"],grant_hash,couple_id,a,b,OP,
                     current))
                db.commit()
            except BaseException:
                db.rollback()
                raise
        grant["committed_at_monotonic"]=time.monotonic()
        return {"ok":True,"value":{
            "couple_id":couple_id,"partner_a_id":a,
            "partner_b_id":b,"status":"active"},"replayed":False}


    def _recover_http(self,identity,pid,generation,packet):
        self._app_peer(identity,pid,generation)
        self._strict(packet,{"op","digest","auth_digest"})
        # For replay, the packet digest is the ORIGINAL bearer digest,
        # not an app-supplied target. Grant already pins the invite target.
        # This enforces bearer/session binding with the existing 3-field
        # native IPC protocol; wrong-bearer probes do not consume grants.
        bearer=_sha256_digest(packet["digest"],"P1C10B_REPLAY_BEARER_DIGEST")
        token=_sha256_digest(packet["auth_digest"],"P1C10B_RECOVER_GRANT")
        key=_sha(token)
        grant=self._grants.get(key)
        if (grant is None or grant.get("http_kind")!="replay" or
                grant.get("route")!="original_main" or
                grant["pid"]!=pid or grant["generation"]!=generation or
                grant["auth_digest"]!=bearer or grant["op"]!=OP or
                grant["used"] or time.monotonic()>=grant["expires"]):
            raise Refused("P1C10B_REPLAY_GRANT_INVALID_OR_EXPIRED")
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro",
                                     uri=True,timeout=4)) as db:
            actor=_authenticated_actor(db,grant["auth_digest"])
            if actor!=grant["actor"]:
                raise Refused("P1C10B_REPLAY_AUTH_CHANGED")
            value=self._stored(
                db,grant["http_request_hash"],grant["digest"],actor,
                grant["auth_digest"])
            if value is None:
                raise Refused("P1C10B_NO_COMMITTED_REQUEST")
        grant["used"]=True
        self._consumed.add(key)
        return {"ok":True,"value":value,"replayed":True,"actor_id":actor}

    def _supervisor_http_read(self,identity,pid,generation,packet):
        # Read-only historical reconciliation is allowed in FENCE/LOCKOUT
        # only to the actual kernel-attested SUPERVISOR, never the app.
        if (identity!=self.supervisor_id or type(pid) is not int or
                pid<=0 or type(generation) is not int or generation<=0):
            raise Refused("P1C10B_SUPERVISOR_RECEIPT_ONLY")
        self._strict(packet,{"op","digest","auth_digest"})
        request_hash=_sha256_digest(packet["digest"],"P1C10B_READ_REQUEST")
        bearer=_sha256_digest(packet["auth_digest"],"P1C10B_READ_SESSION")
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro",
                                     uri=True,timeout=4)) as db:
            actor=_authenticated_actor(db,bearer)
            row=db.execute(
                "SELECT invite_hash FROM durable_http_accept_requests "
                "WHERE request_hash=?",(request_hash,)).fetchone()
            if row is None:
                return {"ok":True,"value":{"state":"ABSENT"}}
            value=self._stored(db,request_hash,row[0],actor,bearer)
        return {"ok":True,"value":{"state":"COMMITTED","result":value}}

    def _http_snapshot(self,identity,pid,generation,packet):
        if (identity!=self.supervisor_id or type(pid) is not int or
                pid<=0 or type(generation) is not int or generation<=0):
            raise Refused("P1C10B_SNAPSHOT_SUPERVISOR_ONLY")
        self._strict(packet,{"op"})
        base=super()._snapshot(identity,pid,generation,
                               {"op":"p1c9c_snapshot"})
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro",
                                     uri=True,timeout=4)) as db:
            receipts=db.execute(
                "SELECT COUNT(*) FROM durable_http_accept_requests"
            ).fetchone()[0]
        return {"ok":True,"value":dict(base["value"],
                                        http_request_receipts=receipts)}

    def dispatch(self,identity,pid,packet,generation):
        op=packet["op"]
        if op in ("p1c10a_issue","p1c10a_view","p1c10a_commit",
                  "p1c9c_issue","p1c9c_accept"):
            raise Refused("P1C10B_LEGACY_UNSCOPED_WRITE_DISABLED")
        if op=="p1c10b_bind":
            return self._bind_request(identity,pid,generation,packet)
        if op=="p1c10b_issue":
            return self._issue_http(identity,pid,generation,packet)
        if op=="p1c10b_view":
            return self._view_http(identity,pid,generation,packet)
        if op=="p1c10b_commit":
            return self._commit_http(identity,pid,generation,packet)
        if op=="p1c10b_recover":
            return self._recover_http(identity,pid,generation,packet)
        if op=="p1c10b_read":
            return self._supervisor_http_read(identity,pid,generation,packet)
        if op=="p1c10b_snapshot":
            return self._http_snapshot(identity,pid,generation,packet)
        return super().dispatch(identity,pid,packet,generation)

def run(argv):
    if len(argv)!=5:
        raise Refused("P1C10B_EXACT_DISPOSABLE_LAB_ARGS")
    root,app,supervisor,service=argv[1:]
    if sys.platform.startswith("linux"):
        app,supervisor,service=int(app),int(supervisor),None
    elif sys.platform!="win32":
        raise Refused("P1C10B_UNSUPPORTED_OS")
    DurableHttpAcceptService(root,app,supervisor,service).serve()
    return 0

if __name__=="__main__":
    try:
        raise SystemExit(run(sys.argv))
    except (Refused,PeerError,sqlite3.Error,OSError,ValueError) as exc:
        print("P1C10B_ISOLATED_SERVICE_FAIL="+str(exc)[:125],
              file=sys.stderr,flush=True)
        raise SystemExit(92)
