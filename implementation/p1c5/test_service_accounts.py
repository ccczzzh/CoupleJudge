"""P1C-5 real dedicated DB identity versus ordinary app identity (TEMP only).

Linux: use sudo -n -u nobody for service actor; its private vault is
owned by nobody mode 0700, SQLite mode 0600. The ordinary runner app UID
can read a public sibling marker but cannot open or modify the database.

Windows: on ephemeral GitHub-hosted Windows only, create two *distinct*
standard local accounts (p1c5svc..., p1c5app...), set explicit vault DACLs
for service + privileged test supervisor but NOT app, then launch the exact
same disposable actor via CreateProcessWithLogonW under both accounts.
An app-identity process must read public sibling and get PermissionError
on direct os.open(O_RDWR); the service identity must create, verify, and
append a predetermined synthetic row successfully. Both accounts deleted
in finally, no user PC changes.

THIS DOES NOT establish production Windows service isolation/IPC admission.
Privileged CI orchestrator still has access; a real privileged attacker
could change DACLs. Test proves an unprivileged APP IDENTITY has no direct
SQLite access even when running the identical actor code unregistered.
"""
from __future__ import annotations

from contextlib import closing
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from windows_logon import spawn_as
from service_actor import DB_NAME,PUBLIC_NAME

def run_native(argv,timeout=15):
    r=subprocess.run(argv,capture_output=True,text=True,
                     errors="replace",timeout=timeout,check=False)
    if r.returncode:
        raise RuntimeError("P1C5_NATIVE_TOOL_FAILED:"+Path(argv[0]).name+":"+
                           str(r.returncode)+":"+(r.stderr or r.stdout)[-170:])
    return r.stdout

def root_fixture():
    # Use the system TEMP on ephemeral Windows runners so truly separate
    # logon accounts can resolve the same directory. Never on a user PC.
    shared=None
    if (sys.platform=="win32" and
        os.environ.get("GITHUB_ACTIONS")=="true" and
        os.environ.get("GITHUB_REPOSITORY")=="ccczzzh/CoupleJudge" and
        os.environ.get("RUNNER_OS")=="Windows"):
        shared=str(Path(os.environ.get("SystemRoot",r"C:\Windows"))/"Temp")
    td=tempfile.TemporaryDirectory(prefix="BTWN_P1C5_",dir=shared)
    root=Path(td.name)
    vault=root/"vault"
    vault.mkdir()
    public=root/PUBLIC_NAME
    public.write_bytes(b"P1C5 DISPOSABLE ONLY")
    actor=root/"actor.py"
    shutil.copyfile(HERE/"service_actor.py",actor)
    return td,root,vault,public,actor

def linux_run(root,vault,public,actor):
    if not sys.platform.startswith("linux"):
        raise RuntimeError("P1C5_LINUX_REQUIRED")
    sudo=shutil.which("sudo")
    if not sudo:
        raise RuntimeError("P1C5_SUDO_UNAVAILABLE_FAIL_CLOSED")
    nobody="nobody"
    uid=os.getuid()
    gid=os.getgid()
    os.chmod(root,0o755)
    os.chmod(public,0o644)
    os.chmod(actor,0o644)
    run_native([sudo,"-n","chown",nobody,str(vault)])
    run_native([sudo,"-n","chmod","0700",str(vault)])
    def service(command):
        cp=subprocess.run([sudo,"-n","-u",nobody,sys.executable,"-B",
                          str(actor),str(root),command],
                          capture_output=True,text=True,timeout=15,check=False)
        if cp.returncode:
            raise RuntimeError("P1C5_SERVICE_IDENTITY_OPERATION_FAILED:"+
                               command+":"+str(cp.returncode)+":"+cp.stderr[-120:])
    try:
        service("init")
        print("P1C5_LINUX_SERVICE_UID_CREATED_SQLITE=TRUE",flush=True)
        service("verify1")
        probe=subprocess.run([sys.executable,"-B",str(actor),str(root),"probe"],
                             capture_output=True,text=True,timeout=12)
        if probe.returncode!=77:
            raise RuntimeError("P1C5_APP_UID_PROTECTED_DB_OPEN_NOT_DENIED:"+
                               str(probe.returncode))
        print("P1C5_LINUX_APP_UID_PUBLIC_READ_DB_OS_DENIED=TRUE",flush=True)
        attack=subprocess.run([sys.executable,"-B",str(actor),str(root),"append"],
                              capture_output=True,text=True,timeout=12)
        if attack.returncode==0:
            raise RuntimeError("P1C5_UNREGISTERED_APP_UID_WROTE_DB")
        service("verify1")
        print("P1C5_LINUX_UNREGISTERED_APP_WRITE_REJECTED=TRUE",flush=True)
        service("append")
        service("verify2")
        print("P1C5_LINUX_SERVICE_UID_WRITER_ALLOWED=TRUE",flush=True)
    finally:
        # Privileged GitHub test orchestrator regains TEMP tree ownership
        # solely for cleanup; production policy would not grant this.
        run_native([sudo,"-n","chown","-R",str(uid)+":"+str(gid),str(vault)])
        os.chmod(vault,0o700)

def windows_run(root,vault,public,actor):
    if (sys.platform!="win32" or
        os.environ.get("GITHUB_ACTIONS")!="true" or
        os.environ.get("GITHUB_REPOSITORY")!="ccczzzh/CoupleJudge" or
        os.environ.get("RUNNER_OS")!="Windows"):
        raise RuntimeError("P1C5_EPHEMERAL_HOSTED_WINDOWS_ONLY")
    service="p1c5svc"+secrets.token_hex(3)
    app="p1c5app"+secrets.token_hex(3)
    service_pwd="Aa1!"+secrets.token_hex(4)
    app_pwd="Aa1!"+secrets.token_hex(4)
    added=[]
    machine=os.environ.get("COMPUTERNAME","")
    orchestrator=os.environ.get("USERNAME","")
    if not machine or not orchestrator:
        raise RuntimeError("P1C5_HOST_IDENTITY_UNAVAILABLE")
    service_label=machine+"\\"+service
    app_label=machine+"\\"+app
    supervisor_label=machine+"\\"+orchestrator
    if len({service_label,app_label,supervisor_label})!=3:
        raise RuntimeError("P1C5_OS_ACCOUNTS_NOT_DISTINCT")
    try:
        for user,password in ((service,service_pwd),(app,app_pwd)):
            run_native(["net","user",user,password,"/add","/active:yes"],timeout=22)
            added.append(user)
        print("P1C5_WINDOWS_TWO_INDEPENDENT_STANDARD_ACCOUNTS_CREATED=TRUE",
              flush=True)
        # Runner-created root remains disposable. Service/app have traverse,
        # but ONLY service gets rights inside the private vault. No inherited
        # Users/Authenticated Users ACE on the vault or SQLite child files.
        run_native(["icacls",str(root),"/grant",
                    service_label+":(RX)",app_label+":(RX)"])
        run_native(["icacls",str(public),"/grant",
                    service_label+":(R)",app_label+":(R)"])
        run_native(["icacls",str(actor),"/grant",
                    service_label+":(R)",app_label+":(R)"])
        run_native(["icacls",str(vault),"/inheritance:r"])
        run_native(["icacls",str(vault),"/grant:r",
                    service_label+":(OI)(CI)(F)",
                    supervisor_label+":(OI)(CI)(F)",
                    "SYSTEM:(OI)(CI)(F)"])
        def execute(user,password,cmd):
            code,pid=spawn_as(user,password,
                              [sys.executable,"-B",str(actor),str(root),cmd])
            if type(pid) is not int or pid<=0:
                raise RuntimeError("P1C5_OS_CHILD_PID_UNPROVEN")
            return code
        if execute(service,service_pwd,"init")!=0:
            raise RuntimeError("P1C5_SERVICE_ACCOUNT_COULD_NOT_CREATE_DB")
        if execute(service,service_pwd,"verify1")!=0:
            raise RuntimeError("P1C5_SERVICE_CANNOT_VERIFY_INITIAL_DATA")
        print("P1C5_WINDOWS_SERVICE_ACCOUNT_CREATED_SQLITE=TRUE",flush=True)
        # App identity can read sibling but MUST get kernel PermissionError.
        if execute(app,app_pwd,"probe")!=77:
            raise RuntimeError("P1C5_WINDOWS_APP_ACCOUNT_FILE_DENIAL_UNPROVEN")
        print("P1C5_WINDOWS_APP_ACCOUNT_PUBLIC_READ_DB_OS_DENIED=TRUE",flush=True)
        # Same app identity, different unregistered process: still denied.
        if execute(app,app_pwd,"append")==0:
            raise RuntimeError("P1C5_WINDOWS_APP_ACCOUNT_UNREGISTERED_WRITE_SUCCEEDED")
        if execute(service,service_pwd,"verify1")!=0:
            raise RuntimeError("P1C5_APP_ATTEMPT_CHANGED_SERVICE_DATA")
        print("P1C5_WINDOWS_SAME_APP_ACCOUNT_WRITER_DENIED=TRUE",flush=True)
        if execute(service,service_pwd,"append")!=0:
            raise RuntimeError("P1C5_SERVICE_IDENTITY_WRITE_DENIED")
        if execute(service,service_pwd,"verify2")!=0:
            raise RuntimeError("P1C5_SERVICE_POSTWRITE_CONTENTS_INVALID")
        print("P1C5_WINDOWS_SERVICE_ACCOUNT_WRITER_ALLOWED=TRUE",flush=True)
    finally:
        # Never leave accounts behind, even after an OS ACL test failure.
        cleanup_errors=[]
        for username in reversed(added):
            gone=subprocess.run(["net","user",username,"/delete"],
                                capture_output=True,text=True,
                                errors="replace",timeout=20,check=False)
            if gone.returncode:
                cleanup_errors.append(username)
        if cleanup_errors:
            raise RuntimeError("P1C5_WINDOWS_EPHEMERAL_ACCOUNT_CLEANUP_FAILED")
        print("P1C5_WINDOWS_BOTH_EPHEMERAL_ACCOUNTS_DELETED=TRUE",flush=True)

def test_service_identity():
    td,root,vault,public,actor=root_fixture()
    try:
        if sys.platform=="win32":
            windows_run(root,vault,public,actor)
        elif sys.platform.startswith("linux"):
            linux_run(root,vault,public,actor)
        else:
            raise RuntimeError("P1C5_UNSUPPORTED_OS_FAIL_CLOSED")
    finally:
        td.cleanup()
    if root.exists():
        raise RuntimeError("P1C5_TEMP_SERVICE_VAULT_NOT_REMOVED")
    print("P1C5_DISPOSABLE_VAULT_REMOVED=TRUE",flush=True)

class ServiceIdentity(unittest.TestCase):
    def test_different_service_account_blocks_same_app_identity_direct_db(self):
        test_service_identity()

if __name__=="__main__":
    unittest.main()
