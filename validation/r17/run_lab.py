"""R17 pinned Main get_db under real SQLAlchemy + inert DBAPI, TEMP only.

Reads the exact pinned backend/app/database.py Git blob. Imports its copied
code without changing the protected source; replaces only its engine factory
callable in memory to guard the inert SQLAlchemy driver.
"""
from __future__ import annotations
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
from sqlalchemy import text
from topology import Topology, Refused
from inert_driver import DBAPI, METER, engine as untracked_engine

PIN="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
ROOT=Path(__file__).resolve().parents[2]
SOURCE="backend/app/database.py"

class Checks:
    def __init__(self):self.labels=[]
    def check(self,label,passed):
        if passed is not True:raise AssertionError("R17_CHECK_REFUSED:"+label)
        self.labels.append(label)
        print("R17_"+label+": PASS",flush=True)

def source_module(root,gate):
    result=subprocess.run(["git","-C",str(ROOT),"show",PIN+":"+SOURCE],
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          timeout=15,check=True)
    src=result.stdout
    path=root/"copy_database.py"
    path.write_bytes(src)
    spec=importlib.util.spec_from_file_location("r17_pinned_main_database",path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    def only_inert(url,**kwargs):
        if url!="r17inert://" or kwargs.get("pool_pre_ping") is not True:
            raise Refused("REAL_DATABASE_URL_NOT_ALLOWED")
        return gate.bind_engine()
    mod.create_engine=only_inert
    return mod

def consume_get_db(module):
    import inspect
    assert inspect.isgeneratorfunction(module.get_db)
    gen=module.get_db()
    session=next(gen)
    try:
        return session.execute(text("SELECT 42")).scalar_one(),session.get_bind()
    finally:
        gen.close()

def consume_independent_factory(module):
    s=module._session_factory()()
    try:return s.execute(text("SELECT 42")).scalar_one(),s.get_bind()
    finally:s.close()

def normal(C):
    with tempfile.TemporaryDirectory(prefix="BTWN_R17_") as td:
        root=Path(td);expected=("api:1","auth:1","background:1")
        gate=Topology(root,expected)
        for name in expected:gate.register(name)
        C.check("EXPECTED_THREE_OWNER_ROSTER",len(gate.snapshot()["owners"])==3)
        with gate.scope("api:1") as ticket:
            module=source_module(root,gate)
            number,engine=consume_get_db(module)
        gate.finish(ticket)
        C.check("PINNED_MAIN_GET_DB_REAL_SQLA",number==42)
        C.check("ONE_ENGINE_CREATED",len(gate.engines)==1)
        with gate.scope("auth:1") as ticket:
            number2,engine2=consume_independent_factory(module)
        gate.finish(ticket)
        C.check("AUTH_INDEPENDENT_SESSION_REAL_SQLA",number2==42)
        C.check("BUSINESS_AUTH_SHARE_CACHED_ENGINE",engine is engine2)
        with gate.scope("background:1") as ticket:
            number3,engine3=consume_independent_factory(module)
        gate.finish(ticket)
        C.check("BACKGROUND_SESSION_REAL_SQLA",number3==42 and engine3 is engine)
        C.check("NO_CHECKED_OUT_SESSIONS",gate.snapshot()["checkedout"]==0)
        C.check("IDLE_POOL_STILL_HAS_DBAPI",METER.snapshot()["active"]>=1)
        gate.fence()
        C.check("FENCE_DURABLY_RECORDED",gate.snapshot()["mode"]=="FENCED"
                and '"FENCED"' in gate.statefile.read_text(encoding="utf-8"))
        try:
            with gate.scope("api:1"):pass
        except Refused as exc:
            C.check("NEW_WORK_AFTER_FENCE_DENIED",str(exc)=="NEW_LEASE_FENCED")
        else:C.check("NEW_WORK_AFTER_FENCE_DENIED",False)
        for who in expected:gate.ack(who)
        gate.drain()
        C.check("DISPOSED_IDLE_POOLS_BEFORE_LOCKOUT",METER.snapshot()["active"]==0)
        C.check("FINAL_LOCKOUT",gate.snapshot()["mode"]=="LOCKOUT")
        C.check("NO_PRODUCTION_IDENTITY_PROOF",
                gate.snapshot()["real_os_attested"] is False and
                gate.snapshot()["production_owner_verified"] is False)

def retained(C):
    with tempfile.TemporaryDirectory(prefix="BTWN_R17_") as td:
        gate=Topology(Path(td),("api:1",))
        gate.register("api:1")
        with gate.scope("api:1") as ticket:
            e=gate.bind_engine()
            conn=e.connect()
            C.check("REAL_SQLA_CHECKEDOUT_HELD",gate.snapshot()["checkedout"]==1)
        try:gate.finish(ticket)
        except Refused as e:
            C.check("HELD_CONN_BLOCKS_LEASE_FINISH",
                    str(e)=="CHECKEDOUT_CONNECTION_BLOCKS_FINISH")
        else:C.check("HELD_CONN_BLOCKS_LEASE_FINISH",False)
        gate.fence()
        try:gate.ack("api:1")
        except Refused as e:
            C.check("HELD_CONN_BLOCKS_OWNER_ACK",str(e)=="OWNER_STILL_ACTIVE")
        else:C.check("HELD_CONN_BLOCKS_OWNER_ACK",False)
        conn.close()
        C.check("CHECKIN_VISIBLE",gate.snapshot()["checkedout"]==0)
        gate.finish(ticket)
        gate.ack("api:1")
        gate.drain()
        C.check("RELEASED_CONNECTION_FINALLY_DRAINS",gate.snapshot()["mode"]=="LOCKOUT")
        C.check("NO_INERT_DBAPI_LEAK",METER.snapshot()["active"]==0)

def bypass(C):
    with tempfile.TemporaryDirectory(prefix="BTWN_R17_") as td:
        gate=Topology(Path(td),("api:1",))
        gate.register("api:1")
        raw=DBAPI.connect()
        C.check("RAW_DBAPI_BYPASSES_CANDIDATE_ADMISSION",METER.snapshot()["active"]==1)
        gate.fence();gate.ack("api:1")
        try:gate.drain()
        except Refused as e:
            C.check("RAW_DBAPI_LEAK_BLOCKS_LOCKOUT",
                    str(e)=="UNREGISTERED_RAW_DBAPI_HANDLE")
        else:C.check("RAW_DBAPI_LEAK_BLOCKS_LOCKOUT",False)
        raw.close()
        gate.drain()
        C.check("RAW_HANDLE_RECONCILIATION",gate.snapshot()["mode"]=="LOCKOUT")
        C.check("BYPASS_STILL_PRODUCTION_OPEN_GATE",
                gate.snapshot()["production_owner_verified"] is False)

def unknown(C):
    with tempfile.TemporaryDirectory(prefix="BTWN_R17_") as td:
        gate=Topology(Path(td),("api:1",))
        gate.register("api:1")
        try:gate.register("api:rogue")
        except Refused as e:
            C.check("UNKNOWN_OWNER_REGISTER_REFUSED",
                    str(e)=="UNKNOWN_WRITER_RECORDED")
        else:C.check("UNKNOWN_OWNER_REGISTER_REFUSED",False)
        C.check("UNKNOWN_OWNER_TRACKED",gate.snapshot()["unknown"]==["api:rogue"])
        try:gate.fence()
        except Refused as e:
            C.check("UNKNOWN_OWNER_BLOCKS_FENCE",str(e)=="UNKNOWN_OR_MISSING_WRITER")
        else:C.check("UNKNOWN_OWNER_BLOCKS_FENCE",False)
        C.check("UNKNOWN_OWNER_NO_FAKE_MAINTENANCE",gate.snapshot()["mode"]=="RUNNING")

def restart(C):
    with tempfile.TemporaryDirectory(prefix="BTWN_R17_") as td:
        p=Path(td)
        gate=Topology(p,("api:1",))
        gate.register("api:1")
        replacement=Topology(p,("api:1",),create=False)
        C.check("RESTART_DEFAULTS_TO_LOCKOUT",replacement.snapshot()["mode"]=="LOCKOUT")
        try:replacement.register("api:1")
        except Refused as e:
            C.check("RESTART_CANNOT_READMIT",str(e)=="REGISTRATION_LOCKED")
        else:C.check("RESTART_CANNOT_READMIT",False)
        C.check("RESTART_HAS_ZERO_GRANTED_AUTHORITY",
                replacement.snapshot()["release_authorized"] is False)

def main():
    # Override any inherited URL BEFORE the pinned Main source can read it.
    # The only permitted backend is our completely inert dialect.
    previous=os.environ.get("COUPLEJUDGE_DATABASE_URL")
    os.environ["COUPLEJUDGE_DATABASE_URL"]="r17inert://"
    c=Checks()
    try:
        for name,func in (("NORMAL",normal),("RETAINED",retained),
                          ("RAW_BYPASS",bypass),("UNKNOWN",unknown),
                          ("RESTART",restart)):
            before=len(c.labels)
            func(c)
            print("R17_SCENARIO_"+name+"="+str(len(c.labels)-before)+" PASS",flush=True)
    finally:
        if previous is None:os.environ.pop("COUPLEJUDGE_DATABASE_URL",None)
        else:os.environ["COUPLEJUDGE_DATABASE_URL"]=previous
    print("R17_RUNTIME_CHECKS="+str(len(c.labels))+" PASSED="+str(len(c.labels))+" FAILED=0")
    print("R17_REAL_SQLALCHEMY_FRAMEWORK=TRUE")
    print("R17_REAL_DBAPI_OR_SQLITE_ACCESS=FALSE")
    print("R17_REAL_PRODUCTION_TOPOLOGY_ATTESTED=FALSE")
    print("R17_OPEN_GATES=9")
    print("R17_V1_0=NO-GO")

if __name__=="__main__":
    main()
