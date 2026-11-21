"""Run unchanged ORIGINAL Main POST /couples/invites/accept and business service.

This process is the real disposable app OS user; original FastAPI
get_current_user_id, get_db, route, accept_couple_invite and CoupleResult
execute without monkeypatching those functions. Only the CI admission
coordinator and DB session factory are substituted in this one process.

Synthetic supervisor hands exact one-use grant to this test app. The
ASGI wrapper binds the original request's bearer hash and code digest
to the strict, transaction-staging session by ContextVar.
"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
import subprocess
from pathlib import Path
import sys
import time
from unittest.mock import patch
from uuid import uuid4

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"backend"))
sys.path.insert(0,str(ROOT))

from fastapi.testclient import TestClient
from sqlalchemy import select
from app import database,dependencies,main,maintenance_admission as admission
from app.models import User
from native_transport import request,endpoint_for,PeerError
from orm_adapter import session_factory,request_accept_context

GOOD="ACDEFGHJKLMN"
RACE_ONE="BCDEFGHJKLMN"
RACE_TWO="CDEFGHJKLMNP"
SWAP="DEFGHJKLMNPQ"
FAIL_AFTER_INVITE="EFGHJKLMNPQR"
FAIL_AFTER_USER="FGHJKLMNPQRS"
FAIL_AFTER_COUPLE="GHJKLMNPQRST"
SPARE="LMNPQRSTUVWX"
TOKEN_F="K"*43
TOKEN_M="L"*43
TOKEN_RACE="N"*43
CODES=(GOOD,SWAP,RACE_ONE,RACE_TWO,
       FAIL_AFTER_INVITE,FAIL_AFTER_USER,FAIL_AFTER_COUPLE,SPARE)
INVITER_M="44444444-4444-4444-8444-444444444444"
INVITER_F="66666666-6666-4666-8666-666666666666"
ACCEPTOR_M="77777777-7777-4777-8777-777777777777"
ACCEPTOR_F="55555555-5555-4555-8555-555555555555"
RACE_ACCEPTOR_F="99999999-9999-4999-8999-999999999999"
RACE_INVITER_M="88888888-8888-4888-8888-888888888888"
RACE_INVITER_F="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"

def digest(code):return sha256(code.encode("ascii")).hexdigest()
def rpc(packet):return request(endpoint_for(ROOT),packet,timeout=5)

def emit(name,data):
    with (ROOT/"signals"/name).open("x",encoding="utf8") as f:
        json.dump(data,f,sort_keys=True)
        f.flush();os.fsync(f.fileno())

def await_file(name):
    path=ROOT/"signals"/name
    until=time.monotonic()+30
    while time.monotonic()<until:
        if path.is_file() and not path.is_symlink():
            return json.loads(path.read_text(encoding="utf8"))
        time.sleep(.07)
    raise RuntimeError("P1C10A_SUPERVISOR_HANDOFF_TIMED_OUT")

def require(label,condition):
    if condition is not True:
        raise RuntimeError("P1C10A_ASSERTION_"+label)

class _DisposableAuthGrantScope:
    """TEMP-only original HTTP bearer+code parsing, NO production middleware."""
    def __init__(self,app,grants):
        self.app=app;self.grants=grants

    async def __call__(self,scope,receive,send):
        if (scope["type"]!="http" or
                scope.get("path")!="/api/v1/couples/invites/accept"):
            return await self.app(scope,receive,send)
        packets=[]
        length=0
        while True:
            packet=await receive()
            if packet.get("type")!="http.request":
                raise RuntimeError("P1C10A_UNEXPECTED_ASGI_BODY_EVENT")
            data=packet.get("body",b"")
            length+=len(data)
            if length>4096:
                raise RuntimeError("P1C10A_BOUND_BODY_MAX_4096")
            packets.append(data)
            if not packet.get("more_body",False):
                break
        body=b"".join(packets)
        ctx=None
        try:
            payload=json.loads(body)
            code=payload["code"]
            headers=[v for k,v in scope.get("headers",())
                     if k.lower()==b"authorization"]
            if (type(code) is str and len(code)==12 and
                    len(headers)==1 and
                    headers[0].startswith(b"Bearer ") and
                    len(headers[0][7:])==43):
                bearer=headers[0][7:]
                secret=self.grants.get(code)
                if (secret is not None and
                        type(secret) is str and len(secret)==64):
                    ctx={"digest":digest(code.strip().upper()),
                         "auth_digest":sha256(bearer).hexdigest(),
                         "grant":secret}
        except (ValueError,KeyError,TypeError,UnicodeError):
            pass

        async def replay():
            if replay.first:
                replay.first=False
                return {"type":"http.request","body":body,
                        "more_body":False}
            return await receive()
        replay.first=True
        token=request_accept_context.set(ctx)
        try:
            return await self.app(scope,replay,send)
        finally:
            request_accept_context.reset(token)

def main_actor():
    if (not ROOT.name.startswith("BTWN_P1C6_") or
            len(sys.argv)!=2 or sys.argv[1]!="--actor"):
        raise RuntimeError("P1C10A_DISPOSABLE_NATIVE_ACTOR_ONLY")
    enroll={}
    for code in CODES:
        enroll[code]=rpc({
            "op":"p1c9c_enroll","digest":digest(code)})
    require("EIGHT_NATIVE_INTENTS",
            all(x=={"ok":True,"value":"ENROLLED"}
                for x in enroll.values()))
    unauthorized={
        "app_self_issue":rpc({
            "op":"p1c10a_issue","digest":digest(GOOD),
            "auth_digest":digest(TOKEN_F)}),
        "old_unreserved_issue":rpc({
            "op":"p1c9c_issue","digest":digest(GOOD),
            "auth_digest":digest(TOKEN_F)}),
        "old_unreserved_accept":rpc({
            "op":"p1c9c_accept","digest":digest(GOOD),
            "auth_digest":"f"*64}),
        "generic_sql":rpc({"op":"sql","sql":"DELETE FROM users"}),
        "random_grant_view":rpc({
            "op":"p1c10a_view","digest":digest(GOOD),
            "auth_digest":"f"*64,"bearer_digest":digest(TOKEN_F)}),
    }
    require("TEST_SERVICE_DEFAULT_DENY",
            all(r.get("ok") is False for r in unauthorized.values()))
    try:
        fd=os.open(ROOT/"vault"/"SERVICE_ONLY.sqlite3",os.O_RDWR)
    except PermissionError: vault_denied=True
    else:os.close(fd);vault_denied=False
    require("OS_ACCOUNT_CANNOT_RAW_READ_DB",vault_denied)
    emit("p1c10a.enrolled.json",{
        "eight_native_intents":True,
        "app_cannot_issue":True,
        "old_unreserved_write_denied":True,
        "generic_sql_denied":True,
        "vault_denied":True,
        "actor_pid":os.getpid(),
    })

    handoff=await_file("p1c10a.grants.json")
    if set(handoff)!=set(CODES):
        raise RuntimeError("P1C10A_ISSUER_SET_MISMATCH")
    for item in handoff.values():
        if (set(item)!={"grant","reserved_couple_id"} or
                type(item["grant"]) is not str or
                len(item["grant"])!=64):
            raise RuntimeError("P1C10A_GRANT_HANDOFF_INVALID")
    grants={code:item["grant"] for code,item in handoff.items()}
    probe=subprocess.run(
        [sys.executable,"-B",str(ROOT/"grant_probe.py"),
         str(ROOT),digest(GOOD)],
        input=grants[GOOD],text=True,stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,timeout=12,check=False)
    require("SAME_ACCOUNT_OTHER_PID_GRANT_STOLEN_DENIED",
            probe.returncode==0 and probe.stdout.strip()=="DENIED")
    events=[]
    leases=[]

    def issue(role):
        if role not in ("auth","api"):
            raise admission._unavailable()
        handle=admission.AdmissionGrant(
            role,os.getpid(),"a"*24,str(uuid4()).replace("-",""))
        leases.append(handle)
        events.append("acquire:"+role)
        return handle
    def release(grant):
        if grant not in leases:
            raise RuntimeError("P1C10A_UNKNOWN_TEST_ADMISSION_LEASE")
        leases.remove(grant)
        events.append("release:"+grant.role)
    def verify(grant):
        if grant not in leases:
            raise admission._unavailable()

    factory=session_factory(ROOT,events)
    with patch.object(admission,"_acquire_from_coordinator",side_effect=issue), \
         patch.object(admission,"_release_to_coordinator",side_effect=release), \
         patch.object(admission,"_verify_with_coordinator",side_effect=verify), \
         patch.object(admission,"readiness",return_value=None), \
         patch.object(database,"_session_factory",return_value=factory), \
         patch.object(dependencies,"_session_factory",return_value=factory), \
         patch.object(database,"create_engine",side_effect=AssertionError(
             "P1C10A_PRODUCTION_ENGINE_MUST_NOT_BE_CONSTRUCTED")):
        with TestClient(_DisposableAuthGrantScope(main.app,grants),
                        raise_server_exceptions=False) as client:

            def accept(code,token=TOKEN_F,payload=None):
                headers={"Authorization":"Bearer "+token} if token else {}
                return client.post("/api/v1/couples/invites/accept",
                                   json=(payload if payload is not None
                                         else {"code":code}),headers=headers)

            anonymous=accept(GOOD,None)
            unknown=accept(GOOD,"Z"*43)
            wrong_bearer=accept(GOOD,TOKEN_M)
            extra=accept(GOOD,TOKEN_F,{"code":GOOD,"user_id":ACCEPTOR_F})
            require("ORIGINAL_AUTHENTICATION_FIRST",
                    anonymous.status_code==401 and
                    unknown.status_code==401)
            require("OTHER_VALID_BEARER_CANNOT_USE_GRANT",
                    wrong_bearer.status_code==503)
            require("ORIGINAL_REQUEST_SCHEMA_EXTRA_FORBIDDEN",
                    extra.status_code==422)

            # Test pre-COMMIT failures before linking GOOD's inviter;
            # otherwise original eligibility legitimately rejects an
            # already-linked inviter and faults cannot be reached.
            faults={}
            for code in (FAIL_AFTER_INVITE,FAIL_AFTER_USER,
                         FAIL_AFTER_COUPLE):
                result=accept(code)
                faults[code]=result.status_code==503
            require("THREE_ORIGINAL_ROUTE_PRECOMMIT_FAILURES",
                    all(faults.values()))

            good=accept(GOOD)
            if good.status_code!=200:
                # CI-only diagnostics: never print bearer, grant or session
                # secrets. The service refuses with a fixed public error.
                probe=rpc({
                    "op":"p1c10a_view","digest":digest(GOOD),
                    "auth_digest":grants[GOOD]})
                raise RuntimeError(
                    "P1C10A_ORIGINAL_MAIN_API_STATUS_"+
                    str(good.status_code)+":body="+good.text[:170]+
                    ":typed_view="+str(probe.get("error","ok"))[:120]+
                    ":events="+repr(events[-26:]))
            one=good.json()
            require("ORIGINAL_MAIN_RESPONSE_MATCHES_SERVICE_RESERVATION",
                    one=={
                        "couple_id":handoff[GOOD]["reserved_couple_id"],
                        "partner_a_id":INVITER_M,
                        "partner_b_id":ACCEPTOR_F,
                        "status":"active"})
            repeat=accept(GOOD)
            require("ORIGINAL_BUSINESS_DENIES_DUPLICATE",
                    repeat.status_code in (400,503))
            swapped=accept(SWAP,TOKEN_M)
            require("ORIGINAL_MAIN_ROLE_SWAP",
                    swapped.status_code==200 and
                    swapped.json().get("partner_a_id")==ACCEPTOR_M and
                    swapped.json().get("partner_b_id")==INVITER_F and
                    swapped.json().get("couple_id")==
                    handoff[SWAP]["reserved_couple_id"])

            # Two different original HTTP requests compete for one user;
            # no SQL is sent from app and server makes the final claim.
            def racing(code):
                # Windows native transport may reject connection BEFORE it
                # begins processing. Retry only with a fresh HTTP request
                # when no business result was observed; 503 is ambiguous
                # and MUST NOT be blindly retried.
                return accept(code,TOKEN_RACE)
            with ThreadPoolExecutor(max_workers=2) as pool:
                first=pool.submit(racing,RACE_ONE)
                second=pool.submit(racing,RACE_TWO)
                statuses={
                    RACE_ONE:first.result(timeout=18).status_code,
                    RACE_TWO:second.result(timeout=18).status_code}
            winners=[code for code,status in statuses.items() if status==200]
            losers=[code for code,status in statuses.items()
                    if status in (400,503)]
            require("ORIGINAL_MAIN_TWO_INVITES_ONE_WINNER",
                    len(winners)==1 and len(losers)==1)

            read=client.get("/api/v1/couples/me",headers={
                "Authorization":"Bearer "+TOKEN_F})
            require("ORIGINAL_MAIN_READ_ROUTE_PRESERVED",
                    read.status_code==200 and
                    read.json().get("couple_id")==one["couple_id"])

            # Original business function MUST have executed all constrained
            # ORM statements, not a replaced/mock HTTP route.
            required=("acquire:auth","release:auth",
                      "typed-auth-query","typed-user-exists",
                      "acquire:api","release:api",
                      "p1c10a-original-outer-begin",
                      "p1c10a-original-begin-nested",
                      "p1c10a-original-invite-select",
                      "p1c10a-original-user-get",
                      "p1c10a-original-active-couple-select",
                      "p1c10a-original-invite-conditional-update",
                      "p1c10a-original-user-conditional-update",
                      "p1c10a-original-couple-add",
                      "p1c10a-original-couple-flush",
                      "p1c10a-original-nested-success",
                      "p1c10a-original-outer-service-atomic-commit",
                      "session-close:api","session-close:auth")
            require("ORIGINAL_SERVICE_ACTUALLY_EXECUTED",
                    all(item in events for item in required))
            require("ORIGINAL_ADMISSION_LEASES_RELEASED",not leases)
            # No general SQL/ORM in disposable app session.
            with admission.admitted_session("api"):
                with factory() as test_session:
                    try:test_session.scalar(select(User))
                    except Exception:denied=True
                    else:denied=False
            require("UNKNOWN_SQLALCHEMY_QUERY_DENIED",denied)
            require("NO_TEST_ADMISSION_LEASE_LEAK",not leases)

            emit("p1c10a.before.json",{
                "real_original_main_accept_status":200,
                "original_business_function_executed":True,
                "other_app_pid_cannot_redeem_grant":True,
                "real_auth_401":True,"extra_body_422":True,
                "swapped_roles":True,"two_invites_single_winner":True,
                "racing_winner":winners[0],
                "all_three_faults_503":True,
                "original_main_get_couple_200":True,
                "real_db_engine_created":False,
                "os_vault_denied":True,
                "original_orm_allowed_only_exact_statements":True,
                "original_main_response":one,
            })

            await_file("p1c10a.fence.json")
            fenced=accept(SPARE,TOKEN_F)
            require("MAIN_ACCEPT_DENIED_AFTER_FENCE_OR_CRASH",
                    fenced.status_code==503)
            require("ALL_LEASES_RELEASED_AFTER_FENCE",not leases)
            emit("p1c10a.after.json",{
                "original_main_route_fenced_status":503,
                "original_business_route_unmodified":True,
            })
    print("P1C10A_ORIGINAL_MAIN_FASTAPI_ACCEPT_AND_BUSINESS_FN=PASS",
          flush=True)
    print("P1C10A_ORIGINAL_MAIN_SQLALCHEMY_ENGINE_CREATED=FALSE",
          flush=True)

if __name__=="__main__":
    try:main_actor()
    except Exception as exc:
        try:
            import traceback
            with (ROOT/"signals"/"p1c10a.error.txt").open(
                    "x",encoding="utf8") as f:
                f.write(traceback.format_exc(limit=12)[:4500])
        except (OSError,ValueError):pass
        print("P1C10A_DISPOSABLE_APP_FAIL="+str(exc)[:160],
              file=sys.stderr,flush=True)
        raise SystemExit(94)
