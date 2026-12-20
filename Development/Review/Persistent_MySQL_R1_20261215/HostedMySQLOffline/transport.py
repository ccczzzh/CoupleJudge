"""Peer-bound, bounded Engine API transport candidate; no live activation entry.

Socket construction is injected for offline tests. The Linux connector is retained
as a reviewable algorithm, but public live activation remains unconditionally HOLD.
All request targets are fixed by a sealed operation plan, not arbitrary commands.
"""
from __future__ import annotations
from contextlib import closing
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

def _observation(op):
    return (type(op) is Operation and op.method == "GET"
            and op.phase == "observe" and type(op.status) is int and op.status == 200
            and op.stream is False and type(op.body) is bytes and op.body == b""
            and type(op.path) is str)

def _permitted_template(op):
    """Until trusted runtime integration, only bound observations are permitted.
    No command, resource creation/start/delete, volume or broad listing endpoint
    is enabled. Even a matching plan hash cannot grant those permissions.
    """
    return (_observation(op) and (op.path in ("/version", "/info")
            or re.fullmatch(r"/containers/@(?:S|T|S_HELPER|T_HELPER)@/json", op.path) is not None))

def _permitted(op):
    return (_observation(op) and (op.path in ("/version", "/info")
            or re.fullmatch(r"/containers/[0-9a-f]{64}/json", op.path) is not None))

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
    def __init__(self,generation,run_id,plan_sha256):
        need(_generation_shape(generation),"generation")
        need(type(run_id) is str and re.fullmatch(r"[1-9][0-9]{0,18}",run_id)
             and hex64(plan_sha256),"slot run/plan identity")
        self.generation,self.run_id,self.plan_sha256=generation,run_id,plan_sha256
        self._values={}
    def bind(self,slot,identifier,witness):
        need(slot in ("S","T","S_HELPER","T_HELPER") and slot not in self._values and hex64(identifier) and identifier not in self._values.values(),
             "identity slot repeated or aliased")
        need(type(witness) is dict and set(witness)=={"id","slot","engine","run_id","plan_sha256","ownership_verified"}
             and witness["id"]==identifier and witness["slot"]==slot and witness["engine"]==self.generation
             and witness["run_id"]==self.run_id and witness["plan_sha256"]==self.plan_sha256
             and witness["ownership_verified"] is True,"unverified identity witness")
        self._values[slot]=identifier
    def resolve(self,op):
        need(_permitted_template(op),"unbound or prohibited operation template")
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
        need(not op.stream or op.status == 200,"Exec start requires HTTP 200")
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

def _observation_wire(op):
    """One canonical encoding for both the observation and its send-boundary check."""
    need(_permitted(op), "resolved operation disallowed")
    return (f"{op.method} {API}{op.path} HTTP/1.1\r\nHost: local\r\nConnection: close\r\n"
            f"Content-Type: application/json\r\nContent-Length: {len(op.body)}\r\n\r\n").encode("ascii")+op.body


class BoundTransport:
    """Only an exact, ordered operation plan may send. A failure permanently closes it.
    Tests supply fake connector and lease. No production wiring or generic public request API.
    """
    def __init__(self,generation,operations,lease,connector,clock,slots=None,*,connection_scope=None):
        operations=tuple(operations)
        need(_generation_shape(generation) and bool(operations)
             and all(_permitted_template(o) for o in operations),"invalid observation plan")
        need(len({o.name for o in operations})==len(operations),"duplicate operation")
        digest=plan_hash(operations)
        rid=lease.get("run_id")
        need(type(rid) is str and re.fullmatch(r"[1-9][0-9]{0,18}",rid)
             and lease.get("plan_sha256")==digest and type(lease.get("attempt")) is int
             and lease["attempt"]==1 and lease.get("consumed") is True,"unconsumed or changed plan")
        need(slots is None or (type(slots) is IdentitySlots and slots.generation==generation
             and slots.run_id==rid and slots.plan_sha256==digest),"slot generation/run/plan mismatch")
        self.slots=slots or IdentitySlots(generation,rid,digest)
        need((callable(connector) and connection_scope is None)
             or (connector is None and callable(connection_scope)),"exactly one connector route")
        self.g,self.ops,self.lease,self.connector,self.clock=generation,tuple(operations),dict(lease),connector,clock
        self._connection_scope=connection_scope
        self.pos=0;self.closed=False;self.outcome="NOT_SENT"
        self.exec_evidence=None
    def step(self,name):
        need(not self.closed,"transport closed; no retry")
        self.outcome="NOT_SENT"
        try:
            need(self.pos<len(self.ops) and self.ops[self.pos].name==name,"operation order")
            need(self.slots.generation==self.g and self.slots.run_id==self.lease["run_id"]
                 and self.slots.plan_sha256==self.lease["plan_sha256"]
                 and plan_hash(self.ops)==self.lease["plan_sha256"],"slot or plan drift")
            op=self.slots.resolve(self.ops[self.pos]);need(_permitted(op),"resolved operation disallowed");deadline=self.lease["deadline"]
            need(self.clock()<deadline,"lease expired")
            context=(closing(self.connector(self.g,deadline)) if self._connection_scope is None
                     else self._connection_scope(self.g,deadline))
            completed=False
            with context as con:
                remaining=deadline-self.clock();need(remaining>0,"lease expired")
                con.settimeout(remaining)
                wire=_observation_wire(op)
                self.outcome="UNKNOWN_NO_RETRY"
                con.sendall(wire)
                result=Reader(con,deadline,self.clock).response(op)
                need(self.clock()<deadline,"response after expiry")
                completed=True
            # Exit/close can reject identity or isolation drift. Never advance
            # or return response before the final scope check has succeeded.
            need(completed and self.clock()<deadline,"connection scope incomplete or expired")
            self.pos+=1;self.outcome="RESPONSE_RECEIVED_UNVERIFIED"
            return result
        except BaseException:
            self.closed=True
            raise
    def _finish_exec(self,exec_id,out,err,raw_inspect):
        """Offline classification only. Does not dispatch or enable Exec."""
        need(not self.closed,"transport closed; no retry")
        try:
            need(callable(self.connector) and self._connection_scope is None,
                 "fixture-only Exec classification required")
            need(hex64(exec_id) and type(out) is bytes and type(err) is bytes
                 and len(out)+len(err)<=MAX_BODY,"invalid Exec evidence")
            row=json_object(raw_inspect)
            need(row.get("ID")==exec_id and row.get("Running") is False
                 and type(row.get("ExitCode")) is int and 0<=row["ExitCode"]<=255,
                 "unverified Exec status")
            code=row["ExitCode"]
            self.exec_evidence=(out,err,code)
            if code:
                self.outcome="EXEC_FAILED_NO_RETRY"
                raise Hold("nonzero Exec exit; stop all further operations")
            # A zero result in this offline classifier cannot authorize a phase.
            return self.exec_evidence
        except BaseException:
            self.closed=True
            raise
    def exec_result(self,start_name,inspect_name,exec_id):
        """Reserved interface; no Exec operation before trusted helper integration."""
        self.closed=True
        raise Hold("EXEC HOLD: trusted helper, phase proof and exit-status fence not integrated")

def activate_live(*args,**kwargs):
    raise Hold("OFFLINE CANDIDATE ONLY; actual connector and runtime wiring not authorized")
