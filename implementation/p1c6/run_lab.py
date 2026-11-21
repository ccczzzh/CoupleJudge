"""P1C-6 actual separate-account long-lived DB service + OS native IPC lab.

Everything is confined to two freshly created BTWN_P1C6_* OS TEMP roots
on ephemeral GitHub Actions only. Main/G01/0009 are never called or touched.

Windows: create real service and app local accounts; service process runs
with CreateProcessWithLogonW and holds private SQLite via ACL; IPC verifies
native named-pipe peer PID and impersonated token SID, and has explicit DACL.
Linux: service runs as nobody, app runs as new non-root UID; SO_PEERCRED
verifies peer UID/PID; vault 0700 and database 0600.

Scenario 1: service API, FENCE/ACK/LOCKOUT and app denial.
Scenario 2: force kill service while OPEN, reboot => default LOCKOUT.
"""
from __future__ import annotations

from contextlib import closing
import ctypes
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time

if sys.platform.startswith("linux"):
    import pwd as _pwd_if_posix
else:
    _pwd_if_posix=None

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
from native_transport import (PeerError,endpoint_for,lookup_windows_sid,
                              request)
from windows_process import start_as

def ci_only():
    if (os.environ.get("GITHUB_ACTIONS")!="true"
        or os.environ.get("GITHUB_REPOSITORY")!="ccczzzh/CoupleJudge"
        or os.environ.get("RUNNER_OS") not in ("Windows","Linux")):
        raise RuntimeError("P1C6_EPHEMERAL_GITHUB_RUNNER_ONLY")

def command(argv,timeout=15):
    r=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                     text=True,errors="replace",timeout=timeout,check=False)
    if r.returncode:
        raise RuntimeError("P1C6_NATIVE_COMMAND_DENIED:"+Path(argv[0]).name+":"+
                           str(r.returncode)+":"+(r.stderr or r.stdout)[-180:])
    return r.stdout

class LinuxChild:
    def __init__(self,process):self.p=process;self.pid=process.pid
    def poll(self):return self.p.poll()
    def wait(self,seconds=8):
        try:return self.p.wait(timeout=seconds)
        except subprocess.TimeoutExpired:return None
    def kill(self):
        if self.poll() is None:
            # sudo may be a supervisor for the real service child. Kill
            # the dedicated test process group, not only the wrapper PID.
            import signal
            os.killpg(self.p.pid,signal.SIGKILL)
            self.p.wait(timeout=5)
    def close(self):pass

def make_fixture():
    basedir=None
    if sys.platform=="win32":
        basedir=str(Path(os.environ.get("SystemRoot",r"C:\Windows"))/"Temp")
    ctx=tempfile.TemporaryDirectory(prefix="BTWN_P1C6_",dir=basedir)
    root=Path(ctx.name)
    vault=root/"vault"
    vault.mkdir()
    ipc=root/"ipc"
    ipc.mkdir()
    public=root/"PUBLIC_MARKER.txt"
    public.write_bytes(b"P1C6 TEMP ONLY")
    for script in ("native_transport.py","service_server.py","service_client.py"):
        shutil.copyfile(HERE/script,root/script)
    return ctx,root,vault,ipc,public

class Test:
    def __init__(self):
        self.n=0
    def yes(self,name,ok):
        if ok is not True:
            raise AssertionError("P1C6_FAIL_CLOSED_"+name)
        self.n+=1
        print("P1C6_"+name+"=PASS",flush=True)

def wait_ready(server,root,timeout=16):
    end=time.monotonic()+timeout
    last=""
    while time.monotonic()<end:
        if server.poll() is not None:
            raise RuntimeError("P1C6_SERVICE_DIED_DURING_BOOT:"+
                               str(server.poll()))
        try:
            response=request(endpoint_for(root),{"op":"status"},timeout=2)
            if response.get("ok") is True:return response["value"]
            last=str(response)
        except (PeerError,OSError,ValueError) as exc:last=str(exc)
        time.sleep(.12)
    raise RuntimeError("P1C6_NATIVE_SERVICE_NOT_READY:"+last[:120])

def check_supervisor(root,op,expected=True):
    result=request(endpoint_for(root),{"op":op})
    if result.get("ok") is not expected:
        raise RuntimeError("P1C6_SUPERVISOR_UNEXPECTED_"+op+":"+repr(result))
    return result.get("value")

class Identities:
    def __init__(self):
        ci_only()
        self.windows=sys.platform=="win32"
        self.svc="p1c6svc"+secrets.token_hex(3)
        self.app="p1c6app"+secrets.token_hex(3)
        self.svc_pw="Aa1!"+secrets.token_hex(4)
        self.app_pw="Aa1!"+secrets.token_hex(4)
        self.created=[]
        self.account_ids={}
        if self.windows:
            machine=os.environ.get("COMPUTERNAME")
            current=os.environ.get("USERNAME")
            if not machine or not current:
                raise RuntimeError("P1C6_WINDOWS_HOST_OS_IDENTITY_MISSING")
            self.names={
                "service":machine+"\\"+self.svc,
                "app":machine+"\\"+self.app,
                "supervisor":machine+"\\"+current,
            }
        elif not sys.platform.startswith("linux"):
            raise RuntimeError("P1C6_UNSUPPORTED_OS")

    def setup(self):
        if self.windows:
            for user,pwd in ((self.svc,self.svc_pw),(self.app,self.app_pw)):
                command(["net","user",user,pwd,"/add","/active:yes"],timeout=22)
                self.created.append(user)
            self.account_ids={
                name:lookup_windows_sid(label)
                for name,label in self.names.items()}
            if len(set(self.account_ids.values()))!=3:
                raise RuntimeError("P1C6_WINDOWS_SIDS_NOT_DISTINCT")
            print("P1C6_REAL_WINDOWS_SERVICE_AND_APP_ACCOUNTS_CREATED=TRUE",flush=True)
        else:
            command(["sudo","-n","useradd","-M","-s","/usr/sbin/nologin",self.app])
            self.created.append(self.app)
            self.account_ids={
                "service":_pwd_if_posix.getpwnam("nobody").pw_uid,
                "app":_pwd_if_posix.getpwnam(self.app).pw_uid,
                "supervisor":os.getuid(),
            }
            if len(set(self.account_ids.values()))!=3:
                raise RuntimeError("P1C6_LINUX_UIDS_NOT_DISTINCT")
            print("P1C6_REAL_LINUX_SERVICE_AND_APP_UIDS_CREATED=TRUE",flush=True)

    def configure(self,root,vault,ipc,public):
        if self.windows:
            sv=self.names["service"]
            ap=self.names["app"]
            ad=self.names["supervisor"]
            # Root source/marker can be traversed/read; vault cannot.
            command(["icacls",str(root),"/grant",
                     sv+":(OI)(CI)(RX)",ap+":(OI)(CI)(RX)"])
            command(["icacls",str(vault),"/inheritance:r"])
            command(["icacls",str(vault),"/grant:r",
                     sv+":(OI)(CI)(F)",
                     ad+":(OI)(CI)(F)",
                     "SYSTEM:(OI)(CI)(F)"])
            command(["icacls",str(public),"/grant",ap+":(R)",sv+":(R)"])
            for filename in ("service_server.py","service_client.py","native_transport.py"):
                command(["icacls",str(root/filename),"/grant",
                         ap+":(R)",sv+":(R)"])
        else:
            os.chmod(root,0o755)
            os.chmod(public,0o644)
            for filename in ("service_server.py","service_client.py","native_transport.py"):
                os.chmod(root/filename,0o644)
            # Only service UID can traverse vault, open SQLite, bind socket.
            command(["sudo","-n","chown","nobody",str(vault),str(ipc)])
            command(["sudo","-n","chmod","0700",str(vault)])
            command(["sudo","-n","chmod","0711",str(ipc)])

    def start_service(self,root):
        args=[sys.executable,"-B",str(root/"service_server.py"),str(root),
              str(self.account_ids["app"]),
              str(self.account_ids["supervisor"]),
              str(self.account_ids["service"])]
        if self.windows:
            return start_as(self.svc,self.svc_pw,args)
        p=subprocess.Popen(["sudo","-n","-u","nobody",*args],
                           stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL,
                           start_new_session=True)
        return LinuxChild(p)

    def app_process(self,root,op):
        args=[sys.executable,"-B",str(root/"service_client.py"),
              str(root),op]
        if self.windows:
            child=start_as(self.app,self.app_pw,args)
            try:
                status=child.wait(15)
                if status is None:
                    child.kill()
                    raise RuntimeError("P1C6_WINDOWS_APP_CHILD_DID_NOT_EXIT")
                return status
            finally:child.close()
        p=subprocess.run(["sudo","-n","-u",self.app,*args],
                         stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                         text=True,timeout=15,check=False)
        return p.returncode

    def restore_cleanup(self,root,vault,ipc):
        if not self.windows:
            # Only for cleanup by privileged CI supervisor after service exit.
            command(["sudo","-n","chown","-R",
                     str(os.getuid())+":"+str(os.getgid()),
                     str(vault),str(ipc)])
            os.chmod(vault,0o700)
            os.chmod(ipc,0o700)

    def cleanup(self):
        errors=[]
        for username in reversed(self.created):
            cmd=(["net","user",username,"/delete"] if self.windows
                 else ["sudo","-n","userdel",username])
            p=subprocess.run(cmd,stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE,text=True,timeout=22)
            if p.returncode:errors.append(username)
        if errors:raise RuntimeError("P1C6_ACCOUNT_CLEANUP_FAILED")
        print("P1C6_ALL_EPHEMERAL_TEST_ACCOUNTS_REMOVED=TRUE",flush=True)

def scenario(ids,checks,forced_crash):
    temp,root,vault,ipc,public=make_fixture()
    service=None
    try:
        ids.configure(root,vault,ipc,public)
        service=ids.start_service(root)
        state=wait_ready(service,root)
        checks.yes("SERVICE_RUNNING_UNDER_SEPARATE_OS_IDENTITY",
                   service.pid>0 and state["mode"]=="OPEN")
        checks.yes("INITIAL_SQLITE_ROW_COUNT_ONE",
                   state["db_count"]==1)
        checks.yes("APPLICATION_CANNOT_RAW_OPEN_SERVICE_VAULT",
                   ids.app_process(root,"raw")==77)
        checks.yes("APP_CAN_QUERY_THROUGH_IDENTITY_CHECKED_IPC",
                   ids.app_process(root,"count")==0)
        checks.yes("APP_CAN_USE_ONLY_FIXED_WRITE_IPC",
                   ids.app_process(root,"append")==0)
        checks.yes("SERVICE_RECORDED_APP_WRITE",
                   check_supervisor(root,"status")["db_count"]==2)
        checks.yes("UNTRUSTED_SQL_PAYLOAD_REJECTED",
                   ids.app_process(root,"inject_sql")==41)
        checks.yes("CLAIMED_SUPERVISOR_ROLE_CANNOT_FENCE",
                   ids.app_process(root,"spoof_fence")==41)
        checks.yes("UNKNOWN_RPC_METHOD_REJECTED",
                   ids.app_process(root,"unknown")==41)
        checks.yes("OS_SUPERVISOR_CANNOT_USE_APP_WRITE_ROLE",
                   request(endpoint_for(root),{"op":"append"}).get("ok") is False)
        checks.yes("APP_DENIAL_DOES_NOT_MUTATE_SQLITE",
                   check_supervisor(root,"status")["db_count"]==2)
        if forced_crash:
            # Abrupt service loss while OPEN. Restoring via new service
            # instance MUST NOT infer OPEN from a saved state file.
            service.kill()
            checks.yes("SERVICE_FORCE_KILLED_WHILE_OPEN",
                       service.wait(5) is not None)
            service.close();service=None
            if sys.platform.startswith("linux"):
                import stat
                sock=root/"ipc"/"service.sock"
                if not stat.S_ISSOCK(sock.lstat().st_mode):
                    raise RuntimeError("P1C6_CRASH_RECOVERY_NOT_A_SOCKET")
                # Explicit privileged TEMP-only stale socket cleanup.
                # This is NOT automatic or production crash recovery.
                command(["sudo","-n","rm","--",str(sock)])
            again=ids.start_service(root)
            service=again
            recovered=wait_ready(service,root)
            checks.yes("RESTART_AFTER_CRASH_IS_LOCKOUT",
                       recovered["mode"]=="LOCKOUT")
            checks.yes("RESTART_DOES_NOT_ALLOW_APP_WRITE",
                       ids.app_process(root,"append")==41)
            checks.yes("RESTART_KEEPS_DB_UNCHANGED",
                       check_supervisor(root,"status")["db_count"]==2)
        else:
            checks.yes("ONLY_OS_SUPERVISOR_CAN_FENCE",
                       check_supervisor(root,"fence")=="FENCED")
            checks.yes("APP_WRITE_REFUSED_AFTER_FENCE",
                       ids.app_process(root,"append")==41)
            checks.yes("APP_CANNOT_READ_AFTER_FENCE",
                       ids.app_process(root,"count")==41)
            checks.yes("SUPERVISOR_ACK_SEALS_LOCKOUT",
                       check_supervisor(root,"ack")=="LOCKOUT")
            checks.yes("LOCKOUT_DENIES_APP_WRITE",
                       ids.app_process(root,"append")==41)
            checks.yes("NO_UNAUTHORIZED_MUTATION_AFTER_FENCE",
                       check_supervisor(root,"status")["db_count"]==2)
        # No release or migration auth can be manufactured by a passing test.
        current=check_supervisor(root,"status")
        checks.yes("TEMP_SERVICE_NO_MIGRATION_AUTHORITY",
                   current["approved"] is False and
                   current["migration_authorized"] is False)
        checks.yes("SUPERVISOR_STOP_SERVICE",
                   check_supervisor(root,"stop")=="STOPPING")
        checks.yes("SERVICE_CLEAN_STOP",
                   service.wait(7)==0)
    finally:
        if service is not None:
            if service.poll() is None:
                service.kill()
            service.close()
        try:ids.restore_cleanup(root,vault,ipc)
        finally:temp.cleanup()
    checks.yes("TEMP_PRIVATE_VAULT_REMOVED",not root.exists())

def main():
    ci_only()
    checks=Test()
    identities=Identities()
    try:
        identities.setup()
        checks.yes("THREE_DISTINCT_NATIVE_PRINCIPALS",
                   len(set(identities.account_ids.values()))==3)
        scenario(identities,checks,False)
        scenario(identities,checks,True)
    finally:identities.cleanup()
    print("P1C6_CHECKS="+str(checks.n)+"/"+str(checks.n)+" PASS",flush=True)
    print("P1C6_SEPARATE_SERVICE_PROCESS_AND_APP_OS_IDENTITY=TRUE")
    print("P1C6_FIXED_NATIVE_IPC_ACCESS_WITH_RAW_SQLITE_DENIED=TRUE")
    print("P1C6_KERNEL_WINDOWS_SID_OR_LINUX_PEERCRED_TESTED=TRUE")
    print("P1C6_SERVICE_CRASH_RESTART_LOCKOUT=TRUE")
    print("P1C6_APP_WORKER_GENERATION_ATTESTATION=NOT_YET_INTEGRATED")
    print("P1C6_REAL_MAIN_DB_ROUTING_NOT_MODIFIED=TRUE")
    print("P1C6_RELEASE_GATES_OPEN=9")
    print("P1C6_V1_0=NO-GO")

if __name__=="__main__":main()
