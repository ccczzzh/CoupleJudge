"""Peer-bound, bounded Engine API transport candidate; no live activation entry.

Socket construction is injected for offline tests. The Linux connector is retained
as a reviewable algorithm, but public live activation remains unconditionally HOLD.
All request targets are fixed by a sealed operation plan, not arbitrary commands.
"""
from __future__ import annotations
from dataclasses import dataclass, replace
import hashlib
import json
import re
import socket
import stat
import struct
import time
from authorization import Hold, need, canonical, json_object, hex64

API="/v1.44"
MAX_BODY=2_000_000
MAX_HEADER=16_384
MAX_FRAME=262144

@dataclass(frozen=True)
class Generation:
    path: str
    dev: int
    ino: int
    pid: int
    start: int
    uid: int=0

def _generation_shape(g):
    return (type(g) is Generation and re.fullmatch(r"/run/cj-p026(?:-[a-z0-9-]+)?/[^/]+\.sock",g.path) is not None and not any(x in g.path for x in ("..","\x00","\n"))
            and all(type(x) is int and x>0 for x in (g.dev,g.ino,g.pid,g.start)) and g.uid==0)

def open_peer(g, *, lstat, process_start, socket_factory, deadline, clock):
    """Reuse fixture's pre/post socket+PID generation and SO_PEERCRED checks.
    No default socket, proxy fallback, socket activation or connection retry.
    Socket creation is possible only through explicit injected test interfaces here.
    """
    need(_generation_shape(g),"generation shape")
    def check():
        st=lstat(g.path)
        need(stat.S_ISSOCK(st.st_mode) and (st.st_dev,st.st_ino)==(g.dev,g.ino)
             and process_start(g.pid)==g.start,"retired or replaced socket generation")
    check()
    con=socket_factory(socket.AF_UNIX,socket.SOCK_STREAM)
    try:
        remaining=deadline-clock()
        need(remaining>0,"deadline")
        con.settimeout(remaining)
        con.connect(g.path)
        pid,uid,_=struct.unpack("3i",con.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,struct.calcsize("3i")))
        need((pid,uid)==(g.pid,g.uid),"peer identity")
        check()
        return con
    except BaseException:
        con.close()
        raise

@dataclass(frozen=True)
class Operation:
    """Exact method/path/body/status/phase reviewed in a fixed operation plan."""
    name:str
    method:str
    path:str
    body:bytes
    status:int
    phase:str
    stream:bool=False

def plan_hash(operations):
    return hashlib.sha256(canonical([{"name":o.name,"method":o.method,"path":o.path,
       "body_sha256":hashlib.sha256(o.body).hexdigest(),"status":o.status,"phase":o.phase,
       "stream":o.stream} for o in operations])).hexdigest()

def _permitted(op):
    # No generic paths, build/pull, images from network, plugin, system, prune, arbitrary host exec.
    # Creation bodies are exact-plan bound; the separate target validator rejects unsafe observations.
    if type(op) is not Operation or type(op.body) is not bytes or len(op.body)>MAX_BODY:
        return False
    if type(op.status) is not int or op.status not in (200,201,204) or type(op.stream) is not bool:
        return False
    if op.phase not in ("observe","create","migrate_0009","backup","restore","migrate_0010","verify","cleanup"):
        return False
    idr=r"[0-9a-f]{64}"
    allowed={
        "GET":[r"/version",r"/info",rf"/images/sha256:{idr}/json",rf"/containers/{idr}/json",rf"/exec/{idr}/json",rf"/volumes/cj-p026-[a-z0-9-]+",r"/containers/json\?all=1"],
        "POST":[r"/volumes/create",r"/containers/create\?name=cj-p026-[a-z0-9-]+",rf"/containers/{idr}/start",rf"/containers/{idr}/exec",rf"/exec/{idr}/start"],
        "DELETE":[rf"/containers/{idr}",r"/volumes/cj-p026-[a-z0-9-]+"],
    }
    if not any(re.fullmatch(p,op.path) for p in allowed.get(op.method,())):
        return False
    if op.stream != bool(op.method=="POST" and re.fullmatch(rf"/exec/{idr}/start",op.path)):
        return False
    if op.method in ("GET","DELETE") and op.body: return False
    if op.method=="DELETE" and op.phase!="cleanup": return False
    if op.phase=="observe" and op.method!="GET": return False
    # Reject even reviewed unsafe resource recipes (policy is not just a body hash).
    try:
        if op.path.startswith("/containers/create"):
            b=json_object(op.body);hc=b["HostConfig"]
            if not (hc.get("NetworkMode")=="none" or re.fullmatch(r"container:"+idr,hc.get("NetworkMode",""))): return False
            if hc.get("Privileged") is not False or hc.get("PublishAllPorts") is not False or hc.get("PortBindings")!={}:
                return False
            if set(hc)-{"NetworkMode","Privileged","PublishAllPorts","PortBindings","RestartPolicy","Mounts","ReadonlyRootfs","CapDrop","SecurityOpt","Tmpfs"}:
                return False
            if hc.get("SecurityOpt",["no-new-privileges"])!=["no-new-privileges"] or any(x not in {"/tmp","/run/mysqld"} for x in hc.get("Tmpfs",{})):
                return False
            if hc.get("Binds") or hc.get("Devices") or hc.get("CapAdd") or hc.get("PidMode") or hc.get("IpcMode"):
                return False
            if hc.get("RestartPolicy")!={"Name":"no"}: return False
            if set(b)-{"Image","HostConfig","Env","Cmd","Entrypoint","User","Labels","WorkingDir","Healthcheck"}: return False
            if not re.fullmatch("sha256:"+idr,b["Image"]): return False
            mounts=hc.get("Mounts",[])
            if type(mounts) is not list or any(m.get("Type")!="volume" or not re.fullmatch(r"cj-p026-[a-z0-9-]+",m.get("Source",""))
                 or m.get("Target") not in ("/var/lib/mysql","/cj-input") or (m["Target"]=="/cj-input" and m.get("ReadOnly") is not True) for m in mounts): return False
        if op.path.endswith("/exec") and op.method=="POST":
            b=json_object(op.body)
            if set(b)-{"Privileged","Tty","AttachStdout","AttachStderr","AttachStdin","Cmd","Env","User","WorkingDir"}:return False
            if b.get("Privileged") is not False or b.get("Tty") is not False or b.get("AttachStdout") is not True or b.get("AttachStderr") is not True: return False
            if not isinstance(b.get("Cmd"),list) or not b["Cmd"] or not all(isinstance(x,str) and "\x00" not in x for x in b["Cmd"]):return False
        if op.stream and json_object(op.body)!={"Detach":False,"Tty":False}: return False
    except (Hold,KeyError,ValueError,TypeError,AttributeError):
        return False
    return True

# Fixed templates can reference identities that do not exist before a grant.
# Only the trusted controller may bind an identity from its same-daemon evidence;
# the grant never supplies these generated IDs. Binding is write-once, no aliasing.
SLOTS=frozenset(("S","T","S_HELPER","T_HELPER","EXEC_0009","EXEC_BACKUP","EXEC_RESTORE","EXEC_0010","EXEC_VERIFY"))
TOKEN=re.compile(r"@([A-Z0-9_]+)@")

def resolve_operation(op,bindings):
    def sub(value):
        def repl(m):
            slot=m[1];need(slot in SLOTS and hex64(bindings.get(slot)),"unbound operation identity")
            return bindings[slot]
        return TOKEN.sub(repl,value)
    path=sub(op.path)
    # Substitute only entire JSON string values, never keys or arbitrary embedded text.
    def body_value(v):
        if type(v) is str:
            if v.startswith("container:") and TOKEN.fullmatch(v[10:]):
                return "container:"+sub(v[10:])
            if TOKEN.fullmatch(v):return sub(v)
            need(TOKEN.search(v) is None,"invalid body identity slot")
            return v
        if type(v) is list:return [body_value(x) for x in v]
        if type(v) is dict:
            need(not any(TOKEN.search(k) for k in v),"invalid object key slot")
            return {k:body_value(x) for k,x in v.items()}
        return v
    body=op.body
    if b"@" in body:
        body=canonical(body_value(json_object(body)))
    return replace(op,path=path,body=body)

class IdentitySlots:
    """Trusted-controller handoff seam. Raw inspect normalization/collection remains HOLD.
    Evidence is a strict projected witness, not a claimed independent runtime observation.
    """
    def __init__(self,generation):
        need(_generation_shape(generation),"generation")
        self.generation=generation
        self._values={}
    def bind(self,slot,identifier,witness):
        need(slot in SLOTS and slot not in self._values and hex64(identifier) and identifier not in self._values.values(),
             "identity slot repeated or aliased")
        need(type(witness) is dict and set(witness)=={"id","slot","engine","ownership_verified"}
             and witness["id"]==identifier and witness["slot"]==slot and witness["engine"]==self.generation
             and witness["ownership_verified"] is True,"unverified identity witness")
        self._values[slot]=identifier
    def resolve(self,op):
        return resolve_operation(op,self._values)

class Reader:
    def __init__(self,con,deadline,clock):
        self.con,self.deadline,self.clock=con,deadline,clock
        self.buf=bytearray()
    def _fill(self):
        remain=self.deadline-self.clock()
        need(remain>0,"response deadline")
        self.con.settimeout(remain)
        data=self.con.recv(65536)
        self.buf.extend(data)
        return bool(data)
    def exact(self,n):
        need(type(n) is int and 0<=n<=MAX_BODY,"body bounds")
        while len(self.buf)<n:
            need(self._fill(),"truncated response")
        data=bytes(self.buf[:n]);del self.buf[:n];return data
    def line(self,limit):
        while True:
            at=self.buf.find(b"\r\n")
            if at>=0:
                need(at+2<=limit,"header/line bound")
                return self.exact(at+2)
            need(len(self.buf)<limit and self._fill(),"truncated or long line")
    def eof(self):
        return not self.buf and not self._fill()
    def response(self,op):
        line=self.line(1024)
        m=re.fullmatch(rb"HTTP/1\.[01] ([0-9]{3}) [^\r\n]*\r\n",line)
        need(m is not None and int(m[1])==op.status,"HTTP status")
        headers={};count=len(line)
        while True:
            line=self.line(4096);count+=len(line)
            need(count<=MAX_HEADER,"header bound")
            if line==b"\r\n":break
            need(b":" in line,"header")
            k,v=line[:-2].split(b":",1);k=k.lower()
            need(re.fullmatch(rb"[a-z0-9-]+",k) and k not in headers,"duplicate/malformed header")
            headers[k]=v.strip().lower()
        need(b"upgrade" not in headers and not (b"transfer-encoding" in headers and b"content-length" in headers),"ambiguous framing")
        if op.stream:
            need(headers.get(b"content-type") in (b"application/vnd.docker.multiplexed-stream",b"application/vnd.docker.raw-stream")
                 and b"content-length" not in headers and b"transfer-encoding" not in headers,"unsupported Exec framing")
            out,err=bytearray(),bytearray()
            while not self.eof():
                h=self.exact(8);need(h[0] in (1,2) and h[1:4]==b"\0\0\0","invalid frame")
                n=int.from_bytes(h[4:],"big")
                need(0<n<=MAX_FRAME and len(out)+len(err)+n<=MAX_BODY,"Exec output bound")
                (out if h[0]==1 else err).extend(self.exact(n))
            return (bytes(out),bytes(err))
        if headers.get(b"transfer-encoding")==b"chunked":
            body=bytearray()
            while True:
                line=self.line(32)
                need(re.fullmatch(rb"[0-9a-fA-F]{1,8}\r\n",line),"chunk size")
                n=int(line,16)
                if not n:
                    need(self.line(4096)==b"\r\n" and self.eof(),"unsupported trailer or extra response")
                    return bytes(body)
                need(len(body)+n<=MAX_BODY,"chunk bound")
                body.extend(self.exact(n));need(self.exact(2)==b"\r\n","chunk terminator")
        need(b"transfer-encoding" not in headers,"unsupported transfer encoding")
        if op.status==204:
            need(headers.get(b"content-length",b"0")==b"0" and self.eof(),"unexpected body")
            return b""
        size=headers.get(b"content-length")
        need(type(size) is bytes and re.fullmatch(rb"[0-9]{1,8}",size),"missing length")
        body=self.exact(int(size));need(self.eof(),"extra response")
        return body

class BoundTransport:
    """Only an exact, ordered operation plan may send. A failure permanently closes it.
    Tests supply fake connector and lease. No production wiring or generic public request API.
    """
    def __init__(self,generation,operations,lease,connector,clock,slots=None):
        dummy={k:format(i+1,"064x") for i,k in enumerate(sorted(SLOTS))}
        need(_generation_shape(generation) and bool(operations) and all(_permitted(resolve_operation(o,dummy)) for o in operations),"invalid operation plan")
        need(slots is None or type(slots) is IdentitySlots and slots.generation==generation,"slot generation")
        self.slots=slots or IdentitySlots(generation)
        need(len({o.name for o in operations})==len(operations),"duplicate operation")
        need(lease["plan_sha256"]==plan_hash(operations) and lease["attempt"]==1 and lease["consumed"] is True,"unconsumed or changed plan")
        self.g,self.ops,self.lease,self.connector,self.clock=generation,tuple(operations),dict(lease),connector,clock
        self.pos=0;self.closed=False;self.outcome="NOT_SENT"
    def step(self,name):
        need(not self.closed,"transport closed; no retry")
        con=None
        self.outcome="NOT_SENT"
        try:
            need(self.pos<len(self.ops) and self.ops[self.pos].name==name,"operation order")
            op=self.slots.resolve(self.ops[self.pos]);need(_permitted(op),"resolved operation disallowed");deadline=self.lease["deadline"]
            need(self.clock()<deadline,"lease expired")
            con=self.connector(self.g,deadline)
            remaining=deadline-self.clock();need(remaining>0,"lease expired")
            con.settimeout(remaining)
            wire=(f"{op.method} {API}{op.path} HTTP/1.1\r\nHost: local\r\nConnection: close\r\n"
                  f"Content-Type: application/json\r\nContent-Length: {len(op.body)}\r\n\r\n").encode("ascii")+op.body
            self.outcome="UNKNOWN_NO_RETRY"
            con.sendall(wire)
            result=Reader(con,deadline,self.clock).response(op)
            need(self.clock()<deadline,"response after expiry")
            self.pos+=1;self.outcome="RESPONSE_RECEIVED_UNVERIFIED"
            return result
        except BaseException:
            self.closed=True
            raise
        finally:
            if con is not None:con.close()
    def exec_result(self,start_name,inspect_name,exec_id):
        """Exec stdout and stderr plus actual exit status, each separate peer-checked request."""
        try:
            need(hex64(exec_id),"exec identity")
            need(self.pos+1<len(self.ops) and self.slots.resolve(self.ops[self.pos]).path==f"/exec/{exec_id}/start"
                 and self.slots.resolve(self.ops[self.pos+1]).path==f"/exec/{exec_id}/json","exec plan identity")
            out,err=self.step(start_name)
            row=json_object(self.step(inspect_name))
            need(row.get("ID")==exec_id and row.get("Running") is False and type(row.get("ExitCode")) is int
                 and 0<=row["ExitCode"]<=255,"unverified Exec status")
            self.outcome="RESPONSE_VERIFIED"
            return out,err,row["ExitCode"]
        except BaseException:
            self.closed=True
            raise

def activate_live(*args,**kwargs):
    raise Hold("OFFLINE CANDIDATE ONLY; actual connector and runtime wiring not authorized")
