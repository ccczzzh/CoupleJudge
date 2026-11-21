"""P1C-4 ORIGINAL PowerShell backup path with native TEMP maintenance broker.

The original backend/backup-local-persistent.ps1 is actually launched as a
separate pwsh.exe process. Its TEMP branch spawns a Python actor which is the
OS-authenticated native IPC peer. The original persistent backup body NEVER
executes, and no persistent DB path or migrations are provided.

Supervisor communication uses disposable marker files ONLY to coordinate the
test. The server itself validates the kernel-derived Python peer PID and
process creation generation and enforces FENCE/ACK/LOCKOUT. All original
production entrypoints outside that explicit TEMP branch still deny.
"""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
import multiprocessing as mp
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(HERE.parent/"p1b4"))
sys.path.insert(0,str(HERE.parent/"p1c2"))
from implementation.p1c3.run_lab import api_worker
from native_ipc import NativeClient,NativeRefused
from maintenance_server import main as server_main,TARGET_NAME,BACKUP_NAME

def wait_marker(root,name,timeout=18):
    marker=root/name
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if marker.is_file() and not marker.is_symlink():
            raw=marker.read_bytes()
            if len(raw)>8192:raise RuntimeError("P1C4_OVERSIZE_TEST_MARKER")
            return json.loads(raw.decode("utf-8"))
        time.sleep(.08)
    raise RuntimeError("P1C4_MARKER_TIMEOUT_"+name)

def put_marker(root,name,data):
    with (root/name).open("x",encoding="utf8") as f:
        json.dump(data,f,sort_keys=True)
        f.flush()
        os.fsync(f.fileno())


def run():
    passed=0
    def yes(name,ok):
        nonlocal passed
        if ok is not True:raise RuntimeError("P1C4_FAIL_CLOSED_"+name)
        passed+=1
        print("P1C4_"+name+"=PASS",flush=True)

    pwsh=shutil.which("pwsh")
    if not pwsh:raise RuntimeError("P1C4_REAL_POWERSHELL_7_REQUIRED")
    ctx=mp.get_context("spawn")
    root=None;power=None;api=None;worker_pipe=None;server=None;supervisor=None
    with tempfile.TemporaryDirectory(prefix="BTWN_P1B4_P1C4_") as tmp:
        root=Path(tmp)
        source=root/TARGET_NAME
        with closing(sqlite3.connect(source)) as db:
            db.execute("CREATE TABLE events(id INTEGER PRIMARY KEY,note TEXT NOT NULL)")
            db.execute("INSERT INTO events(note) VALUES ('PS_TEMP_ONLY')")
            db.commit()
        yes("DISPOSABLE_SQLITE_CREATED",source.is_file())
        try:
            # Powershell starts a separate Python child and exits before its
            # legacy E:-drive backup body. Its child PID is OS-authenticated.
            command=[pwsh,"-NoProfile","-NonInteractive","-File",
                     str(ROOT/"backend/backup-local-persistent.ps1"),
                     "-Backup","-P1C4TempOnly","-P1C4Root",str(root)]
            power=subprocess.Popen(command,stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE,text=True)
            intent=wait_marker(root,"actor.intent.json")
            actor_pid=intent["pid"]
            yes("ACTUAL_ORIGINAL_POWERSHELL_SPAWNED_NATIVE_ACTOR",
                power.poll() is None and type(actor_pid) is int and
                actor_pid!=power.pid and intent["mode"]=="backup")
            api_parent,api_child=ctx.Pipe()
            worker_pipe=api_parent
            api=ctx.Process(target=api_worker,args=(api_child,"api-worker"),
                            daemon=False)
            api.start();api_child.close()
            yes("API_WORKER_DISTINCT_OS_IDENTITY",
                type(api.pid) is int and api.is_alive() and
                len({actor_pid,api.pid,power.pid})==3)
            supervisor,control_child=ctx.Pipe()
            server=ctx.Process(target=server_main,
                args=(str(root),{"api-worker":api.pid,
                                 "maintenance-agent":actor_pid},control_child),
                daemon=False)
            server.start();control_child.close()
            if not supervisor.poll(20):
                raise RuntimeError("P1C4_NATIVE_SERVER_START_TIMEOUT")
            announced=supervisor.recv()
            if announced.get("ready") is not True:
                raise RuntimeError("P1C4_NATIVE_SERVER_REFUSED:"+repr(announced))
            endpoint={"address":announced["address"],
                      "family":announced["family"]}
            yes("ACTUAL_KERNEL_IPC_TRANSPORT",
                endpoint["family"]==("AF_PIPE" if sys.platform=="win32"
                                     else "AF_UNIX"))
            api_parent.send((endpoint["address"],endpoint["family"]))
            put_marker(root,"endpoint.json",endpoint)
            if not api_parent.poll(15):raise RuntimeError("P1C4_API_READY_TIMEOUT")
            api_ready=api_parent.recv()
            yes("API_WORKER_NATIVE_IPC_REGISTERED",
                api_ready.get("ready")=="api-worker" and
                api_ready.get("pid")==api.pid)
            early=wait_marker(root,"actor.prefence.json")
            yes("ORIGINAL_SCRIPT_BEFORE_FENCE_DENIED",
                early["denied"] is True)
            def api_send(action):
                if not api.is_alive():raise RuntimeError("P1C4_API_WORKER_DIED")
                api_parent.send(action)
                if not api_parent.poll(15):
                    raise RuntimeError("P1C4_API_REQUEST_TIMEOUT_"+action)
                result=api_parent.recv()
                if not result.get("ok") and action!="stop":
                    raise RuntimeError("P1C4_API_REFUSED_"+repr(result))
                return result
            def boss(operation):
                if server is None or not server.is_alive():
                    raise RuntimeError("P1C4_SERVER_NOT_ALIVE")
                supervisor.send({"op":operation})
                if not supervisor.poll(15):
                    raise RuntimeError("P1C4_SUPERVISOR_TIMEOUT")
                output=supervisor.recv()
                if not output.get("ok"):
                    raise RuntimeError("P1C4_SUPERVISOR_DENIED:"+repr(output))
                return output["value"]
            # Native PID proof, separate auth and supervised pool ownership.
            before=boss("snapshot")
            yes("ORIGINAL_PS_AGENT_AND_API_REGISTERED",
                set(before["registered"])=={"api-worker","maintenance-agent"})
            held=api_send("acquire")
            yes("CHECKED_OUT_PHYSICAL_CONNECTION_BLOCKS_MAINTENANCE",
                held["value"]["held"] is True and
                boss("snapshot")["physical_open"]==1 and
                boss("snapshot")["checkedout"]==1)
            yes("FENCE_SUPERVISOR_ONLY",boss("fence") is True)
            # Even while FENCED, the real actor cannot proceed until ACK.
            check=boss("snapshot")
            yes("MAINTENANCE_BLOCKED_WHILE_BORROWED_DBAPI",
                check["mode"]=="FENCED" and check["leases"]==1)
            yes("RELEASE_ALL_API_HANDLES",api_send("close")["value"]["closed"])
            yes("API_DRAIN_ACK_REMAINS_FENCED",
                api_send("ack")["value"]["mode"]=="FENCED")
            (root/"go.signal").write_text("SUPERVISOR_PHASE_ONLY",encoding="utf8")
            approved=wait_marker(root,"actor.done.json",timeout=18)
            yes("ORIGINAL_POWERSHELL_RECEIVED_NATIVE_MAINTENANCE_PERMISSION",
                approved["mode"]=="backup" and approved["rows"]==1 and
                approved["pre_fence_denied"] is True)
            yes("TEMP_ONLY_NO_RELEASE_OR_MIGRATION_AUTHORIZATION",
                approved["migration_authorized"] is False and
                approved["release_authorized"] is False and
                approved["real_production_backup_ran"] is False)
            backup=root/BACKUP_NAME
            yes("TEMP_BACKUP_CREATED_AND_SHA256_VERIFIED",
                backup.is_file() and approved["backup_sha256"]==
                hashlib.sha256(backup.read_bytes()).hexdigest())
            with closing(sqlite3.connect(backup)) as db:
                yes("BACKUP_CONTENTS_VERIFIED",
                    db.execute("SELECT count(*) FROM events").fetchone()[0]==1)
            ps_out,ps_err=power.communicate(timeout=12)
            yes("ORIGINAL_POWERSHELL_EXIT_SUCCESS_BEFORE_LEGACY_BODY",
                power.returncode==0 and
                "P1C4_ORIGINAL_PERSISTENT_BACKUP_BODY_EXECUTED=FALSE" in ps_out and
                not ps_err.strip())
            yes("LOCKOUT_WITH_NO_TRACKED_DB_HANDLES",
                boss("snapshot")["mode"]=="LOCKOUT" and
                boss("snapshot")["physical_open"]==0 and
                boss("snapshot")["checkedout"]==0)
            # Demonstrate same-owner unregistered Writer bypass is not fixed.
            raw=("import sqlite3,sys;"
                 "d=sqlite3.connect(sys.argv[1]);"
                 "d.execute('INSERT INTO events(note) VALUES (?)',('RAW_BYPASS',));"
                 "d.commit();d.close()")
            bypass=subprocess.run([sys.executable,"-B","-c",raw,str(source)],
                                  capture_output=True,text=True,timeout=10)
            with closing(sqlite3.connect(source)) as db:
                yes("SAME_OWNER_RAW_WRITER_BYPASS_STILL_EXISTS",
                    bypass.returncode==0 and
                    db.execute("SELECT count(*) FROM events").fetchone()[0]==2)
            with closing(sqlite3.connect(backup)) as db:
                yes("BACKUP_UNCHANGED_BY_LATER_BYPASS",
                    db.execute("SELECT count(*) FROM events").fetchone()[0]==1)
            stopped=api_send("stop")
            yes("API_WORKER_STOP_ACK",stopped.get("stopped") is True)
            api.join(timeout=7)
            yes("API_PROCESS_CLEAN_EXIT",api.exitcode==0)
        finally:
            if power is not None:
                if power.poll() is None:power.kill()
                power.communicate(timeout=8)
            if api is not None:
                if api.is_alive():api.kill()
                api.join(timeout=5)
            if worker_pipe is not None:worker_pipe.close()
            if server is not None and server.is_alive() and supervisor is not None:
                try:
                    supervisor.send({"op":"stop"})
                    if supervisor.poll(4):supervisor.recv()
                    from multiprocessing.connection import Client
                    with Client(endpoint["address"],family=endpoint["family"]):pass
                    server.join(timeout=5)
                except (NameError,OSError,EOFError):
                    pass
            if server is not None:
                if server.is_alive():server.kill()
                server.join(timeout=5)
            if supervisor is not None:supervisor.close()
        yes("TEST_SOURCE_AND_BACKUP_TEMP_ONLY",
            source.is_file() and (root/BACKUP_NAME).is_file())
    yes("TEMP_SOURCE_AND_BACKUP_REMOVED",not root.exists())
    print("P1C4_PS_LAB_CHECKS="+str(passed)+"/"+str(passed)+" PASS",flush=True)
    print("P1C4_ACTUAL_ORIGINAL_POWERSHELL_TEST_DISPATCH=TRUE")
    print("P1C4_REAL_PRODUCTION_BACKUP_EXECUTED=FALSE")
    print("P1C4_OS_PEER_IS_PYTHON_CHILD_NOT_POWERSHELL_PID=TRUE")
    print("P1C4_UNREGISTERED_SAME_OWNER_SQLITE_WRITER_BYPASS=OPEN")
    print("P1C4_RELEASE_GATES_OPEN=9")
    print("P1C4_V1_0=NO-GO")


if __name__=="__main__":run()
