"""P1C-10A test-only service: original Main FastAPI acceptance via strict ORM adapter.

Extends P1C-9C in the disposable CI-only OS account and SQLite DB. The
original Main accept_couple_invite() runs in the app actor; this service
revalidates all business checks and commits the authoritative four-table
transaction. The service reserves the immutable CoupleResult UUID when the
trusted supervisor issues a worker-bound grant because original Main builds
CoupleResult BEFORE exiting its outer transaction.

No production route, admission, migration, original business code or real DB
is altered. No generic SQL or ORM tunnel. Synthetic trusted issuer only.
"""
from __future__ import annotations
from contextlib import closing
import sqlite3
import sys
import time
from uuid import uuid4,uuid5,NAMESPACE_URL

from p1c9c_base_server import (
    AtomicAcceptService, Refused, _sha, _sha256_digest, _authenticated_actor,
    OP, REPLAY_SECONDS, utcnow, FAIL_AFTER_INVITE, FAIL_AFTER_USER,
    FAIL_AFTER_COUPLE
)
from native_transport import PeerError

class OriginalMainAcceptService(AtomicAcceptService):
    def _issue_main(self,identity,pid,generation,packet):
        self._supervisor_peer(identity,pid,generation)
        self._strict(packet,{"op","digest","auth_digest"})
        result=self._issue_accept(identity,pid,generation,{
            "op":"p1c9c_issue","digest":packet["digest"],
            "auth_digest":packet["auth_digest"],
        })
        if result.get("ok") is not True:
            raise Refused("P1C10A_TRUSTED_ISSUER_DENIED")
        token=result["value"]
        registry=self._grants[_sha(token)]
        registry["route"]="original_main"
        registry["reserved_couple_id"]=str(uuid4())
        return {"ok":True,"value":{
            "grant":token,
            "reserved_couple_id":registry["reserved_couple_id"],
        }}

    def _view(self,identity,pid,generation,packet):
        self._app_peer(identity,pid,generation)
        self._strict(packet,{"op","digest","auth_digest","bearer_digest"})
        digest=_sha256_digest(packet["digest"],"P1C10A_TARGET_REQUIRED")
        token=_sha256_digest(packet["auth_digest"],"P1C10A_GRANT_REQUIRED")
        bearer=_sha256_digest(packet["bearer_digest"],"P1C10A_BEARER_REQUIRED")
        grant=self._grants.get(_sha(token))
        if (grant is None or grant.get("route")!="original_main" or
                grant["pid"]!=pid or grant["generation"]!=generation or
                grant["digest"]!=digest or grant["op"]!=OP or grant["used"] or
                grant["auth_digest"]!=bearer or
                time.monotonic()>=grant["expires"]):
            raise Refused("P1C10A_VIEW_WORKER_SESSION_TARGET_NOT_AUTHORIZED")
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro",
                                     uri=True,timeout=4)) as db:
            actor=_authenticated_actor(db,grant["auth_digest"])
            if actor!=grant["actor"]:
                raise Refused("P1C10A_ISSUED_ACTOR_CHANGED")
            invite=db.execute(
                "SELECT inviter_user_id,status,expires_at,accepted_by_user_id "
                "FROM couple_invites WHERE code_hash=?",
                (digest,)).fetchone()
            if invite is None:
                raise Refused("P1C10A_NOT_FOUND_IN_FIXTURE")
            inviter=invite[0]
            if inviter==actor:
                raise Refused("P1C10A_SELF_ACCEPT_DENIED")
            users={}
            for user_id in (inviter,actor):
                row=db.execute(
                    "SELECT sex,is_couple_linked FROM users WHERE user_id=?",
                    (user_id,)).fetchone()
                if row is None:
                    raise Refused("P1C10A_UNKNOWN_USER")
                active=db.execute(
                    "SELECT couple_id FROM couples WHERE status='active' "
                    "AND (partner_a_id=? OR partner_b_id=?) LIMIT 1",
                    (user_id,user_id)).fetchone()
                users[user_id]={
                    "user_id":user_id,"sex":row[0],
                    "is_couple_linked":row[1]==1,
                    "active_couple_id":active[0] if active else None,
                }
        return {"ok":True,"value":{
            "actor":actor,
            "digest":digest,
            "invite":{
                "invite_id":str(uuid5(NAMESPACE_URL,"P1C10A:"+digest)),
                "code_hash":digest,
                "inviter_user_id":inviter,
                "status":invite[1],
                "expires_at":invite[2],
                "accepted_by_user_id":invite[3],
            },
            "users":users,
            "reserved_couple_id":grant["reserved_couple_id"],
        }}

    def _commit(self,identity,pid,generation,packet):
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
        # Disable the older P1C-9C unreserved accept entrypoints in this
        # derived lab to prevent writing a couple with an unrelated UUID.
        if op in ("p1c9c_issue","p1c9c_accept"):
            raise Refused("P1C10A_OLD_UNRESERVED_ACCEPT_DENIED")
        if op=="p1c10a_issue":
            return self._issue_main(identity,pid,generation,packet)
        if op=="p1c10a_view":
            return self._view(identity,pid,generation,packet)
        if op=="p1c10a_commit":
            return self._commit(identity,pid,generation,packet)
        return super().dispatch(identity,pid,packet,generation)


def run(argv):
    if len(argv)!=5:
        raise Refused("P1C10A_EXACT_DISPOSABLE_ARGS")
    root,app,supervisor,service=argv[1:]
    if sys.platform.startswith("linux"):
        app,supervisor,service=int(app),int(supervisor),None
    elif sys.platform!="win32":
        raise Refused("P1C10A_UNSUPPORTED_OS")
    OriginalMainAcceptService(root,app,supervisor,service).serve()
    return 0

if __name__=="__main__":
    try:
        raise SystemExit(run(sys.argv))
    except (Refused,PeerError,sqlite3.Error,OSError,ValueError) as exc:
        print("P1C10A_DISPOSABLE_SERVICE_FAIL="+str(exc)[:125],
              file=sys.stderr,flush=True)
        raise SystemExit(92)
