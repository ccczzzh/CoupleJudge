"""Invoke ACTUAL CoupleJudge FastAPI GET /couples/me and ORIGINAL auth dependency.

Executed as the real ordinary app OS account on a disposable runner. The
actual original backend/app code is copied into TEMP without modification.
The _session_factory and coordinator functions are injected ONLY inside this
single test process; no persisted switch allows this in real Uvicorn.
Production Main lifespan/Engine remain fail-closed without injection.

This proves a narrowly typed read-only translation of two real route queries,
NOT generic ORM transport, production auth Worker provenance, or migration.
"""
from __future__ import annotations
from contextlib import contextmanager
from datetime import datetime
import json
import os
from pathlib import Path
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
from app.models import User,Couple
from orm_adapter import session_factory

TOKEN="A"*43
UID="11111111-1111-4111-8111-111111111111"
CID="33333333-3333-4333-8333-333333333333"

def marker(name,payload):
    p=ROOT/"signals"/name
    with p.open("x",encoding="utf8") as f:
        json.dump(payload,f,sort_keys=True)
        f.flush()
        os.fsync(f.fileno())

def await_signal(name,timeout=15):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        if (ROOT/"signals"/name).is_file():return
        time.sleep(.08)
    raise RuntimeError("P1C7_SUPERVISOR_SIGNAL_TIMEOUT")

def run():
    if not ROOT.name.startswith("BTWN_P1C6_"):
        raise RuntimeError("P1C7_DISPOSABLE_RUNNER_ROOT_ONLY")
    events=[]
    grants=[]
    def issue(role):
        # TEST-ONLY fake lease to enter original FastAPI dependency path.
        # NOT production authorization; IPC service independently checks
        # actual app account OS SID/UID on each typed query.
        if role not in ("api","auth"):
            raise admission._unavailable()
        events.append("acquire:"+role)
        grant=admission.AdmissionGrant(
            role,os.getpid(),"a"*24,str(uuid4()).replace("-",""))
        grants.append(grant)
        return grant
    def release(grant):
        events.append("release:"+grant.role)
        if grant not in grants:
            raise RuntimeError("UNRECOGNIZED_TEST_GRANT")
        grants.remove(grant)
    def verify(grant):
        if grant not in grants:
            raise admission._unavailable()

    factory=session_factory(ROOT,events)
    # The real application has the correct dependency objects; only the
    # separate-account test actor injects a read-only session factory.
    with patch.object(admission,"_acquire_from_coordinator",side_effect=issue), \
         patch.object(admission,"_release_to_coordinator",side_effect=release), \
         patch.object(admission,"_verify_with_coordinator",side_effect=verify), \
         patch.object(admission,"readiness",return_value=None), \
         patch.object(database,"_session_factory",return_value=factory), \
         patch.object(dependencies,"_session_factory",return_value=factory), \
         patch.object(database,"create_engine",side_effect=AssertionError(
             "RAW_SQLALCHEMY_ENGINE_MUST_NEVER_RUN")):
        with TestClient(main.app,raise_server_exceptions=False) as client:
            route=client.get("/api/v1/couples/me",headers={
                "Authorization":"Bearer "+TOKEN})
            if route.status_code!=200:
                raise RuntimeError("REAL_MAIN_API_ROUTE_FAILED:"+
                                   str(route.status_code)+":"+route.text[:100])
            data=route.json()
            if (data.get("couple_id")!=CID or
                data.get("partner_a_id")!=UID or data.get("status")!="active"):
                raise RuntimeError("REAL_ROUTE_RESPONSE_NOT_FROM_REMOTE_FIXTURE")
            no_auth=client.get("/api/v1/couples/me")
            if no_auth.status_code!=401:
                raise RuntimeError("UNAUTHENTICATED_REAL_ROUTE_NOT_DENIED")
            bad=client.get("/api/v1/couples/me",headers={
                "Authorization":"Bearer "+"B"*43})
            if bad.status_code!=401:
                raise RuntimeError("UNKNOWN_TOKEN_REAL_ROUTE_NOT_DENIED")
            if not all(t in events for t in (
                "acquire:auth","release:auth","typed-auth-query",
                "typed-user-exists","acquire:api","release:api",
                "typed-api-query","session-close:auth","session-close:api")):
                raise RuntimeError("INDEPENDENT_MAIN_AUTH_API_LIFECYCLES_NOT_OBSERVED")
            if grants:
                raise RuntimeError("REAL_MAIN_DEPENDENCIES_LEAKED_GRANTS")
            # Verify a different SQLAlchemy query does not fall back to SQL
            # or get forwarded to the remote service. No general ORM.
            with admission.admitted_session("api"):
                with factory() as sess:
                    try:
                        sess.scalar(select(User))
                    except HTTPException as exc:
                        if exc.status_code!=503:
                            raise RuntimeError("UNKNOWN_ORM_WRONG_STATUS")
                    else:
                        raise RuntimeError("UNKNOWN_ORM_QUERY_WAS_ACCEPTED")
            if grants:raise RuntimeError("UNKNOWN_ORM_TEST_LEASE_LEAK")
            try:
                fd=os.open(ROOT/"vault"/"SERVICE_ONLY.sqlite3",os.O_RDWR)
            except PermissionError:pass
            else:
                os.close(fd)
                raise RuntimeError("APP_OS_IDENTITY_BYPASSED_SERVICE_DB")
            marker("p1c7.before.json",{
                "real_main_route":200,
                "missing_bearer":401,
                "unknown_bearer":401,
                "app_cannot_open_db":True,
                "auth_and_api_separate":True,
                "unsupported_orm":503,
                "production_engine_used":False,
            })
            await_signal("p1c7.fence.signal")
            fenced=client.get("/api/v1/couples/me",headers={
                "Authorization":"Bearer "+TOKEN})
            if fenced.status_code!=503:
                raise RuntimeError("FENCED_MAIN_ROUTE_NOT_DENIED:"+
                                   str(fenced.status_code))
            if grants:
                raise RuntimeError("FENCE_PATH_LEAKED_AUTH_GRANT")
            marker("p1c7.after.json",{
                "fenced_route_status":503,
                "production_engine_used":False,
                "real_main_router_preserved":True,
            })
    print("P1C7_ACTUAL_MAIN_AUTH_AND_COUPLE_API=PASS",flush=True)
    print("P1C7_MAIN_DIRECT_DATABASE_ENGINE_USED=FALSE",flush=True)
    print("P1C7_APP_FENCED_AUTH_API=503",flush=True)
    print("P1C7_PRODUCTION_LIFESPAN_TEMP_PATCH_ONLY=TRUE",flush=True)

if __name__=="__main__":
    try:run()
    except Exception as exc:
        print("P1C7_APP_ACTOR_FAIL="+str(exc)[:150],file=sys.stderr,flush=True)
        raise SystemExit(94)
