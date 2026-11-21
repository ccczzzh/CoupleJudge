"""P1C-3 actual OS filesystem access check, disposable SQLite fixture only.

Linux: an independent OS process running under 'nobody' (different UID) must
be denied by a 0700 TEMP root and 0600 database file; same-UID subprocess
is still permitted, demonstrating the remaining bypass.

Windows: use a kernel CreateRestrictedToken with a RESTRICTED_CODE
restricting SID, impersonate it on the calling thread, and require CreateFileW
to deny access. This does NOT prove Windows separate-account CreateProcess,
file DACL/SID deployment policy or arbitrary same-user writer exclusion.

All platform cases FAIL if native enforcement is unavailable. No skip/pass.
"""
from __future__ import annotations

from contextlib import closing
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


def _make_fixture(path):
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE events(note TEXT)")
        db.execute("INSERT INTO events(note) VALUES ('P1C3_OS_ACL')")
        db.commit()


def _windows_restricted_access_denied(path):
    import ctypes
    from ctypes import wintypes

    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    adv=ctypes.WinDLL("advapi32",use_last_error=True)
    PROCESS_TOKEN_QUERY=0x0008
    PROCESS_TOKEN_DUPLICATE=0x0002
    PROCESS_TOKEN_IMPERSONATE=0x0004
    root_token=wintypes.HANDLE()
    restricted=wintypes.HANDLE()
    restricted_sid=ctypes.c_void_p()
    class SID_AND_ATTRIBUTES(ctypes.Structure):
        _fields_=[("Sid",ctypes.c_void_p),("Attributes",wintypes.DWORD)]
    kernel.GetCurrentProcess.restype=wintypes.HANDLE
    kernel.CloseHandle.argtypes=(wintypes.HANDLE,)
    kernel.CloseHandle.restype=wintypes.BOOL
    adv.OpenProcessToken.argtypes=(
        wintypes.HANDLE,wintypes.DWORD,ctypes.POINTER(wintypes.HANDLE))
    adv.OpenProcessToken.restype=wintypes.BOOL
    adv.ConvertStringSidToSidW.argtypes=(wintypes.LPCWSTR,ctypes.POINTER(ctypes.c_void_p))
    adv.ConvertStringSidToSidW.restype=wintypes.BOOL
    adv.CreateRestrictedToken.argtypes=(
        wintypes.HANDLE,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,
        wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,
        ctypes.POINTER(SID_AND_ATTRIBUTES),ctypes.POINTER(wintypes.HANDLE))
    adv.CreateRestrictedToken.restype=wintypes.BOOL
    adv.ImpersonateLoggedOnUser.argtypes=(wintypes.HANDLE,)
    adv.ImpersonateLoggedOnUser.restype=wintypes.BOOL
    adv.RevertToSelf.argtypes=()
    adv.RevertToSelf.restype=wintypes.BOOL
    kernel.LocalFree.argtypes=(ctypes.c_void_p,)
    kernel.LocalFree.restype=ctypes.c_void_p
    kernel.CreateFileW.argtypes=(
        wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,
        wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE)
    kernel.CreateFileW.restype=wintypes.HANDLE

    GENERIC_READ=0x80000000
    GENERIC_WRITE=0x40000000
    SHARE_ALL=0x00000001|0x00000002|0x00000004
    OPEN_EXISTING=3
    FILE_ATTRIBUTE_NORMAL=0x80
    INVALID_HANDLE_VALUE=ctypes.c_void_p(-1).value

    def open_file():
        handle=kernel.CreateFileW(
            str(path),GENERIC_READ|GENERIC_WRITE,SHARE_ALL,
            None,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,None)
        value=ctypes.cast(handle,ctypes.c_void_p).value
        if value!=INVALID_HANDLE_VALUE and value is not None:
            kernel.CloseHandle(handle)
            return (True,0)
        return (False,ctypes.get_last_error())

    good,why=open_file()
    if not good:
        raise RuntimeError("OWNER_CANNOT_ACCESS_OWN_DISPOSABLE_FILE:"+str(why))
    if not adv.OpenProcessToken(
        kernel.GetCurrentProcess(),
        PROCESS_TOKEN_DUPLICATE|PROCESS_TOKEN_QUERY|PROCESS_TOKEN_IMPERSONATE,
        ctypes.byref(root_token)):
        raise RuntimeError("WINDOWS_OPEN_PROCESS_TOKEN_FAILED")
    try:
        # S-1-5-12 = restricted code SID. Restricting SID must ALSO be
        # granted access in a DACL to pass AccessCheck; TEMP DACL does not.
        if not adv.ConvertStringSidToSidW(
                "S-1-5-12",ctypes.byref(restricted_sid)):
            raise RuntimeError("WINDOWS_RESTRICTED_SID_FAILED")
        restricting=(SID_AND_ATTRIBUTES*1)()
        restricting[0].Sid=restricted_sid.value
        restricting[0].Attributes=0
        if not adv.CreateRestrictedToken(
            root_token,0,0,None,0,None,1,restricting,
            ctypes.byref(restricted)):
            raise RuntimeError("WINDOWS_CREATE_RESTRICTED_TOKEN_FAILED:"+
                               str(ctypes.get_last_error()))
        if not adv.ImpersonateLoggedOnUser(restricted):
            raise RuntimeError("WINDOWS_RESTRICTED_IMPERSONATION_FAILED:"+
                               str(ctypes.get_last_error()))
        try:
            allowed,code=open_file()
        finally:
            if not adv.RevertToSelf():
                raise RuntimeError("WINDOWS_REVERT_IMPERSONATION_FAILED")
        if allowed:
            raise RuntimeError("RESTRICTED_OS_IDENTITY_OPENED_PROTECTED_SQLITE")
        if code!=5:
            raise RuntimeError("WINDOWS_DENIED_FOR_UNEXPECTED_REASON:"+str(code))
        return True
    finally:
        if restricted.value:kernel.CloseHandle(restricted)
        if restricted_sid.value:kernel.LocalFree(restricted_sid)
        if root_token.value:kernel.CloseHandle(root_token)


def os_boundary():
    with tempfile.TemporaryDirectory(prefix="BTWN_P1B4_P1C3_") as temp:
        root=Path(temp)
        source=root/"ACCESS_TEST.sqlite3"
        _make_fixture(source)
        os.chmod(root,0o700)
        os.chmod(source,0o600)
        with closing(sqlite3.connect(source)) as db:
            if db.execute("SELECT count(*) FROM events").fetchone()[0]!=1:
                raise AssertionError("OWNER_CANNOT_READ_TEMP_DATABASE")
        print("P1C3_OS_ORIGINAL_OWNER_CAN_READ=TRUE",flush=True)

        if sys.platform.startswith("linux"):
            sudo=__import__("shutil").which("sudo")
            if not sudo:
                raise AssertionError("LINUX_SEPARATE_UID_HELPER_NOT_AVAILABLE")
            code=(
                "import os,sys;"
                "os.open(sys.argv[1],os.O_RDWR);"
                "print('ERROR_UNEXPECTEDLY_OPENED')")
            denied=subprocess.run([
                sudo,"-n","-u","nobody",sys.executable,"-B",
                "-c",code,str(source)],
                capture_output=True,text=True,timeout=10,check=False)
            if denied.returncode==0 or "PermissionError" not in denied.stderr:
                raise AssertionError("LINUX_OTHER_UID_OS_DENIAL_UNPROVEN:"+
                                     denied.stderr[-200:])
            print("P1C3_LINUX_SEPARATE_UID_PROCESS_DENIED=TRUE",flush=True)
        elif sys.platform=="win32":
            if not _windows_restricted_access_denied(source):
                raise AssertionError("WIN32_RESTRICTED_TOKEN_DENIAL_UNPROVEN")
            print("P1C3_WINDOWS_RESTRICTED_TOKEN_NATIVE_ACCESS_DENIED=TRUE",flush=True)
            print("P1C3_WINDOWS_SEPARATE_ACCOUNT_PROCESS_TESTED=FALSE",flush=True)
        else:
            raise AssertionError("UNSUPPORTED_OS_FAIL_CLOSED")

        # The original Windows/Ubuntu SAME OWNER can still open the file
        # without an admission broker: OS identity isolation alone does not
        # restrict arbitrary same-user scripts.
        raw=("import sqlite3,sys;"
             "db=sqlite3.connect(sys.argv[1]);"
             "db.execute('INSERT INTO events(note) VALUES (?)',('BYPASS',));"
             "db.commit();db.close()")
        permitted=subprocess.run([sys.executable,"-B","-c",raw,str(source)],
                                 capture_output=True,text=True,timeout=10)
        if permitted.returncode!=0:
            raise AssertionError("SAME_OWNER_BYPASS_NOT_REPRODUCED:"+
                                 permitted.stderr[-200:])
        with closing(sqlite3.connect(source)) as db:
            if db.execute("SELECT count(*) FROM events").fetchone()[0]!=2:
                raise AssertionError("SAME_OWNER_WRITER_BYPASS_NOT_CONFIRMED")
        print("P1C3_UNMANAGED_SAME_UID_WRITER_STILL_POSSIBLE=TRUE",flush=True)
        print("P1C3_ALL_OS_WRITERS_MANDATORILY_ENROLLED=FALSE",flush=True)
    print("P1C3_DISPOSABLE_OS_ACL_ROOT_CLEANED=TRUE",flush=True)


class ACLTests(unittest.TestCase):
    def test_real_os_token_access_and_same_user_bypass(self):
        os_boundary()


if __name__=="__main__":unittest.main()
