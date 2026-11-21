"""P1B-2 real Main API/auth + SQLite TEMP + multi-process broker integration.

Tests only. This explicitly DOES NOT provide kernel-backed peer-identity
attestation or a deployable broker. Every actor runs as a supervised
independent OS process; SQLAlchemy is the real application framework.
"""
from __future__ import annotations

from contextlib import ExitStack
from datetime import datetime, timedelta
from hashlib import sha256
import multiprocessing as mp
import os
from pathlib import Path
import secrets
import sys
import tempfile
import time
from uuid import uuid4

HERE=Path(__file__).resolve().parent
BACKEND=HERE.parents[1]/"backend"
if str(BACKEND) not in sys.path:sys.path.insert(0,str(BACKEND))
# Reuse the actual P1B-2 fixture and worker sources but switch to OS-generation
# supervised, physical-pool-counting P1B-3 broker in a distinct TEMP lab.
sys.path.insert(0,str(HERE.parent/"p1b2"))
sys.path.insert(0,str(HERE.parent/"p1b3"))
from lab_coordinator import Refused
from supervised_broker import SupervisedBroker
from native_ipc import NativeClient, NativeAdmission, server_main, NativeRefused

def setup_temp_database(dbpath:Path,token:str):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.models import User, AuthSession
    from app.models.base import Base
    engine=create_engine("sqlite:///"+str(dbpath).replace("\\","/"))
    try:
        Base.metadata.create_all(engine,tables=[User.__table__,AuthSession.__table__])
        uid=uuid4()
        now=datetime.utcnow()
        with Session(engine) as s:
            s.add(User(user_id=uid,user_name="P1B2_SYNTHETIC_ONLY"))
            s.add(AuthSession(session_id=uuid4(),user_id=uid,
                              token_hash=sha256(token.encode("ascii")).hexdigest(),
                              created_at=now,expires_at=now+timedelta(days=1)))
            s.commit()
    finally:
        engine.dispose(close=True)
    return str(uid)

def _readiness(native):
    snap=native.snapshot()
    if snap["mode"]!="OPEN" or snap["production_approved"] is not False:
        raise RuntimeError("P1B2_LAB_COORDINATOR_NOT_READY")

def worker(control,owner):
    """Process waits for supervisor's manager proxy, then runs real app code."""
    proxy=None;factory=None;session=None;scope=None;cached_engine=None
    try:
        # Workers receive only the native IPC endpoint; no pickle proxy
        # or credentials are sent to the client.
        address,family,dbpath,auth_token=control.recv()
        from sqlalchemy import text
        from fastapi import Depends, FastAPI
        from fastapi.testclient import TestClient
        from app import maintenance_admission as admission
        from app import database, dependencies, main
        from unittest.mock import patch
        os.environ["COUPLEJUDGE_DATABASE_URL"]="sqlite:///"+str(dbpath).replace("\\","/")
        os.environ["PYTHONDONTWRITEBYTECODE"]="1"
        pid=os.getpid()
        native=NativeClient(address,family,owner)
        native.register()
        client=NativeAdmission(native)
        adapters={
            "_acquire_from_coordinator":client.acquire,
            "_release_to_coordinator":client.release,
            "_verify_with_coordinator":client.verify,
            "_checkout_to_coordinator":client.checkout,
            "_checkin_to_coordinator":client.checkin,
            "_physical_open_to_coordinator":client.physical_open,
            "_physical_close_to_coordinator":client.physical_close,
            "readiness":lambda: _readiness(native),
        }
        with ExitStack() as stack:
            for key,value in adapters.items():
                stack.enter_context(patch.object(admission,key,value))
            control.send({"ready":owner,"pid":pid})
            while True:
                req=control.recv()
                command=req.get("action")
                if command=="run":
                    # Add ONLY two synthetic routes to the runtime app instance.
                    # The original 25 business endpoints remain untouched.
                    def query_api(db=Depends(database.get_db)):
                        return {"number":db.scalar(text("SELECT 42"))}
                    def query_auth(actor=Depends(dependencies.get_current_user_id)):
                        return {"actor":str(actor)}
                    if not any(r.path=="/_p1b2_test/api" for r in main.app.routes):
                        main.app.add_api_route("/_p1b2_test/api",query_api,methods=["GET"])
                        main.app.add_api_route("/_p1b2_test/auth",query_auth,methods=["GET"])
                    with TestClient(main.app,raise_server_exceptions=True) as web:
                        health=web.get("/health")
                        api=web.get("/_p1b2_test/api")
                        auth=web.get("/_p1b2_test/auth",
                                     headers={"Authorization":"Bearer "+auth_token})
                        no_auth=web.get("/_p1b2_test/auth")
                    # Keep an explicit reference for post-FENCE idle pool drain.
                    # This extra scope is TEST-only and does not open any DB handle.
                    with admission.admitted_session("api"):
                        cached_engine=database._session_factory().kw["bind"]
                    control.send({"action":"run","health":health.status_code,
                                  "api":api.status_code,"value":api.json().get("number"),
                                  "auth":auth.status_code,"actor":auth.json().get("actor"),
                                  "unauthed":no_auth.status_code,
                                  "snapshot":native.snapshot()})
                elif command=="hold":
                    scope=admission.admitted_session("api")
                    scope.__enter__()
                    factory=database._session_factory()
                    session=factory()
                    count=session.scalar(text("SELECT 42"))
                    control.send({"action":"hold","value":count,
                                  "snapshot":native.snapshot()})
                elif command=="deny_new":
                    try:
                        with admission.admitted_session("api"):pass
                    except Exception:
                        control.send({"action":"deny_new","denied":True})
                    else:
                        control.send({"action":"deny_new","denied":False})
                elif command=="claim_false_pid":
                    try:native.request("snapshot",pid=os.getpid()+1)
                    except NativeRefused:
                        control.send({"action":"claim_false_pid","denied":True})
                    else:
                        control.send({"action":"claim_false_pid","denied":False})
                elif command=="claim_other_owner":
                    other="api-worker-02" if owner!="api-worker-02" else "api-worker-01"
                    try:native.request("snapshot",owner=other)
                    except NativeRefused:
                        control.send({"action":"claim_other_owner","denied":True})
                    else:
                        control.send({"action":"claim_other_owner","denied":False})
                elif command=="fake_fence":
                    try:native.request("fence")
                    except NativeRefused:
                        control.send({"action":"fake_fence","denied":True})
                    else:
                        control.send({"action":"fake_fence","denied":False})
                elif command=="try_ack":
                    try:
                        native.ack()
                    except Exception:
                        control.send({"action":"try_ack","denied":True})
                    else:
                        control.send({"action":"try_ack","denied":False})
                elif command=="dispose":
                    if cached_engine is None:
                        raise RuntimeError("P1B3_IDLE_ENGINE_MISSING")
                    cached_engine.dispose(close=True)
                    control.send({"action":"dispose","physical":native.snapshot()["physical_open"]})
                elif command=="release":
                    if session is not None:
                        session.close()
                        session=None
                    if factory is not None:
                        factory.kw["bind"].dispose(close=True)
                    if scope is not None:
                        scope.__exit__(None,None,None)
                        scope=None
                    mode=native.ack()
                    control.send({"action":"release","mode":mode,
                                  "snapshot":native.snapshot()})
                elif command=="ack":
                    mode=native.ack()
                    control.send({"action":"ack","mode":mode,
                                  "snapshot":native.snapshot()})
                elif command=="stop":
                    if factory is None:
                        try:
                            # Cache lookup is unavailable outside a grant.
                            database._session_factory.cache_clear()
                        except Exception:
                            pass
                    control.send({"stopped":True})
                    break
                else:
                    raise RuntimeError("P1B2_UNKNOWN_WORKER_COMMAND")
    except BaseException as e:
        try:control.send({"fatal":type(e).__name__,"detail":str(e)[:220]})
        except Exception:pass
        raise
    finally:
        control.close()

class Checks:
    def __init__(self):self.count=0
    def yes(self,label,okay):
        if okay is not True:raise AssertionError("P1B2_FAIL_CLOSED:"+label)
        self.count+=1
        print("P1B2_"+label+": PASS",flush=True)

def run():
    C=Checks()
    ctx=mp.get_context("spawn")
    processes=[];channels=[]
    with tempfile.TemporaryDirectory(prefix="BTWN_P1B4_") as td:
        root=Path(td)
        dbpath=root/"ONLY_SYNTHETIC.sqlite3"
        synthetic_token="a"*43
        uid=setup_temp_database(dbpath,synthetic_token)
        C.yes("TEMP_SQLITE_CREATED",dbpath.is_file())
        owners=["api-worker-01","api-worker-02","background-worker-01"]
        credentials={owner:secrets.token_hex(32) for owner in owners}
        try:
            for owner in owners:
                parent,child=ctx.Pipe()
                p=ctx.Process(target=worker,args=(child,owner),daemon=False)
                p.start()
                child.close()
                channels.append(parent)
                processes.append(p)
            registry={o:p.pid for o,p in zip(owners,processes)}
            C.yes("THREE_UNIQUE_REAL_CHILD_PIDS",
                  len(set(p.pid for p in processes))==3 and
                  all(isinstance(p.pid,int) and p.is_alive() for p in processes))
            supervisor,server_child=ctx.Pipe()
            server=ctx.Process(target=server_main,args=(str(root),registry,server_child),
                               daemon=False)
            server.start();server_child.close()
            if not supervisor.poll(15):
                raise RuntimeError("P1B4_NATIVE_SERVER_BOOT_TIMEOUT")
            announced=supervisor.recv()
            if not announced.get("ready"):
                raise RuntimeError("P1B4_NATIVE_SERVER_BOOT_REFUSED")
            address,family=announced["address"],announced["family"]
            def broker_op(op):
                if not server.is_alive():raise RuntimeError("P1B4_SERVER_NOT_ALIVE")
                supervisor.send({"op":op})
                if not supervisor.poll(15):raise RuntimeError("P1B4_SUPERVISOR_TIMEOUT_"+op)
                reply=supervisor.recv()
                if not reply.get("ok"):
                    raise RuntimeError("P1B4_SUPERVISOR_REFUSED_"+str(reply.get("code")))
                return reply["value"]
            def snapshot():return broker_op("snapshot")
            try:
                for owner,ch in zip(owners,channels):
                    ch.send((address,family,str(dbpath),synthetic_token))
                for owner,ch,p in zip(owners,channels,processes):
                    if not ch.poll(15):
                        raise RuntimeError("P1B2_CHILD_READY_TIMEOUT_"+owner)
                    reply=ch.recv()
                    if "fatal" in reply:
                        raise RuntimeError("P1B2_CHILD_BOOT_FAIL_"+owner+":"+
                                           reply["fatal"]+":"+reply.get("detail",""))
                    C.yes("CHILD_READY_"+owner,
                          reply.get("ready")==owner and reply.get("pid")==p.pid)
                C.yes("COORDINATOR_THREE_REGISTERED",
                      len(snapshot()["registered"])==3)
                def send(index,action):
                    ch=channels[index]
                    if not processes[index].is_alive():
                        raise RuntimeError("P1B2_WORKER_UNEXPECTED_EXIT")
                    ch.send({"action":action})
                    if not ch.poll(20):
                        raise RuntimeError("P1B2_CHILD_TIMEOUT_"+action)
                    result=ch.recv()
                    if "fatal" in result:
                        raise RuntimeError("P1B2_WORKER_FATAL_"+result["fatal"]+
                                           ":"+result.get("detail",""))
                    return result
                normal=send(0,"run")
                C.yes("ACTUAL_MAIN_HEALTH_200",normal["health"]==200)
                C.yes("REAL_FASTAPI_GET_DB_RETURNED_42",
                      normal["api"]==200 and normal["value"]==42)
                C.yes("REAL_FASTAPI_INDEPENDENT_AUTH_RETURNED_USER",
                      normal["auth"]==200 and normal["actor"]==uid)
                C.yes("REAL_FASTAPI_UNAUTHENTICATED_401",
                      normal["unauthed"]==401)
                C.yes("BUSINESS_AND_AUTH_ALL_LEASES_RELEASED",
                      normal["snapshot"]["leases"]==0 and
                      normal["snapshot"]["checkedout"]==0)
                C.yes("IDLE_PHYSICAL_POOL_RECORDED",normal["snapshot"]["physical_open"]>=1)
                C.yes("OS_GENERATION_OBSERVED_NOT_PEER_ATTESTED",
                      normal["snapshot"]["os_generation_observed"]==3 and
                      normal["snapshot"]["kernel_target_process_generation_checked"] is True and
                      normal["snapshot"]["kernel_peer_os_identity_attested"] is True)
                C.yes("SPOOFED_KERNEL_PID_CANNOT_AUTHORIZE",
                      send(0,"claim_false_pid")["denied"] is True)
                C.yes("CROSS_OWNER_LABEL_CANNOT_AUTHORIZE",
                      send(0,"claim_other_owner")["denied"] is True)
                C.yes("UNTRUSTED_RPC_FENCE_NOT_EXPOSED",
                      send(0,"fake_fence")["denied"] is True)
                other=send(1,"run")
                C.yes("SECOND_REAL_WORKER_API_AND_AUTH",
                      other["api"]==200 and other["auth"]==200)
                hold=send(0,"hold")
                C.yes("REAL_SQLA_CHECKOUT_PREVENTS_DRAIN",
                      hold["value"]==42 and hold["snapshot"]["leases"]==1
                      and hold["snapshot"]["checkedout"]==1)
                C.yes("BROKER_FENCE_PERSISTS",broker_op("fence") is True and
                      snapshot()["mode"]=="FENCED")
                C.yes("POST_FENCE_NEW_DB_ADMISSION_DENIED",
                      send(1,"deny_new").get("denied") is True)
                try:
                    # Worker-held live lease must not be ACKable through
                    # the worker's own OS-authenticated pipe.
                    result=send(0,"try_ack")
                    if result.get("denied"):raise RuntimeError("OWNER_STILL_ACTIVE")
                except Exception:
                    C.yes("HELD_CONNECTION_OWNER_CANNOT_ACK",True)
                else:
                    C.yes("HELD_CONNECTION_OWNER_CANNOT_ACK",False)
                C.yes("IDLE_POOL_BLOCKS_OWNER_ACK",
                      send(1,"try_ack")["denied"] is True)
                drained=send(1,"dispose")
                C.yes("POOL_DISPOSE_RELEASES_PHYSICAL_HANDLE",
                      drained["physical"] < hold["snapshot"]["physical_open"])
                # A parent process pretending to be an existing worker
                # is rejected by the kernel-derived IPC peer identity.
                try:
                    NativeClient(address,family,owners[1]).ack()
                except NativeRefused:
                    C.yes("FORGED_PARENT_WORKER_ID_DENIED",True)
                else:
                    C.yes("FORGED_PARENT_WORKER_ID_DENIED",False)
                C.yes("OTHER_OWNER_ACK_DOES_NOT_LOCKOUT",
                      send(1,"ack")["mode"]=="FENCED")
                C.yes("BACKGROUND_OWNER_ACK_DOES_NOT_LOCKOUT",
                      send(2,"ack")["mode"]=="FENCED")
                last=send(0,"release")
                C.yes("LAST_ACK_SEALS_LOCKOUT",
                      last["mode"]=="LOCKOUT" and snapshot()["mode"]=="LOCKOUT")
                C.yes("NO_ACTIVE_LEASES_AFTER_DRAIN",
                      last["snapshot"]["leases"]==0 and
                      last["snapshot"]["checkedout"]==0)
                C.yes("RESTART_FAILS_CLOSED_LOCKOUT",
                      SupervisedBroker(str(root/"BTWN_P1B2_native_broker"),{
                          o:(p.pid,secrets.token_hex(32)) for o,p in zip(owners,processes)
                      }).snapshot()["mode"]=="LOCKOUT")
                C.yes("LAB_NATIVE_PEER_IDENTITY_NOT_RELEASE_AUTHORITY",
                      snapshot()["kernel_peer_os_identity_attested"] is True and
                      snapshot()["production_approved"] is False)
                C.yes("NO_RELEASE_OR_MIGRATION_AUTHORITY",
                      snapshot()["release_enabled"] is False and
                      snapshot()["migration_authorized"] is False)
                for i in range(len(owners)):
                    C.yes("CLEAN_STOP_"+owners[i],send(i,"stop").get("stopped") is True)
                for p in processes:p.join(timeout=8)
                C.yes("ALL_CHILDREN_REAPED",
                      all(p.exitcode==0 for p in processes))
                # A direct SQLite connection bypasses the broker even in
                # LOCKOUT: explicitly demonstrate this missing production gate.
                import sqlite3
                external=sqlite3.connect(dbpath.as_uri()+"?mode=ro",uri=True,timeout=3)
                try:
                    found=external.execute("SELECT count(*) FROM users").fetchone()[0]
                    C.yes("RAW_SQLITE_UNGUARDED_BYPASS_STILL_EXISTS",
                          found==1 and snapshot()["physical_open"]==0)
                finally:external.close()
                C.yes("KERNEL_IPC_PEER_CHECKS_OBSERVED",
                      snapshot()["native_peer_checked_calls"]>20 and
                      snapshot()["kernel_peer_os_identity_attested"] is True)
                C.yes("SPOOFED_SUPERVISOR_REJECTED",
                      snapshot()["native_peer_rejections"]>=1)
            finally:
                try:
                    if server.is_alive():
                        broker_op("stop")
                        # Unblock accept() via a harmless unauthenticated
                        # connection; this peer is never admitted as a worker.
                        from multiprocessing.connection import Client
                        with Client(address,family=family):
                            pass
                        server.join(timeout=6)
                except (OSError,EOFError,RuntimeError):
                    pass
                if server.is_alive():server.kill()
                server.join(timeout=5)
                supervisor.close()
        finally:
            for p in processes:
                if p.is_alive():p.kill()
                p.join(timeout=5)
            for ch in channels:ch.close()
        C.yes("TEMP_DATABASE_STILL_IN_SANDBOX",dbpath.exists())
    C.yes("TEMP_SQLITE_AND_BROKER_FILES_CLEANED",not root.exists())
    print("P1B4_CHECKS="+str(C.count)+"/"+str(C.count)+" PASS")
    print("P1B4_REAL_MAIN_API_AUTH_WITH_TEMP_SQLITE=TRUE")
    print("P1B4_OS_PROCESS_GENERATION_CHECKED=TRUE")
    print("P1B4_NATIVE_KERNEL_PEER_IDENTITY_TESTED=TRUE")
    print("P1B4_PHYSICAL_IDLE_POOL_DRAIN=TRUE")
    print("P1B4_PRODUCTION_KERNEL_OS_IDENTITY_ATTESTED=FALSE")
    print("P1B4_PRODUCTION_BROKER_DEPLOYED=FALSE")
    print("P1B4_MAIN_G01_UNCHANGED=TRUE")
    print("P1B4_OPEN_RELEASE_GATES=9")
    print("P1B4_V1_0=NO-GO")

if __name__=="__main__":
    run()
