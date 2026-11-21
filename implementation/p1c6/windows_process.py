"""Start long-running TEMP service as a real distinct Windows logon account.

Never use on local machines: only one-time hosted GitHub Windows runner.
The parent retains the OS process handle for explicit cleanup and crash test.
No Windows service installation or persistent credentials.
"""
from __future__ import annotations
import ctypes
from ctypes import wintypes
import os
import subprocess
import sys

def require_ci():
    if (sys.platform!="win32"
        or os.environ.get("GITHUB_ACTIONS")!="true"
        or os.environ.get("GITHUB_REPOSITORY")!="ccczzzh/CoupleJudge"
        or os.environ.get("RUNNER_OS")!="Windows"):
        raise RuntimeError("P1C6_WINDOWS_EPHEMERAL_CI_ONLY")

class WindowsChild:
    def __init__(self,process,thread,pid,kernel):
        self.process=process;self.thread=thread;self.pid=pid;self.k=kernel
        self.closed=False
    def poll(self):
        state=self.k.WaitForSingleObject(self.process,0)
        if state==258:return None
        if state!=0:raise RuntimeError("WINDOWS_SERVICE_WAIT_FAILED")
        code=wintypes.DWORD()
        if not self.k.GetExitCodeProcess(self.process,ctypes.byref(code)):
            raise RuntimeError("WINDOWS_SERVICE_EXIT_UNREADABLE")
        return int(code.value)
    def wait(self,seconds=8):
        state=self.k.WaitForSingleObject(self.process,int(seconds*1000))
        if state!=0:return None
        return self.poll()
    def kill(self):
        if not self.closed and self.poll() is None:
            if not self.k.TerminateProcess(self.process,97):
                raise RuntimeError("WINDOWS_SERVICE_TERMINATE_FAILED")
            self.wait(4)
    def close(self):
        if not self.closed:
            self.k.CloseHandle(self.thread)
            self.k.CloseHandle(self.process)
            self.closed=True

def start_as(username,password,args):
    require_ci()
    if (not username.startswith("p1c6") or not isinstance(password,str)
        or len(password)<10 or args[0]!=sys.executable):
        raise RuntimeError("WINDOWS_LAB_ACCOUNT_OR_EXEC_UNSAFE")
    adv=ctypes.WinDLL("advapi32",use_last_error=True)
    k=ctypes.WinDLL("kernel32",use_last_error=True)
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
    adv.CreateProcessWithLogonW.argtypes=(
        wintypes.LPCWSTR,wintypes.LPCWSTR,wintypes.LPCWSTR,
        wintypes.DWORD,wintypes.LPCWSTR,wintypes.LPWSTR,
        wintypes.DWORD,ctypes.c_void_p,wintypes.LPCWSTR,
        ctypes.POINTER(STARTUPINFOW),ctypes.POINTER(PROCESS_INFORMATION))
    adv.CreateProcessWithLogonW.restype=wintypes.BOOL
    k.WaitForSingleObject.argtypes=(wintypes.HANDLE,wintypes.DWORD)
    k.WaitForSingleObject.restype=wintypes.DWORD
    k.GetExitCodeProcess.argtypes=(wintypes.HANDLE,
                                   ctypes.POINTER(wintypes.DWORD))
    k.GetExitCodeProcess.restype=wintypes.BOOL
    k.TerminateProcess.argtypes=(wintypes.HANDLE,wintypes.UINT)
    k.TerminateProcess.restype=wintypes.BOOL
    k.CloseHandle.argtypes=(wintypes.HANDLE,)
    k.CloseHandle.restype=wintypes.BOOL
    si=STARTUPINFOW()
    si.cb=ctypes.sizeof(si)
    pi=PROCESS_INFORMATION()
    command=ctypes.create_unicode_buffer(subprocess.list2cmdline(args))
    cwd=os.path.join(os.environ.get("SystemRoot",r"C:\Windows"),"Temp")
    if not adv.CreateProcessWithLogonW(
            username,".",password,0,sys.executable,command,
            0,None,cwd,ctypes.byref(si),ctypes.byref(pi)):
        raise RuntimeError("WINDOWS_DISTINCT_SERVICE_LOGON_FAILED:"+
                           str(ctypes.get_last_error()))
    if pi.dwProcessId<=0:raise RuntimeError("WINDOWS_SERVICE_PID_MISSING")
    return WindowsChild(pi.hProcess,pi.hThread,int(pi.dwProcessId),k)
