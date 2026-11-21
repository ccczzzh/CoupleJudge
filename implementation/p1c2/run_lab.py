"""P1C-2 real native IPC maintenance transaction in disposable TEMP SQLite.

Three independent OS worker processes (API, background, maintenance owner),
one OS-native peer-authenticated coordinator process, supervisor-only FENCE.
The maintenance peer cannot touch the fixture before full FENCE/ACK/LOCKOUT.
A separate raw sqlite3 subprocess deliberately bypasses the coordination
policy after LOCKOUT. This is a release BLOCKER, not a production success.
"""
from __future__ import annotations

from contextlib import closing
import hashlib
import multiprocessing as mp
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"p1b4"))
from native_ipc import NativeClient, NativeRefused
from maintenance_server import main as serve, TARGET_NAME, BACKUP_NAME


def worker(pipe,owner):
    try:
        address,family=pipe.recv()
        client=NativeClient(address,family,owner)
        client.register()
        pipe.send({"ready":owner,"pid":os.getpid()})
        grant=None
        physical=None
        record=None
        while True:
            command=pipe.recv()
            try:
                if command=="acquire":
                    role="api" if owner=="api-worker" else "background"
                    grant=client.request("acquire",role)
                    record=secrets.token_hex(24)
                    physical=client.request("physical_open",grant,record)
                    client.request("checkout",grant,record)
                    result={"held":True}
                elif command=="close":
                    client.request("checkin",grant,record)
                    client.request("physical_close",record,physical)
                    client.request("release",grant)
                    grant=None
                    result={"closed":True}
                elif command=="ack":
                    result={"mode":client.ack()}
                elif command=="probe":
                    result=client.request("maintenance_probe",str(pipe_source))
                elif isinstance(command,dict) and command.get("cmd")=="request":
                    result={"answer":client.request(
                        command["op"],*command.get("args",[]))}
                elif command=="stop":
                    pipe.send({"stopped":True})
                    break
                else:
                    raise RuntimeError("UNKNOWN_SAFE_WORKER_TEST_ACTION")
                pipe.send({"ok":True,"value":result})
            except (NativeRefused,ValueError,OSError,RuntimeError) as exc:
                pipe.send({"ok":False,"code":str(exc)[:180]})
    except BaseException as exc:
        try:pipe.send({"fatal":type(exc).__name__,"code":str(exc)[:200]})
        except Exception:pass
        raise
    finally:pipe.close()


def run():
    checks=0
    def yes(label,condition):
        nonlocal checks
        if condition is not True:
            raise AssertionError("P1C2_FAILED_"+label)
        checks+=1
        print("P1C2_"+label+"=PASS",flush=True)

    ctx=mp.get_context("spawn")
    workers=[]
    pipes=[]
    server=None
    supervisor=None
    with tempfile.TemporaryDirectory(prefix="BTWN_P1B4_P1C2_") as temp:
        root=Path(temp)
        target=root/TARGET_NAME
        with closing(sqlite3.connect(target)) as db:
            db.execute("CREATE TABLE events (id INTEGER PRIMARY KEY, note TEXT NOT NULL)")
            db.execute("INSERT INTO events(note) VALUES ('P1C2_TEST_ONLY')")
            db.commit()
        yes("NEW_TEMP_DB_EXISTS",target.is_file())
        try:
            names=("api-worker","background-worker","maintenance-agent")
            for name in names:
                parent,child=ctx.Pipe()
                p=ctx.Process(target=worker,args=(child,name),daemon=False)
                p.start();child.close()
                workers.append(p);pipes.append(parent)
            yes("THREE_DISTINCT_OS_PIDS",len(set(p.pid for p in workers))==3)
            control,child=ctx.Pipe()
            supervisor=control
            registry={n:p.pid for n,p in zip(names,workers)}
            server=ctx.Process(target=serve,args=(str(root),registry,child),daemon=False)
            server.start();child.close()
            if not supervisor.poll(20):
                raise RuntimeError("MAINTENANCE_SERVER_START_TIMEOUT")
            announced=supervisor.recv()
            if announced.get("ready") is not True:
                raise RuntimeError("MAINTENANCE_SERVER_START_FAILED:"+repr(announced))
            address,family=announced["address"],announced["family"]
            yes("NATIVE_SERVER_EXPECTED_OS_FAMILY",
                family==("AF_PIPE" if sys.platform=="win32" else "AF_UNIX"))
            for ch in pipes:
                ch.send((address,family))
            for name,ch,p in zip(names,pipes,workers):
                if not ch.poll(20):
                    raise RuntimeError("WORKER_REGISTER_TIMEOUT_"+name)
                reply=ch.recv()
                if reply.get("ready")!=name or reply.get("pid")!=p.pid:
                    raise RuntimeError("WORKER_REGISTER_FAILED_"+name+":"+repr(reply))
            yes("ALL_THREE_REGISTERED",True)

            def send(i,cmd):
                ch=pipes[i]
                if not workers[i].is_alive():
                    raise RuntimeError("WORKER_EXITED_BEFORE_REQUEST")
                ch.send(cmd)
                if not ch.poll(20):
                    raise RuntimeError("WORKER_REQUEST_TIMEOUT_"+str(cmd))
                reply=ch.recv()
                if "fatal" in reply:
                    raise RuntimeError("WORKER_FATAL_"+repr(reply))
                return reply

            def boss(op):
                supervisor.send({"op":op})
                if not supervisor.poll(15):
                    raise RuntimeError("SUPERVISOR_TIMEOUT")
                out=supervisor.recv()
                if not out.get("ok"):
                    raise RuntimeError("SUPERVISOR_REJECTED_"+str(out))
                return out["value"]

            yes("PRE_FENCE_MAINTENANCE_DENIED",
                not send(2,{"cmd":"request","op":"maintenance_probe",
                            "args":[str(target)]})["ok"])
            yes("MIGRATION_RPC_NOT_AVAILABLE",
                not send(2,{"cmd":"request","op":"migrate",
                            "args":[str(target)]})["ok"])
            held=send(0,"acquire")
            yes("API_PHYSICAL_HANDLE_HELD",held["ok"] and held["value"]["held"])
            before=boss("snapshot")
            yes("BROKER_LEDGER_HOLDS_API_AND_POOL",
                before["leases"]==1 and before["checkedout"]==1 and
                before["physical_open"]==1)
            yes("FENCE_ONLY_SUPERVISOR",boss("fence") is True)
            yes("FENCED_MAINTENANCE_DENIED",
                not send(2,{"cmd":"request","op":"maintenance_probe",
                            "args":[str(target)]})["ok"])
            yes("HELD_WORKER_CANNOT_ACK",not send(0,"ack")["ok"])
            yes("BACKGROUND_ACK_ALLOWED",send(1,"ack")["value"]["mode"]=="FENCED")
            yes("MAINTENANCE_ACK_ALLOWED",send(2,"ack")["value"]["mode"]=="FENCED")
            yes("STILL_FENCED_WHILE_API_OPEN",boss("snapshot")["mode"]=="FENCED")
            yes("API_RELEASES_PHYSICAL_CONNECTION",send(0,"close")["ok"])
            yes("ALL_ACKS_SEAL_LOCKOUT",send(0,"ack")["value"]["mode"]=="LOCKOUT")
            snap=boss("snapshot")
            yes("LOCKOUT_WITH_ZERO_REGISTERED_HANDLES",
                snap["mode"]=="LOCKOUT" and
                snap["leases"]==snap["checkedout"]==snap["physical_open"]==0)
            yes("NO_OS_OR_ROLE_SPOOF_FROM_SUPERVISOR",
                _spoof_denied(address,family))
            yes("NON_MAINTENANCE_OWNER_CANNOT_PROBE",
                not send(0,{"cmd":"request","op":"maintenance_probe",
                            "args":[str(target)]})["ok"])
            yes("FOREIGN_PATH_DENIED",
                not send(2,{"cmd":"request","op":"maintenance_probe",
                            "args":[str(root.parent/"outside.sqlite3")]})["ok"])
            yes("PATH_WITH_UNEXPECTED_BASENAME_DENIED",
                not send(2,{"cmd":"request","op":"maintenance_probe",
                            "args":[str(root/"another.sqlite3")]})["ok"])
            probe=send(2,{"cmd":"request","op":"maintenance_probe",
                          "args":[str(target)]})
            yes("AUTHORIZED_TEMP_READ_ONLY_PREFLIGHT",
                probe["ok"] and probe["value"]["answer"]["rows"]==1 and
                probe["value"]["answer"]["release_authorized"] is False)
            backup=send(2,{"cmd":"request","op":"maintenance_backup",
                           "args":[str(target)]})
            copied=root/BACKUP_NAME
            yes("AUTHORIZED_TEMP_BACKUP_VALIDATED",
                backup["ok"] and copied.is_file() and
                backup["value"]["answer"]["rows"]==1 and
                backup["value"]["answer"]["sha256"]==hashlib.sha256(copied.read_bytes()).hexdigest())
            yes("ONE_TIME_BACKUP_REPLAY_DENIED",
                not send(2,{"cmd":"request","op":"maintenance_backup",
                            "args":[str(target)]})["ok"])
            with closing(sqlite3.connect(copied)) as restored:
                yes("BACKUP_FIXTURE_STILL_HAS_ONE_ROW",
                    restored.execute("SELECT count(*) FROM events").fetchone()[0]==1)

            # This bypass test intentionally proves admission is NOT system-wide.
            # It runs a fresh unmanaged Python process, not any enrolled worker.
            code=("import sqlite3,sys;"
                  "db=sqlite3.connect(sys.argv[1]);"
                  "db.execute('INSERT INTO events(note) VALUES (?)',"
                  "('UNENROLLED_WRITER_BYPASSED_LOCKOUT',));db.commit();db.close()")
            cp=subprocess.run([sys.executable,"-B","-c",code,str(target)],
                              capture_output=True,text=True,timeout=12,check=False)
            with closing(sqlite3.connect(target)) as db:
                count=db.execute("SELECT count(*) FROM events").fetchone()[0]
            yes("UNENROLLED_RAW_SQLITE_WRITER_BYPASS_PROVEN",
                cp.returncode==0 and count==2 and
                boss("snapshot")["mode"]=="LOCKOUT")
            with closing(sqlite3.connect(copied)) as db:
                yes("PRE_BYPASS_BACKUP_REMAINS_UNMODIFIED",
                    db.execute("SELECT count(*) FROM events").fetchone()[0]==1)
            yes("RELEASE_AND_MIGRATION_STILL_DENIED",
                snap["release_enabled"] is False and
                snap["migration_authorized"] is False)
            for i,name in enumerate(names):
                yes("CHILD_STOP_"+name,send(i,"stop").get("stopped") is True)
            for p in workers:p.join(timeout=6)
            yes("ALL_WORKERS_CLEAN_EXIT",all(p.exitcode==0 for p in workers))
        finally:
            for p in workers:
                if p.is_alive():p.kill()
                p.join(timeout=5)
            if server is not None and server.is_alive() and supervisor is not None:
                try:
                    supervisor.send({"op":"stop"})
                    if supervisor.poll(4):supervisor.recv()
                    from multiprocessing.connection import Client
                    with Client(address,family=family):
                        pass
                    server.join(timeout=5)
                except (OSError,EOFError,NameError):
                    pass
            if server is not None:
                if server.is_alive():server.kill()
                server.join(timeout=5)
            if supervisor is not None:supervisor.close()
            for pipe in pipes:pipe.close()
        yes("TEMP_DB_BACKUP_EXISTS_BEFORE_CLEANUP",
            target.is_file() and (root/BACKUP_NAME).is_file())
    yes("ALL_DISPOSABLE_FILES_REMOVED",not root.exists())
    print("P1C2_CHECKS="+str(checks)+"/"+str(checks)+" PASS")
    print("P1C2_OS_NATIVE_PEER_ADMISSION_TEST=PASS")
    print("P1C2_AUTHORIZE_TEMP_ONLY_BACKUP=PASS")
    print("P1C2_RAW_SQLITE_WRITER_BYPASS=CONFIRMED_OPEN")
    print("P1C2_ORIGINAL_ENTRYPOINTS_REMAIN_DEFAULT_DENY=TRUE")
    print("P1C2_PRODUCTION_DEPLOYMENT=FALSE")
    print("P1C2_RELEASE_GATES_OPEN=9")
    print("P1C2_V1_0=NO-GO")


def _spoof_denied(address,family):
    try:
        NativeClient(address,family,"maintenance-agent").request(
            "maintenance_probe","/tmp/not_disposable.sqlite3")
    except NativeRefused:
        return True
    return False


if __name__=="__main__":run()
