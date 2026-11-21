"""R16 independent inert external entrypoint subprocess integration lab.

Never executes the original backup scripts, Dockerfile CMD, Uvicorn, Alembic,
SQLite initializers or legacy upgrade scripts. No application DB is opened.
"""
from __future__ import annotations
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time

from guard import Coordinator, Refused, ROLES, DENIED

HERE=Path(__file__).resolve().parent
ALL=tuple(sorted(ROLES))
RESULT="PASS_ISOLATED_ENTRYPOINT_GUARD_LAB_ONLY_WITH_OPEN_GATES"

class Lab:
    def __init__(self, roles):
        self.roles=tuple(roles)
        self.root=Path(tempfile.mkdtemp(prefix="BTWN_R16_"))
        for d in ("commands","replies","ready","effects"):
            (self.root/d).mkdir()
        self.controller=Coordinator.create(self.root,[role+":01" for role in self.roles])
        self.processes={}
        self.nonces={}
        self.seq={}
        self.cleaned=False
        self.checks=[]

    def check(self, label, passed):
        if passed is not True: raise RuntimeError("R16_LAB_FAILED:"+label)
        self.checks.append(label)

    def spawn(self):
        py=(getattr(sys,"_base_executable",None) if os.name=="nt" else sys.executable)
        if not isinstance(py,str) or not Path(py).is_file():
            raise RuntimeError("R16_INTERPRETER_MISSING")
        env={k:v for k,v in os.environ.items() if not k.startswith(
            ("COUPLEJUDGE_","PYTHONPATH","PYTHONSTARTUP","PYTHONINSPECT"))}
        env.update({"BTWN_R16_TEMP_ONLY":"1","PYTHONNOUSERSITE":"1",
                    "PYTHONDONTWRITEBYTECODE":"1"})
        for role in self.roles:
            tag=role+"__01"
            nonce=secrets.token_hex(16)
            args=[py,"-B",str(HERE/"worker.py"),"--root",str(self.root),
                  "--role",role,"--instance","01","--nonce",nonce]
            proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                  env=env)
            self.processes[role]=proc
            self.nonces[role]=nonce
            self.seq[role]=1
            path=self.root/"ready"/(tag+"."+nonce+".json")
            deadline=time.monotonic()+7
            while not path.exists() and proc.poll() is None and time.monotonic()<deadline:
                time.sleep(.02)
            if not path.exists():
                raise RuntimeError("R16_CHILD_READY_REFUSED:"+role)
            ready=json.loads(path.read_text("utf-8"))
            if (ready.get("owner")!=role+":01" or ready.get("pid")!=proc.pid or
                ready.get("nonce")!=nonce or ready.get("temp_only") is not True):
                raise RuntimeError("R16_PID_NONCE_OWNER_MISMATCH:"+role)

    def command(self,role,action,lease=None):
        if role not in self.processes:raise RuntimeError("R16_NO_REGISTERED_ROLE")
        tag=role+"__01"
        seq=self.seq[role]
        incoming=self.root/"commands"/(tag+"."+str(seq)+".json")
        outgoing=self.root/"replies"/(tag+"."+str(seq)+".json")
        from worker import atomic_json
        content={"action":action,"nonce":self.nonces[role]}
        if lease is not None:content["lease"]=lease
        atomic_json(incoming,content)
        proc=self.processes[role]
        deadline=time.monotonic()+7
        while not outgoing.exists() and proc.poll() is None and time.monotonic()<deadline:
            time.sleep(.015)
        if not outgoing.exists():
            raise RuntimeError("R16_CHILD_COMMAND_TIMEOUT:"+role+":"+action)
        self.seq[role]+=1
        return json.loads(outgoing.read_text("utf-8"))

    def stop(self):
        for role,proc in self.processes.items():
            if proc.poll() is None:
                try:
                    self.command(role,"stop")
                    proc.wait(timeout=4)
                except (RuntimeError,subprocess.TimeoutExpired):
                    proc.kill()
        for proc in self.processes.values():
            if proc.poll() is None:proc.kill()
            proc.wait(timeout=4)
        self.cleaned=all(proc.poll() is not None for proc in self.processes.values())
        shutil.rmtree(self.root)
        if not self.cleaned or self.root.exists():
            raise RuntimeError("R16_PROCESS_OR_TEMP_CLEANUP_REFUSED")

def run_one(name,roles,func):
    lab=Lab(roles)
    try:
        lab.spawn()
        func(lab)
        return (name,lab.checks)
    finally:
        lab.stop()

def happy(l):
    l.check("SIX_EXTERNAL_ROLE_PROCESSES_REGISTERED",
            len(l.controller.snapshot()["owners"])==6)
    leases={}
    for role in ALL:
        r=l.command(role,"begin")
        l.check("ADMIT_"+role,r["ok"] is True)
        leases[role]=r["value"]
    for role in ALL:
        if role in ("online_backup","scheduled_backup"):
            l.check("RELEASE_"+role,
                    l.command(role,"release",leases[role]).get("ok") is True)
        l.check("FINISH_"+role,l.command(role,"finish",leases[role]).get("ok") is True)
    l.controller.fence()
    l.check("FENCE_PERSISTED",l.controller.snapshot()["mode"]=="FENCED")
    for role in ALL:
        r=l.command(role,"begin")
        l.check("DENY_POST_FENCE_"+role,r.get("ok") is False and
                r.get("error")=="R16_FENCED_NEW_ENTRYPOINT_DENIED")
    for role in ALL[:-1]:
        l.check("PARTIAL_ACK_"+role,
                l.command(role,"ack").get("value")=="FENCED")
    l.check("LAST_ACK_LOCKOUT",l.command(ALL[-1],"ack").get("value")=="LOCKOUT")
    l.check("RESTART_PERSISTS_LOCKOUT",Coordinator(l.root).snapshot()["mode"]=="LOCKOUT")
    l.check("NO_REAL_AUTHORITY",all(
        l.controller.snapshot()[k] is False for k in
        ("real_os_attestation","production_interlock",
         "migration_authorized","release_enabled")))
    l.check("ONLY_SYNTHETIC_EFFECT_FILES",
            len(list((l.root/"effects").iterdir()))==6)

def held(l):
    online="online_backup";dev="dev_startup";cli="readonly_cli"
    b=l.command(online,"begin")["value"]
    d=l.command(dev,"begin")["value"]
    l.controller.fence()
    l.check("BACKUP_HANDLE_ACK_DENIED",
            l.command(online,"ack").get("error")=="R16_ACTIVE_LEASE_BLOCKS_ACK")
    l.check("APP_STARTUP_INFLIGHT_ACK_DENIED",
            l.command(dev,"ack").get("error")=="R16_ACTIVE_LEASE_BLOCKS_ACK")
    l.check("BACKUP_HANDLE_PREVENTS_FINISH",
            l.command(online,"finish",b).get("error")=="R16_HANDLE_NOT_RELEASED")
    l.check("PREVIOUSLY_ADMITTED_BACKUP_RELEASES_AFTER_FENCE",
            l.command(online,"release",b).get("ok") is True)
    l.check("PREVIOUSLY_ADMITTED_BACKUP_FINISHES_AFTER_FENCE",
            l.command(online,"finish",b).get("ok") is True)
    l.check("INFLIGHT_STARTUP_FINISHES_AFTER_FENCE",
            l.command(dev,"finish",d).get("ok") is True)
    l.check("BACKUP_ACK_PARTIAL",l.command(online,"ack").get("value")=="FENCED")
    l.check("STARTUP_ACK_PARTIAL",l.command(dev,"ack").get("value")=="FENCED")
    l.check("EXTERNAL_CLI_FINAL_ACK_LOCKOUT",
            l.command(cli,"ack").get("value")=="LOCKOUT")
    l.check("NO_LIVE_DB",l.controller.snapshot()["release_enabled"] is False)

def crashed(l):
    backup="online_backup";cli="readonly_cli"
    lease=l.command(backup,"begin")["value"]
    p=l.processes[backup];p.kill();p.wait(timeout=5)
    l.check("KILLED_BACKUP_REAPED",p.poll() is not None)
    l.controller.fence()
    l.check("FENCE_RECORDED_AFTER_CRASH",l.controller.snapshot()["mode"]=="FENCED")
    l.check("CRASHED_LEASE_PERSISTS",
            l.controller.snapshot()["leases"][lease]["finished"] is False)
    l.check("OTHER_OWNER_CANNOT_SEAL_LOCKOUT",
            l.command(cli,"ack").get("value")=="FENCED")
    l.check("CRASHED_OWNER_NOT_AUTO_ACK",
            l.controller.snapshot()["owners"][backup+":01"]["ack"] is False)
    l.check("RESTART_RETAINS_FENCED",Coordinator(l.root).snapshot()["mode"]=="FENCED")
    try:
        Coordinator(l.root).register(backup,"01")
    except Refused:
        l.check("CRASHED_RE_REGISTRATION_DENIED",True)
    else:
        l.check("CRASHED_RE_REGISTRATION_DENIED",False)

def unknown(l):
    try:
        l.controller.register("docker_startup","rogue")
    except Refused as e:
        l.check("UNKNOWN_EXTERNAL_OWNER_DENIED",
                str(e)=="R16_OWNER_REGISTER_UNKNOWN")
    else:
        l.check("UNKNOWN_EXTERNAL_OWNER_DENIED",False)
    l.check("UNKNOWN_OWNER_RECORDED",
            "docker_startup:rogue" in l.controller.snapshot()["unknown"])
    try:
        l.controller.fence()
    except Refused as e:
        l.check("UNKNOWN_OWNER_BLOCKS_MAINTENANCE",
                str(e)=="R16_ROSTER_UNKNOWN_OR_INCOMPLETE")
    else:
        l.check("UNKNOWN_OWNER_BLOCKS_MAINTENANCE",False)
    l.check("NO_FALSE_FENCE",l.controller.snapshot()["mode"]=="OPEN")

def forbidden(l):
    for name in sorted(DENIED):
        try:
            l.controller.admit("online_backup:01",name)
        except Refused as e:
            l.check("MIGRATION_BLOCKED_"+name,
                    str(e)=="R16_MIGRATION_OR_UNKNOWN_ENTRYPOINT_DENIED")
        else:
            l.check("MIGRATION_BLOCKED_"+name,False)
    l.check("ZERO_MIGRATION_MARKERS",not list((l.root/"effects").iterdir()))

def main():
    scenarios=[
        ("HAPPY",ALL,happy),
        ("CROSS_OWNER_HELD",("online_backup","dev_startup","readonly_cli"),held),
        ("OWNER_CRASH",("online_backup","readonly_cli"),crashed),
        ("UNKNOWN",("online_backup","docker_startup"),unknown),
        ("MIGRATION_DENIAL",("online_backup",),forbidden),
    ]
    all_checks=[]
    for name,roles,fn in scenarios:
        group,checks=run_one(name,roles,fn)
        all_checks.extend(checks)
        print("R16_SCENARIO_"+group+"="+str(len(checks))+" PASS",flush=True)
    print("R16_SYNTHETIC_LAB_CHECKS="+str(len(all_checks))+" PASSED="+str(len(all_checks))+" FAILED=0")
    print("R16_LAB_PHASES_CLEANED="+str(len(scenarios))+"/"+str(len(scenarios)))
    print("R16_RESULT="+RESULT)
    print("R16_ORIGINAL_BACKUP_OR_MIGRATION_EXECUTED=FALSE")
    print("R16_REAL_EXTERNAL_INTERLOCK_DEPLOYED=FALSE")
    print("R16_OPEN_GATES=9")
    print("R16_V1_0=NO-GO")

if __name__=="__main__":
    raise SystemExit(main())
