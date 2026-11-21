"""P1C-6 fixed-JSON OS-peer-identified IPC transport for TEMP service ONLY.

Linux: AF_UNIX and SO_PEERCRED (PID, UID). Windows: CreateNamedPipeW with
explicit TEST SDDL DACL; obtain client PID using GetNamedPipeClientProcessId
AND user SID through ImpersonateNamedPipeClient/OpenThreadToken(TokenUser).
Never deserialize pickle or accept an arbitrary SQL string. Kernel PID
generation is observed for each request but not a persistent worker lease.

Only callable from a newly-created BTWN_P1C6_* disposable test vault.
Not a production Windows pipe-security/privilege audit.
"""
from __future__ import annotations
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import socket
import stat
import struct
import sys
import tempfile
import time

MAX_FRAME=4096
class PeerError(RuntimeError):pass

def temp_root(raw):
    root=Path(os.path.abspath(str(raw)))
    try:
        real=root.resolve(strict=True)
        attrs=root.lstat()
        valid={Path(tempfile.gettempdir()).resolve(strict=True)}
        if sys.platform=="win32":
            valid.add((Path(os.environ.get("SystemRoot",r"C:\Windows"))/"Temp").resolve(strict=True))
    except (OSError,ValueError,RuntimeError) as exc:
        raise PeerError("TEMP_ROOT_MISSING") from exc
    if (not root.name.startswith("BTWN_P1C6_")
        or root.is_symlink() or not stat.S_ISDIR(attrs.st_mode)
        or real.parent not in valid):
        raise PeerError("TEMP_ROOT_ONLY")
    return root

def endpoint_for(root):
    root=temp_root(root)
    if sys.platform.startswith("linux"):
        return str(root/"ipc"/"service.sock")
    if sys.platform=="win32":
        # Deterministic lab endpoint name, no client-supplied arbitrary pipe.
        return r"\\.\pipe\BTWN_P1C6_"+root.name[len("BTWN_P1C6_"):]
    raise PeerError("UNSUPPORTED_NATIVE_TRANSPORT")

def process_generation(pid):
    if type(pid) is not int or pid<=0:
        raise PeerError("INVALID_PEER_PID")
    if sys.platform.startswith("linux"):
        try:
            with open(f"/proc/{pid}/stat","rb") as f:
                data=f.read(4096).decode("ascii")
            close=data.rfind(")")
            fields=data[close+2:].split()
            if close<0 or len(fields)<=19 or fields[0] in ("Z","X","x"):
                raise ValueError("dead pid")
            generation=int(fields[19])
            if generation<=0:raise ValueError("bad generation")
            return generation
        except (OSError,ValueError,UnicodeError) as exc:
            raise PeerError("PEER_PROCESS_NOT_ALIVE") from exc
    if sys.platform=="win32":
        k=ctypes.WinDLL("kernel32",use_last_error=True)
        k.OpenProcess.argtypes=(wintypes.DWORD,wintypes.BOOL,wintypes.DWORD)
        k.OpenProcess.restype=wintypes.HANDLE
        k.GetProcessTimes.argtypes=(
            wintypes.HANDLE,ctypes.c_void_p,ctypes.c_void_p,
            ctypes.c_void_p,ctypes.c_void_p)
        k.GetProcessTimes.restype=wintypes.BOOL
        k.CloseHandle.argtypes=(wintypes.HANDLE,)
        h=k.OpenProcess(0x1000,False,pid)
        if not h:raise PeerError("PEER_OS_PROCESS_QUERY_DENIED")
        try:
            class FILETIME(ctypes.Structure):
                _fields_=[("low",wintypes.DWORD),("high",wintypes.DWORD)]
            a,b,c,d=FILETIME(),FILETIME(),FILETIME(),FILETIME()
            if not k.GetProcessTimes(h,ctypes.byref(a),ctypes.byref(b),
                                     ctypes.byref(c),ctypes.byref(d)):
                raise PeerError("PEER_OS_GENERATION_QUERY_FAILED")
            return (a.high<<32)|a.low
        finally:k.CloseHandle(h)
    raise PeerError("UNSUPPORTED_NATIVE_IDENTITY")

def lookup_windows_sid(account):
    """Supervisor: obtain actual local account SID, never trust its spelling."""
    if sys.platform!="win32":raise PeerError("WINDOWS_ONLY")
    a=ctypes.WinDLL("advapi32",use_last_error=True)
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    # LookupAccountNameW has SEVEN arguments: system, account, SID,
    # SID size, domain, domain size, SID type. Omission of the account
    # argument would misinterpret a username as a server address.
    a.LookupAccountNameW.argtypes=(
        wintypes.LPCWSTR,wintypes.LPCWSTR,ctypes.c_void_p,
        ctypes.POINTER(wintypes.DWORD),wintypes.LPWSTR,
        ctypes.POINTER(wintypes.DWORD),ctypes.POINTER(wintypes.DWORD))
    a.LookupAccountNameW.restype=wintypes.BOOL
    a.ConvertSidToStringSidW.argtypes=(ctypes.c_void_p,ctypes.POINTER(wintypes.LPWSTR))
    a.ConvertSidToStringSidW.restype=wintypes.BOOL
    k.LocalFree.argtypes=(ctypes.c_void_p,)
    k.LocalFree.restype=ctypes.c_void_p
    sid=ctypes.create_string_buffer(256)
    domain=ctypes.create_unicode_buffer(256)
    sid_size=wintypes.DWORD(ctypes.sizeof(sid))
    domain_size=wintypes.DWORD(256)
    kind=wintypes.DWORD()
    # Hosted Windows runner accounts can be local SAM names even when their
    # machine prefix is not resolvable through the LSA provider. Query
    # the local SAM first, then fail closed if neither resolves.
    candidates=[account.rsplit("\\",1)[-1]]
    if account not in candidates:candidates.append(account)
    found=False
    failure=0
    for candidate in candidates:
        sid_size=wintypes.DWORD(ctypes.sizeof(sid))
        domain_size=wintypes.DWORD(256)
        if a.LookupAccountNameW(
                None,candidate,sid,ctypes.byref(sid_size),domain,
                ctypes.byref(domain_size),ctypes.byref(kind)):
            found=True
            break
        failure=ctypes.get_last_error()
    if not found:
        raise PeerError("WINDOWS_ACCOUNT_SID_LOOKUP_FAILED:"+str(failure))
    value=wintypes.LPWSTR()
    if not a.ConvertSidToStringSidW(sid,ctypes.byref(value)):
        raise PeerError("WINDOWS_SID_CONVERSION_FAILED")
    try:return value.value
    finally:k.LocalFree(ctypes.cast(value,ctypes.c_void_p))

def _windows_pipe_peer(handle):
    a=ctypes.WinDLL("advapi32",use_last_error=True)
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    k.GetNamedPipeClientProcessId.argtypes=(wintypes.HANDLE,ctypes.POINTER(wintypes.ULONG))
    k.GetNamedPipeClientProcessId.restype=wintypes.BOOL
    k.GetCurrentThread.restype=wintypes.HANDLE
    k.CloseHandle.argtypes=(wintypes.HANDLE,)
    k.CloseHandle.restype=wintypes.BOOL
    k.LocalFree.argtypes=(ctypes.c_void_p,)
    k.LocalFree.restype=ctypes.c_void_p
    a.ImpersonateNamedPipeClient.argtypes=(wintypes.HANDLE,)
    a.ImpersonateNamedPipeClient.restype=wintypes.BOOL
    a.OpenThreadToken.argtypes=(
        wintypes.HANDLE,wintypes.DWORD,wintypes.BOOL,ctypes.POINTER(wintypes.HANDLE))
    a.OpenThreadToken.restype=wintypes.BOOL
    a.GetTokenInformation.argtypes=(
        wintypes.HANDLE,wintypes.DWORD,ctypes.c_void_p,
        wintypes.DWORD,ctypes.POINTER(wintypes.DWORD))
    a.GetTokenInformation.restype=wintypes.BOOL
    a.ConvertSidToStringSidW.argtypes=(
        ctypes.c_void_p,ctypes.POINTER(wintypes.LPWSTR))
    a.ConvertSidToStringSidW.restype=wintypes.BOOL
    a.RevertToSelf.argtypes=()
    a.RevertToSelf.restype=wintypes.BOOL

    pid=wintypes.ULONG()
    if not k.GetNamedPipeClientProcessId(handle,ctypes.byref(pid)) or pid.value<=0:
        raise PeerError("KERNEL_PIPE_CLIENT_PID_REQUIRED")
    # GetTokenInformation(TokenUser) on a kernel-impersonated client token.
    if not a.ImpersonateNamedPipeClient(handle):
        raise PeerError("KERNEL_PIPE_CLIENT_IMPERSONATION_REQUIRED")
    token=wintypes.HANDLE()
    try:
        if not a.OpenThreadToken(k.GetCurrentThread(),0x0008,True,ctypes.byref(token)):
            raise PeerError("KERNEL_CLIENT_THREAD_TOKEN_REQUIRED")
        length=wintypes.DWORD()
        a.GetTokenInformation(token,1,None,0,ctypes.byref(length))
        if length.value<ctypes.sizeof(ctypes.c_void_p) or length.value>4096:
            raise PeerError("KERNEL_TOKEN_USER_SIZE_INVALID")
        buffer=ctypes.create_string_buffer(length.value)
        if not a.GetTokenInformation(token,1,buffer,length.value,ctypes.byref(length)):
            raise PeerError("KERNEL_TOKEN_USER_QUERY_DENIED")
        # TOKEN_USER = SID_AND_ATTRIBUTES; first field is aligned SID pointer.
        sidptr=ctypes.cast(buffer,ctypes.POINTER(ctypes.c_void_p))[0]
        identity=wintypes.LPWSTR()
        if not a.ConvertSidToStringSidW(sidptr,ctypes.byref(identity)):
            raise PeerError("KERNEL_TOKEN_SID_CONVERSION_FAILED")
        try:sid=identity.value
        finally:k.LocalFree(ctypes.cast(identity,ctypes.c_void_p))
    finally:
        if token.value:k.CloseHandle(token)
        if not a.RevertToSelf():
            raise PeerError("KERNEL_PEER_IMPERSONATION_REVERT_FAILED")
    return int(pid.value),sid

def _parse(raw):
    if len(raw)>MAX_FRAME:
        raise PeerError("FRAME_TOO_LARGE")
    try:packet=json.loads(raw.decode("utf8"))
    except (ValueError,UnicodeError) as exc:
        raise PeerError("INVALID_JSON") from exc
    if (type(packet) is not dict or not set(packet).issubset({"op","role","sql","digest","user_id","auth_digest"})
        or type(packet.get("op")) is not str or len(packet)>3):
        raise PeerError("INVALID_PACKET")
    return packet

def _response_send_windows(k,handle,result):
    data=(json.dumps(result,separators=(",",":"),sort_keys=True)+"\n").encode("utf8")
    if len(data)>MAX_FRAME:raise PeerError("RESPONSE_TOO_LONG")
    written=wintypes.DWORD()
    if not k.WriteFile(handle,data,len(data),ctypes.byref(written),None):
        raise PeerError("PIPE_RESPONSE_WRITE_FAILED")
    if written.value!=len(data):raise PeerError("PIPE_RESPONSE_TRUNCATED")

class ServerTransport:
    def __init__(self,root,app_identity,supervisor_identity,service_identity=None):
        self.root=temp_root(root)
        self.address=endpoint_for(root)
        self.app=app_identity
        self.supervisor=supervisor_identity
        self.service=service_identity
        self.pipe_sid_memory=None
        self.sock=None
        if sys.platform=="win32":
            for sid in (app_identity,supervisor_identity,service_identity):
                if type(sid) is not str or not sid.startswith("S-1-5-"):
                    raise PeerError("WINDOWS_REAL_ACCOUNT_SIDS_REQUIRED")
            a=ctypes.WinDLL("advapi32",use_last_error=True)
            a.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes=(
                wintypes.LPCWSTR,wintypes.DWORD,ctypes.POINTER(ctypes.c_void_p),
                ctypes.POINTER(wintypes.DWORD))
            a.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype=wintypes.BOOL
            sddl="D:P"+ "".join("(A;;GA;;;"+sid+")" for sid in (
                service_identity,app_identity,supervisor_identity,"SY"))
            descriptor=ctypes.c_void_p()
            if not a.ConvertStringSecurityDescriptorToSecurityDescriptorW(
                sddl,1,ctypes.byref(descriptor),None):
                raise PeerError("WINDOWS_PRIVATE_PIPE_DACL_CREATION_FAILED")
            self.pipe_sid_memory=descriptor
        elif sys.platform.startswith("linux"):
            for uid in (app_identity,supervisor_identity):
                if type(uid) is not int or uid<0:
                    raise PeerError("LINUX_EXPECTED_UID_REQUIRED")
            self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
            self.sock.bind(self.address)
            os.chmod(self.address,0o666)  # all users may connect, ONLY allowed UIDs can act
            self.sock.listen(10)
            self.sock.settimeout(.25)
        else:
            raise PeerError("UNSUPPORTED_OS")

    def close(self):
        if self.sock:
            self.sock.close()
            try:Path(self.address).unlink(missing_ok=True)
            except OSError:pass
        if self.pipe_sid_memory:
            k=ctypes.WinDLL("kernel32",use_last_error=True)
            k.LocalFree.argtypes=(ctypes.c_void_p,)
            k.LocalFree.restype=ctypes.c_void_p
            k.LocalFree(self.pipe_sid_memory)

    def once(self,handler):
        if self.sock:
            try:conn,_=self.sock.accept()
            except socket.timeout:return
            with conn:
                conn.settimeout(5)
                raw=conn.recv(MAX_FRAME+1)
                peer=conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12)
                pid,uid,gid=struct.unpack("3i",peer)
                try:
                    packet=_parse(raw.rstrip(b"\n"))
                    result=handler(uid,pid,packet,process_generation(pid))
                except (PeerError,ValueError,TypeError,RuntimeError) as exc:
                    result={"ok":False,"error":str(exc)[:100]}
                conn.sendall((json.dumps(result)+"\n").encode("utf8"))
            return
        # Windows: create one instance with explicit security descriptor.
        k=ctypes.WinDLL("kernel32",use_last_error=True)
        class SA(ctypes.Structure):
            _fields_=[("nLength",wintypes.DWORD),
                      ("lpSecurityDescriptor",ctypes.c_void_p),
                      ("bInheritHandle",wintypes.BOOL)]
        sa=SA(ctypes.sizeof(SA),self.pipe_sid_memory.value,False)
        k.CreateNamedPipeW.argtypes=(
            wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,wintypes.DWORD,
            wintypes.DWORD,wintypes.DWORD,wintypes.DWORD,ctypes.POINTER(SA))
        k.CreateNamedPipeW.restype=wintypes.HANDLE
        k.ConnectNamedPipe.argtypes=(wintypes.HANDLE,ctypes.c_void_p)
        k.ConnectNamedPipe.restype=wintypes.BOOL
        k.ReadFile.argtypes=(wintypes.HANDLE,ctypes.c_void_p,
                             wintypes.DWORD,ctypes.POINTER(wintypes.DWORD),
                             ctypes.c_void_p)
        k.ReadFile.restype=wintypes.BOOL
        k.WriteFile.argtypes=(wintypes.HANDLE,ctypes.c_void_p,
                              wintypes.DWORD,ctypes.POINTER(wintypes.DWORD),
                              ctypes.c_void_p)
        k.WriteFile.restype=wintypes.BOOL
        k.DisconnectNamedPipe.argtypes=(wintypes.HANDLE,)
        k.DisconnectNamedPipe.restype=wintypes.BOOL
        k.FlushFileBuffers.argtypes=(wintypes.HANDLE,)
        k.FlushFileBuffers.restype=wintypes.BOOL
        k.CloseHandle.argtypes=(wintypes.HANDLE,)
        k.CloseHandle.restype=wintypes.BOOL
        handle=k.CreateNamedPipeW(
            self.address,0x00000003,0x00000004|0x00000002|0x00000000,
            1,MAX_FRAME,MAX_FRAME,2000,ctypes.byref(sa))
        if ctypes.cast(handle,ctypes.c_void_p).value==ctypes.c_void_p(-1).value:
            raise PeerError("WINDOWS_PIPE_BIND_FAILED:"+str(ctypes.get_last_error()))
        try:
            if not k.ConnectNamedPipe(handle,None):
                if ctypes.get_last_error()!=535:
                    raise PeerError("WINDOWS_PIPE_CONNECT_FAILED")
            buffer=ctypes.create_string_buffer(MAX_FRAME+1)
            got=wintypes.DWORD()
            if not k.ReadFile(handle,buffer,MAX_FRAME+1,ctypes.byref(got),None):
                # oversize/EOF/unsupported request must fail closed
                raise PeerError("WINDOWS_PIPE_READ_FAILED")
            try:
                pid,sid=_windows_pipe_peer(handle)
                packet=_parse(buffer.raw[:got.value].rstrip(b"\n"))
                value=handler(sid,pid,packet,process_generation(pid))
            except (PeerError,ValueError,TypeError,RuntimeError) as exc:
                value={"ok":False,"error":str(exc)[:100]}
            _response_send_windows(k,handle,value)
            # Windows can discard unread bytes on DisconnectNamedPipe.
            # Flush the response before closing even for denied requests.
            if not k.FlushFileBuffers(handle):
                raise PeerError("WINDOWS_PIPE_RESPONSE_FLUSH_FAILED")
        finally:
            k.DisconnectNamedPipe(handle)
            k.CloseHandle(handle)

def request(address,packet,timeout=5):
    raw=(json.dumps(packet,separators=(",",":"))+"\n").encode("utf8")
    if len(raw)>MAX_FRAME:raise PeerError("REQUEST_TOO_LARGE")
    if sys.platform.startswith("linux"):
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            s.connect(address)
            s.sendall(raw)
            response=s.recv(MAX_FRAME+1)
    elif sys.platform=="win32":
        k=ctypes.WinDLL("kernel32",use_last_error=True)
        k.WaitNamedPipeW.argtypes=(wintypes.LPCWSTR,wintypes.DWORD)
        k.WaitNamedPipeW.restype=wintypes.BOOL
        k.CreateFileW.argtypes=(wintypes.LPCWSTR,wintypes.DWORD,
                                wintypes.DWORD,ctypes.c_void_p,
                                wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE)
        k.CreateFileW.restype=wintypes.HANDLE
        k.WriteFile.argtypes=(wintypes.HANDLE,ctypes.c_void_p,
                              wintypes.DWORD,ctypes.POINTER(wintypes.DWORD),
                              ctypes.c_void_p)
        k.WriteFile.restype=wintypes.BOOL
        k.ReadFile.argtypes=(wintypes.HANDLE,ctypes.c_void_p,
                             wintypes.DWORD,ctypes.POINTER(wintypes.DWORD),
                             ctypes.c_void_p)
        k.ReadFile.restype=wintypes.BOOL
        k.CloseHandle.argtypes=(wintypes.HANDLE,)
        k.CloseHandle.restype=wintypes.BOOL
        if not k.WaitNamedPipeW(address,int(timeout*1000)):
            raise PeerError("WINDOWS_PIPE_UNAVAILABLE")
        h=k.CreateFileW(address,0xC0000000,0,None,3,0,None)
        if ctypes.cast(h,ctypes.c_void_p).value==ctypes.c_void_p(-1).value:
            raise PeerError("WINDOWS_PIPE_ACCESS_DENIED")
        try:
            n=wintypes.DWORD()
            if not k.WriteFile(h,raw,len(raw),ctypes.byref(n),None):
                raise PeerError("WINDOWS_PIPE_WRITE_FAILED")
            buf=ctypes.create_string_buffer(MAX_FRAME+1)
            if not k.ReadFile(h,buf,MAX_FRAME+1,ctypes.byref(n),None):
                raise PeerError("WINDOWS_PIPE_RESPONSE_DENIED")
            response=buf.raw[:n.value]
        finally:k.CloseHandle(h)
    else:raise PeerError("UNSUPPORTED_OS")
    if len(response)>MAX_FRAME:raise PeerError("RESPONSE_OVERSIZED")
    try:return json.loads(response.decode("utf8"))
    except (ValueError,UnicodeError) as exc:
        raise PeerError("INVALID_RESPONSE") from exc
