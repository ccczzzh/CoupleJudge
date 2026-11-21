"""Actual unchanged Main HTTP acceptance and new-worker idempotent replay.

NEW requests execute original FastAPI accept endpoint AND unchanged
accept_couple_invite() with a strict P1C10A-derived Session. Already
COMMITTED request keys are intercepted only in disposable ASGI test scope:
run original get_current_user_id to reauthenticate, then a service-side
current-worker grant verifies the same bearer digest and durable receipt.
No real Main route/middleware is patched. All values are synthetic.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch
from uuid import UUID,uuid4

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"backend"))
sys.path.insert(0,str(ROOT))
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select
from app import database,dependencies,main,maintenance_admission as admission
from app.models import User
from app.schemas.couples import CoupleResult
from native_transport import request,endpoint_for,PeerError
from orm_adapter import session_factory,request_accept_context

GOOD="ACDEFGHJKLMN"
FAIL_INVITE="EFGHJKLMNPQR"
FAIL_USER="FGHJKLMNPQRS"
FAIL_COUPLE="GHJKLMNPQRST"
SPARE="LMNPQRSTUVWX"
CODES=(GOOD,FAIL_INVITE,FAIL_USER,FAIL_COUPLE,SPARE)
TOKEN_F="K"*43
TOKEN_M="L"*43
KEYS={
    GOOD:"a1111111-1111-4111-8111-111111111111",
    FAIL_INVITE:"b1111111-1111-4111-8111-111111111111",
    FAIL_USER:"c1111111-1111-4111-8111-111111111111",
    FAIL_COUPLE:"d1111111-1111-4111-8111-111111111111",
    SPARE:"e1111111-1111-4111-8111-111111111111",
}
ACCEPTOR="55555555-5555-4555-8555-555555555555"
INVITER="44444444-4444-4444-8444-444444444444"

def digest(value):return sha256(value.encode("ascii")).hexdigest()
def rpc(packet):return request(endpoint_for(ROOT),packet,timeout=5)

def check(name,condition):
    if condition is not True:
        raise RuntimeError("P1C10B_ACTOR_ASSERTION_"+name)

def emit(name,value):
    with (ROOT/"signals"/name).open("x",encoding="utf8") as f:
        json.dump(value,f,sort_keys=True)
        f.flush();os.fsync(f.fileno())

def await_json(name,timeout=30):
    file=ROOT/"signals"/name
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        if file.is_file() and not file.is_symlink():
            return json.loads(file.read_text(encoding="utf8"))
        time.sleep(.07)
    raise RuntimeError("P1C10B_SYNTHETIC_SUPERVISOR_HANDOFF_TIMEOUT")

def valid_request_key(value):
    if type(value) is not str or len(value)!=36:
        return False
    try:parsed=UUID(value)
    except (TypeError,ValueError,AttributeError):return False
    return parsed.version==4 and str(parsed)==value

class _DisposableScopedReplay:
    """Test-only ASGI ingress; not a production request issuer or middleware."""
    def __init__(self,app,grants):
        self.app=app
        self.grants=grants

    async def __call__(self,scope,receive,send):
        if (scope["type"]!="http" or
                scope.get("path")!="/api/v1/couples/invites/accept"):
            return await self.app(scope,receive,send)
        data=[]
        total=0
        while True:
            packet=await receive()
            if packet.get("type")!="http.request":
                raise RuntimeError("P1C10B_BAD_ASGI_BODY_EVENT")
            b=packet.get("body",b"")
            total+=len(b)
            if total>4096:
                raise RuntimeError("P1C10B_HTTP_BODY_TOO_LONG")
            data.append(b)
            if not packet.get("more_body",False):break
        body=b"".join(data)
        headers=scope.get("headers",())
        bearer_headers=[v for k,v in headers
                        if k.lower()==b"authorization"]
        key_headers=[v for k,v in headers
                     if k.lower()==b"idempotency-key"]
        ctx=None
        lookup=None
        token_value=None
        try:
            payload=json.loads(body)
            code=payload.get("code")
            if (type(payload) is dict and set(payload)=={"code"} and
                    type(code) is str and len(code)==12 and
                    len(bearer_headers)==1 and
                    bearer_headers[0].startswith(b"Bearer ") and
                    len(bearer_headers[0][7:])==43 and
                    len(key_headers)==1):
                key=key_headers[0].decode("ascii")
                if valid_request_key(key):
                    lookup=self.grants.get(code)
                    if lookup is not None and lookup["request_key"]==key:
                        token_value=bearer_headers[0][7:].decode("ascii")
                        if (len(lookup["grant"])==64 and
                                lookup["kind"] in ("new","replay")):
                            ctx={
                                "digest":digest(code.upper()),
                                "auth_digest":digest(token_value),
                                "grant":lookup["grant"],
                            }
        except (UnicodeError,TypeError,KeyError,ValueError,AttributeError):
            ctx=None
        if ctx is not None and lookup["kind"]=="replay":
            # The actual original Main auth dependency executes again
            # for every replay. It is NOT sufficient on its own: service
            # separately verifies native UID/PID/generation, bearer/session
            # hash, exact request key, target and durable business state.
            try:
                verified_user=dependencies.get_current_user_id(token_value)
            except HTTPException:
                pass  # Original app will render its own 401/503.
            else:
                try:
                    answer=rpc({
                        "op":"p1c10b_recover",
                        "digest":ctx["auth_digest"],
                        "auth_digest":ctx["grant"],
                    })
                    if (answer.get("ok") is True and
                            answer.get("replayed") is True and
                            answer.get("actor_id")==str(verified_user) and
                            answer.get("value",{}).get("couple_id")==
                                lookup["reserved_couple_id"]):
                        result=CoupleResult.model_validate(
                            answer["value"]).model_dump_json().encode("utf8")
                        await send({
                            "type":"http.response.start","status":200,
                            "headers":[(b"content-type",b"application/json"),
                                       (b"content-length",
                                        str(len(result)).encode("ascii"))],
                        })
                        return await send({
                            "type":"http.response.body","body":result,
                            "more_body":False})
                except (PeerError,OSError,ValueError,KeyError,TypeError):
                    pass
                # Never let the original route reinterpret the consumed
                # invitation as a *new* request and accidentally write.
                fail='{"detail":"独立数据库服务拒绝操作"}'.encode("utf8")
                await send({
                    "type":"http.response.start","status":503,
                    "headers":[(b"content-type",b"application/json"),
                               (b"content-length",
                                str(len(fail)).encode("ascii"))],
                })
                return await send({
                    "type":"http.response.body","body":fail,
                    "more_body":False})

        async def replay_body():
            if replay_body.first:
                replay_body.first=False
                return {"type":"http.request","body":body,
                        "more_body":False}
            return await receive()
        replay_body.first=True
        mark=request_accept_context.set(ctx)
        try:
            return await self.app(scope,replay_body,send)
        finally:
            request_accept_context.reset(mark)

def actor():
    if (not ROOT.name.startswith("BTWN_P1C6_") or
            len(sys.argv)!=2 or sys.argv[1]!="--actor"):
        raise RuntimeError("P1C10B_DISPOSABLE_ACTOR_ONLY")
    recovery=(ROOT/"signals"/"p1c10b.first.done.json").is_file()
    codes=(GOOD,) if recovery else CODES
    enroll_codes=(GOOD,SPARE) if recovery else CODES
    for code in enroll_codes:
        answer=rpc({"op":"p1c9c_enroll","digest":digest(code)})
        check("NATIVE_ENROLL_"+code,
              answer=={"ok":True,"value":"ENROLLED"})
    if not recovery:
        forbidden=[
            {"op":"p1c10b_issue","digest":digest(GOOD),
             "auth_digest":digest(TOKEN_F)},
            {"op":"p1c10b_bind","digest":digest(GOOD),
             "auth_digest":digest(KEYS[GOOD])},
            {"op":"p1c10a_issue","digest":digest(GOOD),
             "auth_digest":digest(TOKEN_F)},
            {"op":"sql","sql":"DELETE FROM couples"},
            {"op":"p1c10b_recover","digest":digest(TOKEN_F),
             "auth_digest":"f"*64},
            {"op":"p1c10b_read","digest":digest(KEYS[GOOD]),
             "auth_digest":digest(TOKEN_F)},
        ]
        check("NO_APP_SELF_ISSUE_OR_LEGACY_SQL",
              all(rpc(x).get("ok") is False for x in forbidden))
        try:fd=os.open(ROOT/"vault"/"SERVICE_ONLY.sqlite3",os.O_RDWR)
        except PermissionError: vault_denied=True
        else:os.close(fd);vault_denied=False
        check("OS_VAULT_DENY",vault_denied)
    emit("p1c10b.recovery.enrolled.json" if recovery
         else "p1c10b.first.enrolled.json",{
             "pid":os.getpid(),"true_kernel_enrolled":True,
             "phase":"replay" if recovery else "new",
         })
    handoff=await_json("p1c10b.grants.recovery.json" if recovery
                       else "p1c10b.grants.first.json")
    if set(handoff)!=set(codes):
        raise RuntimeError("P1C10B_ISSUER_SCOPE_SET_MISMATCH")
    for code,value in handoff.items():
        if (set(value)!={"grant","kind","reserved_couple_id","request_key"}
                or type(value["grant"]) is not str
                or len(value["grant"])!=64
                or not valid_request_key(value["request_key"])
                or value["request_key"]!=KEYS[code]):
            raise RuntimeError("P1C10B_UNTRUSTED_GRANT_HANDOFF_SHAPE")
    if not recovery:
        # Cross-PID theft of one fresh grant (same app OS account).
        probe=subprocess.run([
            sys.executable,"-B",str(ROOT/"grant_probe.py"),
            str(ROOT),digest(GOOD)],input=handoff[GOOD]["grant"],
            text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            timeout=12,check=False)
        check("CROSS_PID_GRANT_THEFT_DENIED",
              probe.returncode==0 and
              probe.stdout.strip()=="DENIED")
    events=[];leases=[]
    def issue(role):
        if role not in ("auth","api"):
            raise admission._unavailable()
        lease=admission.AdmissionGrant(
            role,os.getpid(),"a"*24,str(uuid4()).replace("-",""))
        leases.append(lease);events.append("acquire:"+role)
        return lease
    def release(lease):
        if lease not in leases:
            raise RuntimeError("P1C10B_UNKNOWN_DISPOSABLE_LEASE")
        leases.remove(lease);events.append("release:"+lease.role)
    def verify(lease):
        if lease not in leases:
            raise admission._unavailable()
    factory=session_factory(ROOT,events)
    with patch.object(admission,"_acquire_from_coordinator",side_effect=issue), \
         patch.object(admission,"_release_to_coordinator",side_effect=release), \
         patch.object(admission,"_verify_with_coordinator",side_effect=verify), \
         patch.object(admission,"readiness",return_value=None), \
         patch.object(database,"_session_factory",return_value=factory), \
         patch.object(dependencies,"_session_factory",return_value=factory), \
         patch.object(database,"create_engine",side_effect=AssertionError(
             "P1C10B_REAL_PRODUCTION_ENGINE_FORBIDDEN")):
        with TestClient(_DisposableScopedReplay(main.app,handoff),
                        raise_server_exceptions=False) as client:
            def accept(code,token=TOKEN_F,key=None,body=None):
                headers={}
                if token:
                    headers["Authorization"]="Bearer "+token
                if key is not False:
                    headers["Idempotency-Key"]=(
                        KEYS.get(code,"f1111111-1111-4111-8111-111111111111")
                        if key is None else key)
                return client.post("/api/v1/couples/invites/accept",
                                   headers=headers,
                                   json=body if body is not None
                                       else {"code":code})
            if not recovery:
                check("ORIGINAL_MAIN_AUTH_401",
                      accept(GOOD,None).status_code==401 and
                      accept(GOOD,"Z"*43).status_code==401)
                check("MAIN_PYDANTIC_EXTRA_422",
                      accept(GOOD,body={"code":GOOD,
                                        "user_id":ACCEPTOR}).status_code==422)
                check("MISSING_KEY_CANNOT_WRITE",
                      accept(GOOD,key=False).status_code==503)
                check("WRONG_SESSION_CANNOT_USE_GRANT",
                      accept(GOOD,TOKEN_M).status_code==503)
                error_status={}
                for code in (FAIL_INVITE,FAIL_USER,FAIL_COUPLE):
                    error_status[code]=accept(code).status_code
                check("THREE_SERVICE_PRECOMMIT_FAULTS_DENIED",
                      all(x==503 for x in error_status.values()))
                good=accept(GOOD)
                if good.status_code!=200:
                    # CI-only error and operation markers; do not expose
                    # bearer, idempotency key, or raw one-time grant.
                    view=rpc({
                        "op":"p1c10b_view","digest":digest(GOOD),
                        "auth_digest":handoff[GOOD]["grant"]})
                    raise RuntimeError(
                        "P1C10B_ORIGINAL_HTTP_NOT_200_"+
                        str(good.status_code)+":body="+good.text[:130]+
                        ":view="+str(view.get("error","ok"))[:100]+
                        ":events="+repr(events[-25:]))
                result=good.json()
                check("ORIGINAL_RESPONSE_MATCHES_SERVICE_ID",
                      result=={
                          "couple_id":handoff[GOOD]["reserved_couple_id"],
                          "partner_a_id":INVITER,"partner_b_id":ACCEPTOR,
                          "status":"active"})
                check("ORIGINAL_MAIN_SERVICE_EXECUTED",
                      all(x in events for x in (
                          "typed-auth-query","typed-user-exists",
                          "p1c10a-original-outer-begin",
                          "p1c10a-original-begin-nested",
                          "p1c10a-original-invite-conditional-update",
                          "p1c10a-original-user-conditional-update",
                          "p1c10a-original-couple-flush",
                          "p1c10a-original-outer-service-atomic-commit")))
                check("ORIGINAL_MAIN_GET_COUPLE_AFTER_ACCEPT",
                      client.get("/api/v1/couples/me",headers={
                          "Authorization":"Bearer "+TOKEN_F}).status_code==200)
                check("NO_SESSION_LEASE_LEAK",not leases)
                # The *client's* delivered response is deliberately
                # discarded. This models response uncertainty, NOT an
                # actual network packet-drop or power-failure.
                del good
                emit("p1c10b.first.done.json",{
                    "original_main_200":True,
                    "original_main_business_executed":True,
                    "three_faults_503":True,
                    "client_discarded_success_reply":True,
                    "result_oracle":result,
                    "pid":os.getpid(),
                    "vault_denied":vault_denied,
                    "wrong_session_denied":True,
                    "app_receipt_denied":True,
                })
            else:
                check("NEW_WORKER_ORIGINAL_AUTH_401",
                      accept(GOOD,None).status_code==401)
                check("REPLAY_WRONG_BEARER_DENIED",
                      accept(GOOD,TOKEN_M).status_code==503)
                check("REPLAY_DIFFERENT_KEY_DENIED",
                      accept(GOOD,key=KEYS[SPARE]).status_code==503)
                good=accept(GOOD)
                check("EXACT_REQUEST_REPLAY_200",good.status_code==200)
                result=good.json()
                check("REPLAY_SERVICE_RESERVED_RESULT_ID",
                      result["couple_id"]==
                      handoff[GOOD]["reserved_couple_id"])
                check("ORIGINAL_AUTH_RECHECKED_ON_REPLAY",
                      "typed-auth-query" in events and
                      "typed-user-exists" in events)
                check("USED_REPLAY_GRANT_DOES_NOT_REPEAT",
                      accept(GOOD).status_code==503)
                check("NO_ADMISSION_LEASE_LEAK",not leases)
                emit("p1c10b.recovery.before.json",{
                    "exact_original_result":result,
                    "replay_200":True,"wrong_bearer_503":True,
                    "wrong_key_503":True,
                    "recovered_in_new_pid":os.getpid(),
                    "original_auth_rechecked":True,
                    "same_grant_after_use_503":True,
                })
                await_json("p1c10b.fence.json")
                check("REPLAY_DENIED_AFTER_FENCE_OR_SERVICE_CRASH",
                      accept(GOOD).status_code==503)
                emit("p1c10b.recovery.after.json",{
                    "fenced_or_crashed_http_replay_denied":True,
                    "all_leases_released":not leases,
                })
    print("P1C10B_ORIGINAL_MAIN_AND_NEW_PID_REPLAY_APP=PASS",flush=True)

if __name__=="__main__":
    try:actor()
    except Exception as exc:
        try:
            import traceback
            with (ROOT/"signals"/"p1c10b.error.txt").open(
                    "x",encoding="utf8") as f:
                f.write(traceback.format_exc(limit=12)[:4000])
        except (OSError,ValueError):pass
        print("P1C10B_DISPOSABLE_APP_FAIL="+str(exc)[:150],
              file=sys.stderr,flush=True)
        raise SystemExit(94)
