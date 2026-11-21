"""Read-only OS process generation evidence for P1B-3 test supervisor.

Linux: /proc/<pid>/stat STARTTIME and running state. Windows: GetProcessTimes
creation FILETIME via OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION), plus
GetExitCodeProcess. The OS kernel is queried, but this does NOT authenticate the
remote BaseManager RPC peer: requests still carry self-reported owner + token.
No bypass or unsupported-platform fallback. Not a production security API.
"""
from __future__ import annotations

import os
import sys
from typing import NamedTuple


class IdentityRefused(RuntimeError):
    pass


class Identity(NamedTuple):
    pid: int
    generation: int
    platform: str


def capture(pid: int) -> Identity:
    if type(pid) is not int or pid <= 0:
        raise IdentityRefused("INVALID_PID")
    if sys.platform.startswith("linux"):
        try:
            with open(f"/proc/{pid}/stat", "rb") as f:
                record = f.read(4096).decode("ascii")
            closing = record.rfind(")")
            if closing < 0:
                raise ValueError("missing proc comm")
            parts = record[closing + 2:].split()
            # After field 2 (comm), index 0 = field 3 (state), field 22 = index 19.
            if len(parts) <= 19 or parts[0] in ("Z", "X", "x"):
                raise ValueError("dead process")
            start = int(parts[19])
            if start <= 0:
                raise ValueError("missing generation")
            return Identity(pid, start, "linux-proc-starttime")
        except (OSError, ValueError, UnicodeError) as exc:
            raise IdentityRefused("PROCESS_NOT_ALIVE_OR_UNREADABLE") from exc
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel.CloseHandle.restype = wintypes.BOOL
        kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        kernel.GetExitCodeProcess.restype = wintypes.BOOL

        class FILETIME(ctypes.Structure):
            _fields_ = [("dwLowDateTime", wintypes.DWORD),
                        ("dwHighDateTime", wintypes.DWORD)]

        kernel.GetProcessTimes.argtypes = (
            wintypes.HANDLE, ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME),
            ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME))
        kernel.GetProcessTimes.restype = wintypes.BOOL
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        handle = kernel.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            raise IdentityRefused("PROCESS_NOT_ALIVE_OR_UNREADABLE")
        try:
            exit_status = wintypes.DWORD()
            created = FILETIME()
            exited, kernel_time, user_time = FILETIME(), FILETIME(), FILETIME()
            if not kernel.GetExitCodeProcess(handle, ctypes.byref(exit_status)):
                raise IdentityRefused("PROCESS_NOT_ALIVE_OR_UNREADABLE")
            if exit_status.value != 259:  # STILL_ACTIVE
                raise IdentityRefused("PROCESS_NOT_ALIVE_OR_UNREADABLE")
            if not kernel.GetProcessTimes(
                handle, ctypes.byref(created), ctypes.byref(exited),
                ctypes.byref(kernel_time), ctypes.byref(user_time)):
                raise IdentityRefused("PROCESS_NOT_ALIVE_OR_UNREADABLE")
            generation = (created.dwHighDateTime << 32) | created.dwLowDateTime
            if generation <= 0:
                raise IdentityRefused("PROCESS_NOT_ALIVE_OR_UNREADABLE")
            return Identity(pid, generation, "windows-kernel-filetime")
        finally:
            kernel.CloseHandle(handle)
    raise IdentityRefused("UNSUPPORTED_OS_FAIL_CLOSED")


def must_match(identity: Identity) -> bool:
    if not isinstance(identity, Identity):
        raise IdentityRefused("INVALID_SAVED_IDENTITY")
    current = capture(identity.pid)
    if current != identity:
        raise IdentityRefused("PROCESS_GENERATION_CHANGED")
    return True
