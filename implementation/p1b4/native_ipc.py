"""P1B-4 isolated native IPC peer identity gateway (NOT production deployment).

Linux: AF_UNIX socket SO_PEERCRED; Windows: AF_PIPE named pipe
GetNamedPipeClientProcessId. Both cross-check OS process creation generation.
Client-supplied PID/owner cannot replace kernel peer identity.

Limited JSON send_bytes/recv_bytes; NO BaseManager/pickle on this IPC route.
Only an ephemeral BTWN_P1B4_* TEMP root and supervisor-provided worker roster
are accepted. OS peer-PID checks do NOT prove complete system-wide DB writer
control, Windows pipe ACL correctness, token impersonation resistance, or
cross-machine production authentication. Keep nine real release gates OPEN.
"""
from __future__ import annotations
import ctypes
import json
import multiprocessing as mp
from multiprocessing.connection import Listener, Client
import os
from pathlib import Path
import secrets
import socket
import stat
import struct
import sys
import tempfile
from threading import Event, Thread
from typing import NamedTuple

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"p1b3"))
sys.path.insert(0,str(HERE.parent/"p1b2"))
from os_generation import capture, must_match, IdentityRefused
from supervised_broker import SupervisedBroker
from lab_coordinator import Refused

MAX_MESSAGE=32768
OPS=frozenset((
    "register","acquire","verify","checkout","checkin","release",
    "physical_open","physical_close","ack","snapshot",
))

class NativeRefused(RuntimeError):pass

def temp_root(root):
    path=Path(os.path.abspath(str(root)))
    try:
        info=path.lstat()
        tmp=Path(tempfile.gettempdir()).resolve(strict=True)
        resolved=path.resolve(strict=True)
    except (OSError,ValueError) as exc:raise NativeRefused("TEMP_ROOT_MISSING") from exc
    if (not path.name.startswith("BTWN_P1B4_") or tmp not in resolved.parents
        or path.is_symlink() or not stat.S_ISDIR(info.st_mode)):
        raise NativeRefused("TEMP_ROOT_ONLY")
    return path

def peer_pid_native(connection, family):
    """Read *connected IPC peer* PID from OS kernel; never trust request JSON."""
    if family=="AF_UNIX" and sys.platform.startswith("linux"):
        sock=socket.socket(fileno=os.dup(connection.fileno()))
        try:
            if not hasattr(socket,"SO_PEERCRED"):
                raise NativeRefused("PEER_CREDENTIALS_UNSUPPORTED")
            raw=sock.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12)
            pid,uid,gid=struct.unpack("3i",raw)
        finally:sock.close()
        if pid<=0 or uid!=os.getuid():
            raise NativeRefused("UNTRUSTED_OS_PEER_IDENTITY")
        return pid
    if family=="AF_PIPE" and sys.platform=="win32":
        from ctypes import wintypes
        kernel=ctypes.WinDLL("kernel32",use_last_error=True)
        kernel.GetNamedPipeClientProcessId.argtypes=(
            wintypes.HANDLE,ctypes.POINTER(wintypes.ULONG))
        kernel.GetNamedPipeClientProcessId.restype=wintypes.BOOL
        target=wintypes.ULONG()
        handle=wintypes.HANDLE(connection.fileno())
        if not kernel.GetNamedPipeClientProcessId(handle,ctypes.byref(target)):
            raise NativeRefused("WINDOWS_KERNEL_PEER_QUERY_FAILED")
        if target.value<=0:
            raise NativeRefused("UNTRUSTED_OS_PEER_IDENTITY")
        return int(target.value)
    raise NativeRefused("NATIVE_PEER_IDENTITY_UNAVAILABLE")

def message_recv(conn):
    if not conn.poll(8):
        raise NativeRefused("PEER_MESSAGE_TIMEOUT")
    try:
        raw=conn.recv_bytes(MAX_MESSAGE)
        doc=json.loads(raw.decode("utf-8"))
    except (OSError,EOFError,ValueError,UnicodeError) as exc:
        raise NativeRefused("INVALID_OR_OVERSIZE_JSON_FRAME") from exc
    if type(doc) is not dict or len(doc)>6:
        raise NativeRefused("UNTRUSTED_REQUEST_FORMAT")
    return doc

def message_send(conn,data):
    raw=json.dumps(data,separators=(",",":"),ensure_ascii=True).encode("ascii")
    if len(raw)>MAX_MESSAGE:raise NativeRefused("RESPONSE_TOO_LARGE")
    conn.send_bytes(raw)

class Server:
    def __init__(self, root, registry):
        self.root=temp_root(root)
        if type(registry) is not dict or len(registry)<1:
            raise NativeRefused("EXPECTED_PROCESSES_REQUIRED")
        if any(type(owner) is not str or type(pid) is not int
               for owner,pid in registry.items()):
            raise NativeRefused("BAD_EXPECTED_PROCESS_ROSTER")
        self.registry=dict(registry)
        self.secret_registry={
            owner:(pid,secrets.token_hex(32)) for owner,pid in registry.items()
        }
        # P1B-3 broker itself is TEMP-only and requires a BTWN_P1B2_ name.
        # Keep that guarantee intact inside this new BTWN_P1B4_ root.
        self.broker_root=self.root/"BTWN_P1B2_native_broker"
        self.broker_root.mkdir(mode=0o700)
        self.broker=SupervisedBroker(self.broker_root,self.secret_registry)
        self.expected={owner:capture(pid) for owner,pid in registry.items()}
        self.family="AF_PIPE" if sys.platform=="win32" else "AF_UNIX"
        if self.family=="AF_UNIX" and not sys.platform.startswith("linux"):
            raise NativeRefused("UNSUPPORTED_OS")
        self.address=(
            r"\\.\pipe\BTWN_P1B4_"+secrets.token_hex(12)
            if self.family=="AF_PIPE" else str(self.root/"peer.sock")
        )
        self.stop=Event()
        self.peer_denials=0
        self.attested_requests=0
        self.listener=None
        self._mutex=__import__("threading").RLock()

    def _resolve_peer(self, pid, packet):
        if type(packet.get("owner")) is not str:
            raise NativeRefused("CLIENT_OWNER_LABEL_REQUIRED")
        expected_owner=next((owner for owner,entry in self.registry.items()
                             if entry==pid),None)
        if expected_owner is None:
            raise NativeRefused("KERNEL_PEER_NOT_IN_SUPERVISED_ROSTER")
        if packet["owner"]!=expected_owner:
            raise NativeRefused("CLIENT_OWNER_SPOOF_DENIED")
        # A client-supplied PID is never an authority. If present it must
        # match the kernel PID, otherwise reject even after peer admission.
        if "pid" in packet and (type(packet["pid"]) is not int
                                or packet["pid"]!=pid):
            raise NativeRefused("CLAIMED_PID_DIFFERS_FROM_KERNEL")
        try:
            must_match(self.expected[expected_owner])
        except IdentityRefused as exc:
            raise NativeRefused("SUPERVISED_OS_GENERATION_LOST") from exc
        return expected_owner,self.secret_registry[expected_owner][1]

    def _dispatch(self,owner,pid,secret,packet):
        op=packet.get("op")
        if type(op) is not str or op not in OPS:
            raise NativeRefused("UNAUTHORIZED_RPC_OPERATION")
        args=packet.get("args",[])
        if type(args) is not list or len(args)>3:
            raise NativeRefused("INVALID_RPC_ARGUMENTS")
        # Methods are an explicit whitelist, not getattr on user data.
        b=self.broker
        if op=="register":
            if args:raise NativeRefused("REGISTER_UNEXPECTED_ARGUMENTS")
            return b.register(owner,pid,secret)
        if op=="acquire":
            if len(args)!=1:return self._wrong_args()
            return b.acquire(owner,pid,secret,args[0])
        if op=="verify":
            if len(args)!=1:return self._wrong_args()
            return b.verify(owner,pid,secret,args[0])
        if op=="checkout":
            if len(args)!=2:return self._wrong_args()
            return b.checkout(owner,pid,secret,args[0],args[1])
        if op=="checkin":
            if len(args)!=2:return self._wrong_args()
            return b.checkin(owner,pid,secret,args[0],args[1])
        if op=="release":
            if len(args)!=1:return self._wrong_args()
            return b.release(owner,pid,secret,args[0])
        if op=="physical_open":
            if len(args)!=2:return self._wrong_args()
            return b.physical_open(owner,pid,secret,args[0],args[1])
        if op=="physical_close":
            if len(args)!=2:return self._wrong_args()
            return b.physical_close(owner,pid,secret,args[0],args[1])
        if op=="ack":
            if args:raise NativeRefused("ACK_UNEXPECTED_ARGUMENTS")
            return b.ack(owner,pid,secret)
        if op=="snapshot":
            if args:raise NativeRefused("SNAPSHOT_UNEXPECTED_ARGUMENTS")
            return self._snapshot()
        raise NativeRefused("INVALID_OPERATION")

    @staticmethod
    def _wrong_args():
        raise NativeRefused("WRONG_ARITY")

    def _snapshot(self):
        result=self.broker.snapshot()
        result.update({
            "kernel_peer_os_identity_attested":True,
            "native_peer_method":
                "windows-pipe-client-pid" if self.family=="AF_PIPE"
                else "linux-unix-so-peercred",
            "native_peer_checked_calls":self.attested_requests,
            "native_peer_rejections":self.peer_denials,
            "os_target_generation_checked":True,
            "production_approved":False,
            "release_enabled":False,
            "migration_authorized":False,
        })
        return result

    def handle(self, conn):
        with conn:
            try:
                pid=peer_pid_native(conn,self.family)
                packet=message_recv(conn)
                with self._mutex:
                    owner,secret=self._resolve_peer(pid,packet)
                    self.attested_requests+=1
                    value=self._dispatch(owner,pid,secret,packet)
                message_send(conn,{"ok":True,"value":value})
            except (NativeRefused,Refused,IdentityRefused,ValueError,
                    TypeError,KeyError,OSError,EOFError) as exc:
                with self._mutex:self.peer_denials+=1
                try:
                    message_send(conn,{"ok":False,"error":type(exc).__name__,
                                       "code":str(exc)[:120]})
                except (OSError,EOFError,NativeRefused):
                    pass

    def serve(self, control):
        listener=Listener(self.address,family=self.family)
        self.listener=listener
        if self.family=="AF_UNIX":
            os.chmod(self.address,0o600)
        # Native peer server is isolated. Parent supervisor owns a private
        # multiprocessing pipe and is the only actor able to request FENCE.
        control.send({"ready":True,"address":self.address,
                      "family":self.family})
        def supervise():
            while not self.stop.is_set():
                if not control.poll(.15):continue
                req=control.recv()
                try:
                    with self._mutex:
                        op=req.get("op")
                        if op=="fence": result=self.broker.fence()
                        elif op=="snapshot":result=self._snapshot()
                        elif op=="stop":
                            self.stop.set();result=True
                        else:raise NativeRefused("SUPERVISOR_UNKNOWN_COMMAND")
                    control.send({"ok":True,"value":result})
                except (Refused,NativeRefused,IdentityRefused) as exc:
                    control.send({"ok":False,"code":str(exc)})
        thread=Thread(target=supervise,daemon=True)
        thread.start()
        try:
            while not self.stop.is_set():
                try:conn=listener.accept()
                except (OSError,EOFError):
                    if self.stop.is_set():break
                    raise
                if self.stop.is_set():
                    conn.close()
                    break
                # Per-call handler threading avoids nested driver deadlocks
                # but serialization of broker transitions is still explicit.
                Thread(target=self.handle,args=(conn,),daemon=True).start()
        finally:
            listener.close()
            self.stop.set()
            thread.join(timeout=3)
            control.close()

def server_main(root,registry,control):
    try:Server(root,registry).serve(control)
    finally:control.close()

class NativeClient:
    """Per-call OS-credentialed IPC; no client supplied owner PID or secrets."""
    def __init__(self,address,family,owner):
        if family not in ("AF_UNIX","AF_PIPE"):
            raise NativeRefused("UNSUPPORTED_FAMILY")
        self.address=address;self.family=family;self.owner=owner

    def request(self,op,*args,owner=None,pid=None):
        request={"op":op,"owner":self.owner if owner is None else owner,
                 "args":list(args)}
        if pid is not None:request["pid"]=pid  # negative tests ONLY; never trusted
        raw=json.dumps(request,separators=(",",":")).encode("ascii")
        if len(raw)>MAX_MESSAGE:raise NativeRefused("OUTGOING_FRAME_TOO_LARGE")
        with Client(self.address,family=self.family) as c:
            c.send_bytes(raw)
            if not c.poll(12):
                raise NativeRefused("COORDINATOR_TIMEOUT")
            response=json.loads(c.recv_bytes(MAX_MESSAGE).decode("ascii"))
        if response.get("ok") is not True:
            raise NativeRefused(str(response.get("code","DENIED")))
        return response.get("value")

    def register(self):return self.request("register")
    def snapshot(self):return self.request("snapshot")
    def ack(self):return self.request("ack")

class NativeAdmission:
    """TEST injection adapter used by the actual Main SQLAlchemy pool hooks."""
    def __init__(self,client):self.client=client
    @staticmethod
    def _grant(g):
        return {"role":g.role,"worker_pid":g.worker_pid,
                "worker_epoch":g.worker_epoch,"lease_id":g.lease_id}
    def _rpc(self,op,*args):
        from app.maintenance_admission import _unavailable
        try:return self.client.request(op,*args)
        except (NativeRefused,OSError,EOFError) as exc:raise _unavailable() from exc
    def acquire(self,role):
        from app.maintenance_admission import AdmissionGrant
        return AdmissionGrant(**self._rpc("acquire",role))
    def verify(self,grant):
        if self._rpc("verify",self._grant(grant)) is not True:
            from app.maintenance_admission import _unavailable
            raise _unavailable()
    def release(self,grant):return self._rpc("release",self._grant(grant))
    def checkout(self,grant,record):return self._rpc("checkout",self._grant(grant),record)
    def checkin(self,grant,record):return self._rpc("checkin",self._grant(grant),record)
    def physical_open(self,grant,record):
        return self._rpc("physical_open",self._grant(grant),record)
    def physical_close(self,record,proof):
        return self._rpc("physical_close",record,proof)
