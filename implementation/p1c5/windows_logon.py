"""P1C-5 Windows separate-account child launcher for disposable CI ONLY.

Uses CreateProcessWithLogonW so the SQLite actor really executes as the
named local service/app account. This is NOT Windows service installation,
a production credential store, or a secure privileged broker.
"""
from __future__ import annotations
import ctypes
from ctypes import wintypes
import os
import subprocess
import sys

def spawn_as(username,password,argv,timeout_ms=20000):
    if (sys.platform!="win32" or
        os.environ.get("GITHUB_ACTIONS")!="true" or
        os.environ.get("GITHUB_REPOSITORY")!="ccczzzh/CoupleJudge" or
        os.environ.get("RUNNER_OS")!="Windows"):
        raise RuntimeError("P1C5_EPHEMERAL_WINDOWS_RUNNER_ONLY")
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    adv=ctypes.WinDLL("advapi32",use_last_error=True)

    class STARTUPINFOW(ctypes.Structure):
        _fields_=[
            ("cb",wintypes.DWORD),("lpReserved",wintypes.LPWSTR),
            ("lpDesktop",wintypes.LPWSTR),("lpTitle",wintypes.LPWSTR),
            ("dwX",wintypes.DWORD),("dwY",wintypes.DWORD),
            ("dwXSize",wintypes.DWORD),("dwYSize",wintypes.DWORD),
            ("dwXCountChars",wintypes.DWORD),
            ("dwYCountChars",wintypes.DWORD),
            ("dwFillAttribute",wintypes.DWORD),("dwFlags",wintypes.DWORD),
            ("wShowWindow",wintypes.WORD),("cbReserved2",wintypes.WORD),
            ("lpReserved2",ctypes.POINTER(wintypes.BYTE)),
            ("hStdInput",wintypes.HANDLE),("hStdOutput",wintypes.HANDLE),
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
    kernel.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD]
    kernel.WaitForSingleObject.restype=wintypes.DWORD
    kernel.GetExitCodeProcess.argtypes=[
        wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
    kernel.GetExitCodeProcess.restype=wintypes.BOOL
    kernel.TerminateProcess.argtypes=[wintypes.HANDLE,wintypes.UINT]
    kernel.TerminateProcess.restype=wintypes.BOOL
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    kernel.CloseHandle.restype=wintypes.BOOL

    if (type(username) is not str or not username.startswith("p1c5")
        or type(password) is not str or len(password)<10 or
        type(argv) is not list or not argv or argv[0]!=sys.executable):
        raise RuntimeError("P1C5_INVALID_LAB_ACCOUNT_OR_EXEC")
    cmd=ctypes.create_unicode_buffer(subprocess.list2cmdline(argv))
    startup=STARTUPINFOW()
    startup.cb=ctypes.sizeof(startup)
    p=PROCESS_INFORMATION()
    cwd=os.path.join(os.environ.get("SystemRoot",r"C:\Windows"),"Temp")
    if not adv.CreateProcessWithLogonW(username,".",password,0,
                                      sys.executable,cmd,0,None,cwd,
                                      ctypes.byref(startup),ctypes.byref(p)):
        raise RuntimeError("P1C5_SEPARATE_ACCOUNT_PROCESS_LAUNCH_DENIED:"+
                           str(ctypes.get_last_error()))
    try:
        if kernel.WaitForSingleObject(p.hProcess,timeout_ms)!=0:
            kernel.TerminateProcess(p.hProcess,92)
            raise RuntimeError("P1C5_SEPARATE_ACCOUNT_PROCESS_TIMEOUT")
        exitcode=wintypes.DWORD()
        if not kernel.GetExitCodeProcess(p.hProcess,ctypes.byref(exitcode)):
            raise RuntimeError("P1C5_ALT_IDENTITY_EXIT_UNREADABLE")
        return int(exitcode.value),int(p.dwProcessId)
    finally:
        kernel.CloseHandle(p.hThread)
        kernel.CloseHandle(p.hProcess)
