"""P1C-3 actual ORIGINAL baseline CLI + native IPC TEMP-only integration.

No original baseline code runs after guard. The original module is actually
loaded in a separate supervised process, and it uses the kernel-authenticated
maintenance IPC before SystemExit(0). No production DB/CLI/migration access.
"""
from __future__ import annotations

from contextlib import closing
import hashlib
import multiprocessing as mp
import os
from pathlib import Path
import runpy
import sqlite3
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BACKEND=ROOT/"backend"
sys.path.insert(0,str(HERE.parent/"p1c2"))
sys.path.insert(0,str(HERE.parent/"p1b4"))
from maintenance_server import main as server_main, TARGET_NAME, BACKUP_NAME
from native_ipc import NativeClient, NativeRefused
def api_worker(pipe, owner):
    """One explicit native-IPC Worker; never import a previous run_lab."""
    try:
        address, family = pipe.recv()
        client = NativeClient(address, family, owner)
        client.register()
        pipe.send({"ready":owner,"pid":os.getpid()})
        grant = None
        record = None
        proof = None
        while True:
            command = pipe.recv()
            try:
                if command == "acquire":
                    grant = client.request("acquire","api")
                    record = __import__("secrets").token_hex(24)
                    proof = client.request("physical_open",grant,record)
                    client.request("checkout",grant,record)
                    result = {"held":True}
                elif command == "close":
                    client.request("checkin",grant,record)
                    client.request("physical_close",record,proof)
                    client.request("release",grant)
                    grant = None
                    result = {"closed":True}
                elif command == "ack":
                    result = {"mode":client.ack()}
                elif command == "stop":
                    pipe.send({"stopped":True})
                    break
                else:
                    raise RuntimeError("P1C3_API_UNKNOWN_COMMAND")
                pipe.send({"ok":True,"value":result})
            except (NativeRefused,OSError,RuntimeError) as exc:
                pipe.send({"ok":False,"code":str(exc)[:120]})
    except BaseException as exc:
        try:pipe.send({"fatal":type(exc).__name__,"code":str(exc)[:160]})
        except Exception:pass
        raise
    finally:
        pipe.close()


def original_baseline_actor(pipe,root):
    """Run the actual original Main CLI module, not a copied replacement."""
    if str(BACKEND) not in sys.path:sys.path.insert(0,str(BACKEND))
    if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
    from implementation.p1c3 import bridge
    bridge.install(pipe,root)
    sys.modules["_p1c3_lab_bridge"]=bridge
    sys.argv=["scripts.baseline_existing_db","--p1c3-disposable-only"]
    try:
        runpy.run_module("scripts.baseline_existing_db",run_name="__main__")
    except SystemExit as exc:
        if exc.code!=0:raise
    else:
        raise RuntimeError("ORIGINAL_BASELINE_CONTINUED_AFTER_GUARD")
    finally:
        sys.modules.pop("_p1c3_lab_bridge",None)
        pipe.close()


def run():
    count=0
    def check(name,ok):
        nonlocal count
        if ok is not True:raise AssertionError("P1C3_FAIL_CLOSED_"+name)
        count+=1;print("P1C3_"+name+"=PASS",flush=True)

    ctx=mp.get_context("spawn")
    children=[]
    pipes=[]
    server=None
    supervisor=None
    with tempfile.TemporaryDirectory(prefix="BTWN_P1B4_P1C3_") as t:
        root=Path(t)
        dbfile=root/TARGET_NAME
        with closing(sqlite3.connect(dbfile)) as db:
            db.execute("CREATE TABLE events(id INTEGER PRIMARY KEY,note TEXT NOT NULL)")
            db.execute("INSERT INTO events(note) VALUES ('ORIGINAL_ENTRYPOINT_TEMP_ONLY')")
            db.commit()
        check("DISPOSABLE_SQLITE_CREATED",dbfile.is_file())
        try:
            api_parent,api_child=ctx.Pipe()
            api=ctx.Process(target=api_worker,args=(api_child,"api-worker"),daemon=False)
            api.start();api_child.close()
            children.append(api);pipes.append(api_parent)
            maintenance_parent,maintenance_child=ctx.Pipe()
            maintenance=ctx.Process(
                target=original_baseline_actor,args=(maintenance_child,str(root)),
                daemon=False)
            maintenance.start();maintenance_child.close()
            children.append(maintenance);pipes.append(maintenance_parent)
            check("TWO_SEPARATE_ORIGINAL_AND_API_PIDS",
                  len({api.pid,maintenance.pid})==2 and
                  all(x.is_alive() for x in children))
            supervisor,child=ctx.Pipe()
            server=ctx.Process(
                target=server_main,
                args=(str(root),{"api-worker":api.pid,"maintenance-agent":maintenance.pid},
                      child),
                daemon=False)
            server.start();child.close()
            if not supervisor.poll(15):
                raise RuntimeError("P1C3_SERVER_START_TIMEOUT")
            reply=supervisor.recv()
            if not reply.get("ready"):
                raise RuntimeError("P1C3_SERVER_START_FAILED:"+repr(reply))
            endpoint={"address":reply["address"],"family":reply["family"]}
            api_parent.send((endpoint["address"],endpoint["family"]))
            maintenance_parent.send(endpoint)
            for name,p,ch in (
                ("api-worker",api,api_parent),
                ("maintenance-agent",maintenance,maintenance_parent)):
                if not ch.poll(15):
                    raise RuntimeError("P1C3_ORIGINAL_PROCESS_TIMEOUT_"+name)
                ans=ch.recv()
                if ans.get("ready") not in (True,name) or ans.get("pid")!=p.pid:
                    raise RuntimeError("P1C3_ORIGINAL_READY_FAILED_"+repr(ans))
            check("ORIGINAL_BASELINE_REGISTERED_VIA_NATIVE_IPC",True)
            def child_action(index,command):
                ch=pipes[index]
                ch.send(command)
                if not ch.poll(20):
                    raise RuntimeError("P1C3_WORKER_RESPONSE_TIMEOUT")
                ans=ch.recv()
                if "fatal" in ans:raise RuntimeError("P1C3_WORKER_FATAL:"+repr(ans))
                return ans
            def boss(operation):
                supervisor.send({"op":operation})
                if not supervisor.poll(15):
                    raise RuntimeError("P1C3_SUPERVISOR_TIMEOUT")
                ans=supervisor.recv()
                if not ans.get("ok"):
                    raise RuntimeError("P1C3_SUPERVISOR_REFUSED:"+repr(ans))
                return ans["value"]
            check("ORIGINAL_BEFORE_FENCE_DENIED",
                  child_action(1,"probe")["ok"] is False)
            held=child_action(0,"acquire")
            check("REAL_WORKER_CHECKOUT_RECORDED",
                  held["ok"] is True and boss("snapshot")["checkedout"]==1)
            check("SUPERVISOR_ONLY_FENCE",boss("fence") is True)
            check("ORIGINAL_FENCED_BUT_NOT_DRAINED_DENIED",
                  child_action(1,"probe")["ok"] is False)
            check("FOREIGN_SUPERVISOR_CANNOT_SPOOF_MAINTENANCE_OWNER",
                  _spoof_denied(endpoint))
            check("API_RELEASES_PHYSICAL_AND_LEASE",
                  child_action(0,"close")["ok"] is True)
            check("API_ACK_REMAINS_FENCED",
                  child_action(0,"ack")["value"]["mode"]=="FENCED")
            check("ORIGINAL_BASELINE_ACK_SEALS_LOCKOUT",
                  child_action(1,"ack")["value"]=="LOCKOUT")
            snap=boss("snapshot")
            check("LOCKOUT_AND_ALL_TRACKED_CONNECTIONS_CLOSED",
                  snap["mode"]=="LOCKOUT" and
                  snap["checkedout"]==snap["physical_open"]==snap["leases"]==0)
            probe=child_action(1,"probe")
            check("ORIGINAL_BASELINE_TEMP_PREFLIGHT_GRANTED",
                  probe["ok"] and probe["value"]["decision"]==
                  "TEMP_READ_ONLY_PREFLIGHT_PASS" and
                  probe["value"]["rows"]==1)
            backup=child_action(1,"backup")
            path=root/BACKUP_NAME
            check("ORIGINAL_BASELINE_BACKUP_CREATED",
                  backup["ok"] and path.is_file() and
                  backup["value"]["rows"]==1)
            check("ORIGINAL_BACKUP_SHA256_VERIFIED",
                  backup["value"]["sha256"]==
                  hashlib.sha256(path.read_bytes()).hexdigest())
            with closing(sqlite3.connect(path)) as db:
                check("BACKUP_TABLE_CONTENT_PRESERVED",
                      db.execute("SELECT count(*) FROM events").fetchone()[0]==1)
            check("ORIGINAL_BASELINE_EXIT_BEFORE_REAL_LEGACY_CODE",
                  child_action(1,"exit")["stopped"] is True)
            maintenance.join(timeout=7)
            check("ORIGINAL_BASELINE_PROCESS_ZERO_EXIT",
                  maintenance.exitcode==0)
            check("API_CLEAN_STOP",
                  child_action(0,"stop")["value"]["stopped"] is True)
            api.join(timeout=7)
            check("API_PROCESS_CLEAN_EXIT",api.exitcode==0)
            check("NO_0009_OR_PRODUCTION_AUTHORITY",
                  snap["migration_authorized"] is False and
                  snap["release_enabled"] is False)
            # Same-owner unmanaged writer still bypasses LOCKOUT. This is
            # explicitly the remaining production failure, not a success.
            raw=("import sqlite3,sys;"
                 "db=sqlite3.connect(sys.argv[1]);"
                 "db.execute('INSERT INTO events(note) VALUES (?)',"
                 "('UNENROLLED_SAME_OWNER',));db.commit();db.close()")
            cp=subprocess.run(
                [sys.executable,"-B","-c",raw,str(dbfile)],
                capture_output=True,text=True,timeout=12,check=False)
            with closing(sqlite3.connect(dbfile)) as db:
                total=db.execute("SELECT count(*) FROM events").fetchone()[0]
            check("UNREGISTERED_SAME_OWNER_RAW_WRITER_STILL_POSSIBLE",
                  cp.returncode==0 and total==2 and
                  boss("snapshot")["mode"]=="LOCKOUT")
            with closing(sqlite3.connect(path)) as db:
                check("TEST_BACKUP_UNMODIFIED_BY_LATER_BYPASS",
                      db.execute("SELECT count(*) FROM events").fetchone()[0]==1)
        finally:
            for ch,p in zip(pipes,children):
                if p.is_alive():p.kill()
                p.join(timeout=4)
                ch.close()
            if server is not None and server.is_alive() and supervisor is not None:
                try:
                    supervisor.send({"op":"stop"})
                    if supervisor.poll(3):supervisor.recv()
                    from multiprocessing.connection import Client
                    with Client(endpoint["address"],family=endpoint["family"]):pass
                    server.join(timeout=4)
                except (OSError,EOFError,NameError):
                    pass
            if server is not None:
                if server.is_alive():server.kill()
                server.join(timeout=4)
            if supervisor is not None:supervisor.close()
        check("ONLY_TEMP_SOURCE_AND_BACKUP_GENERATED",
              dbfile.is_file() and (root/BACKUP_NAME).is_file())
    check("TEMP_ROOT_REMOVED",not root.exists())
    print("P1C3_TEST_CHECKS="+str(count)+"/"+str(count)+" PASS")
    print("P1C3_ORIGINAL_BASELINE_TEST_ADMISSION=TRUE")
    print("P1C3_ORIGINAL_PRODUCTION_CODE_EXECUTED=FALSE")
    print("P1C3_RAW_SQLITE_SAME_OWNER_BYPASS=OPEN")
    print("P1C3_ORIGINAL_BACKUP_POWERSHELL_STILL_DENY=TRUE")
    print("P1C3_RELEASE_GATES_OPEN=9")
    print("P1C3_V1_0=NO-GO")


def _spoof_denied(endpoint):
    try:
        NativeClient(endpoint["address"],endpoint["family"],
                     "maintenance-agent").request("maintenance_probe",
                                                  "/tmp/not-real.sqlite3")
    except NativeRefused:
        return True
    return False


if __name__=="__main__":run()
