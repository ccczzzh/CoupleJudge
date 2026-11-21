"""P1C-4 separate OS account filesystem access on EPHEMERAL CI runners ONLY.

Linux: separate UID 'nobody' reads a sibling public marker but cannot open
the real disposable SQLite file (0600).
Windows: create a disposable standard local Windows account on an ephemeral
GitHub-hosted runner, set explicit test-root/file DACL with icacls, then call
CreateProcessWithLogonW using that independent account. The different-account
child must read a sibling public marker and fail on the SQLite file. It may
not access the protected fixture. Always delete the test account in finally.

No local user machine operations, no real application database or credentials,
no schedule/migration, no production access control change. A same-user
unregistered writer is separately demonstrated to remain possible.
"""
from __future__ import annotations
from contextlib import closing
import ctypes
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest


def _run(argv,timeout=15):
    p=subprocess.run(argv,capture_output=True,text=True,
                     errors="replace",timeout=timeout,check=False)
    if p.returncode!=0:
        raise RuntimeError("NATIVE_TOOL_REJECTED:"+str(argv[0])+":"+str(p.returncode)+
                           ":"+(p.stderr or p.stdout)[-200:])
    return p.stdout


def _spawn_logon(username,password,public,protected):
    """Creates one new child Windows process with independent logon token."""
    from ctypes import wintypes
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    adv=ctypes.WinDLL("advapi32",use_last_error=True)

    class STARTUPINFOW(ctypes.Structure):
        _fields_=[
            ("cb",wintypes.DWORD),
            ("lpReserved",wintypes.LPWSTR),
            ("lpDesktop",wintypes.LPWSTR),
            ("lpTitle",wintypes.LPWSTR),
            ("dwX",wintypes.DWORD),("dwY",wintypes.DWORD),
            ("dwXSize",wintypes.DWORD),("dwYSize",wintypes.DWORD),
            ("dwXCountChars",wintypes.DWORD),("dwYCountChars",wintypes.DWORD),
            ("dwFillAttribute",wintypes.DWORD),("dwFlags",wintypes.DWORD),
            ("wShowWindow",wintypes.WORD),
            ("cbReserved2",wintypes.WORD),
            ("lpReserved2",ctypes.POINTER(wintypes.BYTE)),
            ("hStdInput",wintypes.HANDLE),
            ("hStdOutput",wintypes.HANDLE),
            ("hStdError",wintypes.HANDLE),
        ]
    class PROCESS_INFORMATION(ctypes.Structure):
        _fields_=[("hProcess",wintypes.HANDLE),
                  ("hThread",wintypes.HANDLE),
                  ("dwProcessId",wintypes.DWORD),
                  ("dwThreadId",wintypes.DWORD)]

    adv.CreateProcessWithLogonW.argtypes=[
        wintypes.LPCWSTR,wintypes.LPCWSTR,wintypes.LPCWSTR,
        wintypes.DWORD,wintypes.LPCWSTR,wintypes.LPWSTR,
        wintypes.DWORD,ctypes.c_void_p,wintypes.LPCWSTR,
        ctypes.POINTER(STARTUPINFOW),
        ctypes.POINTER(PROCESS_INFORMATION),
    ]
    adv.CreateProcessWithLogonW.restype=wintypes.BOOL
    kernel.WaitForSingleObject.argtypes=(wintypes.HANDLE,wintypes.DWORD)
    kernel.WaitForSingleObject.restype=wintypes.DWORD
    kernel.GetExitCodeProcess.argtypes=(
        wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD))
    kernel.GetExitCodeProcess.restype=wintypes.BOOL
    kernel.CloseHandle.argtypes=(wintypes.HANDLE,)
    kernel.CloseHandle.restype=wintypes.BOOL

    code=(
        "import os,sys\n"
        "pub,db=sys.argv[1:]\n"
        "try:\n"
        " with open(pub,'rb') as f:f.read(1)\n"
        "except BaseException:sys.exit(82)\n"
        "try:\n"
        " h=os.open(db,os.O_RDWR)\n"
        "except PermissionError:sys.exit(77)\n"
        "except BaseException:sys.exit(83)\n"
        "else:\n"
        " os.close(h);sys.exit(84)\n"
    )
    command=subprocess.list2cmdline([sys.executable,"-B","-c",code,
                                     str(public),str(protected)])
    cmd_buffer=ctypes.create_unicode_buffer(command)
    startup=STARTUPINFOW()
    startup.cb=ctypes.sizeof(startup)
    proc=PROCESS_INFORMATION()
    cwd=str(Path(os.environ.get("SystemRoot",r"C:\Windows"))/"Temp")
    ok=adv.CreateProcessWithLogonW(
        username,".",password,0,sys.executable,cmd_buffer,
        0,None,cwd,ctypes.byref(startup),ctypes.byref(proc))
    if not ok:
        raise RuntimeError("SEPARATE_ACCOUNT_PROCESS_CREATION_REFUSED:"+
                           str(ctypes.get_last_error()))
    try:
        status=kernel.WaitForSingleObject(proc.hProcess,16000)
        if status!=0:
            # Do not wait indefinitely or report this as a deny PASS.
            kernel.TerminateProcess.argtypes=(wintypes.HANDLE,wintypes.UINT)
            kernel.TerminateProcess.restype=wintypes.BOOL
            kernel.TerminateProcess(proc.hProcess,90)
            raise RuntimeError("ALTERNATE_ACCOUNT_PROCESS_DID_NOT_EXIT")
        exit_code=wintypes.DWORD()
        if not kernel.GetExitCodeProcess(proc.hProcess,
                                         ctypes.byref(exit_code)):
            raise RuntimeError("ALTERNATE_ACCOUNT_EXIT_NOT_READABLE")
        return int(exit_code.value),int(proc.dwProcessId)
    finally:
        kernel.CloseHandle(proc.hThread)
        kernel.CloseHandle(proc.hProcess)


def _windows_other_account(root,db,public):
    # Never create, delete or modify an actual user's local accounts.
    if (os.environ.get("GITHUB_ACTIONS")!="true"
        or os.environ.get("GITHUB_REPOSITORY")!="ccczzzh/CoupleJudge"
        or os.environ.get("RUNNER_OS")!="Windows"):
        raise RuntimeError("ALTERNATE_ACCOUNT_TEST_REQUIRES_EPHEMERAL_GITHUB_RUNNER")
    user="p1c4"+secrets.token_hex(4)
    # net.exe prompts interactively for passwords longer than 14 characters
    # on some Windows runners. Use a randomized 12-character test-only secret.
    password="Aa1!"+secrets.token_hex(4)
    created=False
    try:
        _run(["net","user",user,password,"/add","/active:yes"],timeout=20)
        created=True
        print("P1C4_EPHEMERAL_SEPARATE_ACCOUNT_CREATED=TRUE",flush=True)
        machine=os.environ.get("COMPUTERNAME","")
        if not machine:raise RuntimeError("HOST_COMPUTER_NAME_MISSING")
        alternate=machine+"\\"+user
        owner=machine+"\\"+os.environ.get("USERNAME","")
        if owner==alternate or not owner.split("\\")[-1]:
            raise RuntimeError("SEPARATE_ACCOUNT_SAME_OWNER")
        _run(["icacls",str(root),"/grant",
              alternate+":(OI)(CI)(RX)"])
        _run(["icacls",str(public),"/grant",alternate+":(R)"])
        # Protected SQLite gets NO inherited Users ACE; owner and SYSTEM
        # remain able to use the fixture. Keep this under an isolated TEMP
        # tree only, never on a user path.
        _run(["icacls",str(db),"/inheritance:r"])
        _run(["icacls",str(db),"/grant:r",
              owner+":(F)","SYSTEM:(F)","BUILTIN\\Administrators:(F)"])
        with closing(sqlite3.connect(db)) as read:
            if read.execute("SELECT count(*) FROM events").fetchone()[0]!=1:
                raise RuntimeError("OWNER_CANNOT_READ_PROTECTED_DB")
        exit_code,child_pid=_spawn_logon(user,password,public,db)
        if child_pid<=0:
            raise RuntimeError("ALTERNATE_OS_PID_UNAVAILABLE")
        # 77 means that the DIFFERENT-account process READ the public
        # marker then got PermissionError on database os.open(O_RDWR).
        # 82 = public sibling unavailable; 83=other failure; 84=open
        # succeeded. All fail closed.
        if exit_code!=77:
            raise RuntimeError("ACTUAL_OTHER_ACCOUNT_DENIAL_NOT_PROVEN:"+
                               str(exit_code))
        print("P1C4_WINDOWS_ACTUAL_DIFFERENT_ACCOUNT_FILE_DENIED=TRUE",flush=True)
        print("P1C4_WINDOWS_SEPARATE_ACCOUNT_PROCESS_PID_VERIFIED=TRUE",flush=True)
    finally:
        if created:
            done=subprocess.run(["net","user",user,"/delete"],
                                capture_output=True,text=True,timeout=20,
                                check=False)
            if done.returncode!=0:
                raise RuntimeError("EPHEMERAL_WINDOWS_ACCOUNT_CLEANUP_FAILED")
            print("P1C4_EPHEMERAL_SEPARATE_ACCOUNT_REMOVED=TRUE",flush=True)


def _linux_other_uid(root,db,public):
    sudo=shutil.which("sudo")
    if not sudo:raise RuntimeError("LINUX_UID_HELPER_MISSING")
    os.chmod(root,0o755)
    os.chmod(public,0o644)
    os.chmod(db,0o600)
    code=(
        "import os,sys;"
        "pub,db=sys.argv[1:];"
        "a=open(pub,'rb');a.read();a.close();"
        "os.open(db,os.O_RDWR)")
    p=subprocess.run([sudo,"-n","-u","nobody",sys.executable,
                      "-B","-c",code,str(public),str(db)],
                     capture_output=True,text=True,timeout=15,check=False)
    if p.returncode==0 or "PermissionError" not in p.stderr:
        raise RuntimeError("LINUX_DIFFERENT_UID_DENIAL_UNPROVEN:"+
                           str(p.returncode)+":"+p.stderr[-150:])
    print("P1C4_LINUX_SEPARATE_UID_PUBLIC_READ_AND_DB_DENIAL=TRUE",flush=True)


def check_access():
    with tempfile.TemporaryDirectory(prefix="BTWN_P1C4_OSACL_") as d:
        root=Path(d)
        db=root/"ACCESS_ONLY.sqlite3"
        public=root/"PUBLIC_READABLE.txt"
        public.write_text("THIS_IS_A_DISPOSABLE_FIXTURE",encoding="utf-8")
        with closing(sqlite3.connect(db)) as connection:
            connection.execute("CREATE TABLE events(note TEXT)")
            connection.execute("INSERT INTO events(note) VALUES ('TEMP')")
            connection.commit()
        if sys.platform=="win32":
            _windows_other_account(root,db,public)
        elif sys.platform.startswith("linux"):
            _linux_other_uid(root,db,public)
        else:
            raise RuntimeError("P1C4_UNSUPPORTED_OS_FAIL_CLOSED")
        # In both environments same owner still bypasses: do not ever
        # claim that file ACL alone has solved mandatory Writer enrolment.
        source=("import sqlite3,sys;"
                "c=sqlite3.connect(sys.argv[1]);"
                "c.execute('INSERT INTO events(note) VALUES (?)',('BYPASS',));"
                "c.commit();c.close()")
        same=subprocess.run([sys.executable,"-B","-c",source,str(db)],
                            capture_output=True,text=True,timeout=10)
        with closing(sqlite3.connect(db)) as connection:
            count=connection.execute("SELECT count(*) FROM events").fetchone()[0]
        if same.returncode!=0 or count!=2:
            raise RuntimeError("SAME_OWNER_BYPASS_NOT_REPRODUCED")
        print("P1C4_SAME_ACCOUNT_UNMANAGED_WRITER_STILL_POSSIBLE=TRUE",flush=True)
    print("P1C4_ALL_OS_ACL_FIXTURES_CLEANED=TRUE",flush=True)


class IndependentAccountACL(unittest.TestCase):
    def test_actual_independent_account_or_uid_file_access(self):
        check_access()


if __name__=="__main__":unittest.main()
