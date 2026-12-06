"""P1-E R1: synthetic response evidence only; no live process, network or Docker.
Filesystem checks assume an owner-controlled isolated directory, not an adversary
concurrently replacing ancestors. Windows ACL/crash durability not established.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import hashlib, json, os, re, stat, uuid
import transport as t

VERSION='1.1-L3-P1E-R1'
MAIN='4ebdda461cd15930499596226ef5b7c3d44726b2'
MAX_EVIDENCE=8192
class EvidenceError(Exception): pass

def require(ok, code):
    if not ok: raise EvidenceError(code)

def sha(raw): return hashlib.sha256(raw).hexdigest()

def inspect_path(path, directory=False):
    """Reject links, reparse points and wrong kinds, including ancestors."""
    path=Path(path)
    require(path.is_absolute() and '..' not in path.parts,'UNSAFE_ROOT')
    for p in reversed((path,*path.parents)):
        s=p.lstat()
        require(not stat.S_ISLNK(s.st_mode) and not (getattr(s,'st_file_attributes',0)&1024),'REPARSE_OR_SYMLINK')
        require(stat.S_ISDIR(s.st_mode) if p!=path or directory else stat.S_ISREG(s.st_mode),'NONREGULAR_PATH')
    return path

def safe_name(name):
    require(type(name) is str and re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,100}',name) is not None and not name.endswith(('.', ' ')),'UNSAFE_EVIDENCE_NAME')
    require(name.split('.')[0].upper() not in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))},'RESERVED_NAME')
    return name

def exclusive_write(root,name,raw,limit=MAX_EVIDENCE):
    require(type(raw) is bytes and len(raw)<=limit,'EVIDENCE_SIZE')
    root=inspect_path(root,True); path=root/safe_name(name)
    flags=os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_BINARY',0)|getattr(os,'O_NOFOLLOW',0)
    fd=os.open(path,flags,0o600)
    try:
        before=os.fstat(fd); require(stat.S_ISREG(before.st_mode) and before.st_nlink==1,'NONREGULAR_WRITE')
        view=memoryview(raw)
        while view:
            count=os.write(fd,view); require(type(count) is int and 0<count<=len(view),'SHORT_WRITE');view=view[count:]
        os.fsync(fd)
    finally: os.close(fd)
    inspect_path(path);flags=os.O_RDONLY|getattr(os,'O_BINARY',0)|getattr(os,'O_NOFOLLOW',0)
    readfd=os.open(path,flags)
    try:
        after=os.fstat(readfd); require(stat.S_ISREG(after.st_mode) and after.st_nlink==1 and os.path.samestat(before,after),'READBACK_IDENTITY')
        with os.fdopen(readfd,'rb',closefd=False) as stream: actual=stream.read(limit+1)
        require(actual==raw,'READBACK_MISMATCH')
    finally: os.close(readfd)
    return sha(raw)

class EvidenceStore:
    def __init__(self,parent):
        parent=inspect_path(parent,True)
        self.run_id=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex
        self.root=parent/('CJ_E_'+self.run_id)
        self.root.mkdir(mode=0o700,exist_ok=False)
        inspect_path(self.root,True)
    def save(self,name,record):
        raw=(json.dumps(record,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)+'\n').encode('ascii')
        return exclusive_write(self.root,name,raw)

@dataclass(frozen=True)
class SyntheticReply:
    reply: t.Reply
    complete: bool=True

@dataclass(frozen=True)
class Outcome:
    status: str
    primary_error: str | None
    evidence_error: str | None
    evidence_sha256: str | None
    value: object=None

class EvidenceCollector:
    """Only exact immutable fixture type; never execute argv or retry requests."""
    def __init__(self,store,fixtures):
        require(type(store) is EvidenceStore,'STORE_TYPE')
        require(type(fixtures) is dict and all(type(k) is t.Op and type(v) is SyntheticReply and type(v.reply) is t.Reply for k,v in fixtures.items()),'FIXTURE_TYPE')
        self.store=store;self.fixtures=dict(fixtures);self.seen=set()
    def collect(self,op):
        require(type(op) is t.Op,'UNSUPPORTED_OPERATION')
        if op in self.seen: return Outcome('BLOCKED','RETRY_FORBIDDEN',None,None)
        self.seen.add(op)
        primary=None;value=None
        record=dict(schema=VERSION,scope='SYNTHETIC_ONLY',reviewed_main=MAIN,run_id=self.store.run_id,operation=op.value,argv=list(t.plan(op)),timeout_ms=t.TIMEOUT_MS,status='BLOCKED',primary_error=None,complete=None,stdout_bytes=None,stderr_bytes=None,stdout_sha256=None,stderr_sha256=None,exit_code=None,timed_out=None,elapsed_ms=None,row_count=None,raw_output_retained=False,baseline_approved=False,release='V1_NO_GO')
        item=self.fixtures.get(op)
        if item is None: primary='FIXTURE_MISSING'
        else:
            r=item.reply
            for name in ('stdout','stderr'):
                v=getattr(r,name)
                if type(v) is bytes:
                    record[name+'_bytes']=len(v)
                    if len(v)<=t.MAX_BYTES: record[name+'_sha256']=sha(v)
            if type(item.complete) is bool: record['complete']=item.complete
            if type(r.exit_code) is int and -(2**31)<=r.exit_code<2**31: record['exit_code']=r.exit_code
            if type(r.timed_out) is bool: record['timed_out']=r.timed_out
            if type(r.elapsed_ms) is int and 0<=r.elapsed_ms<=2**63-1: record['elapsed_ms']=r.elapsed_ms
            try:
                t.need(type(item.complete) is bool,'COMPLETENESS_TYPE')
                t.need(type(r.stdout) is bytes and type(r.stderr) is bytes,'REPLY_BYTE_TYPE')
                t.need(len(r.stdout)<=t.MAX_BYTES and len(r.stderr)<=t.MAX_BYTES,'OUTPUT_BYTE_LIMIT_OR_TYPE')
                t.need(type(r.timed_out) is bool and type(r.elapsed_ms) is int and 0<=r.elapsed_ms<=2**63-1,'REPLY_TIMING_TYPE')
                t.need(r.exit_code is None or (type(r.exit_code) is int and -(2**31)<=r.exit_code<2**31),'EXIT_CODE_TYPE')
                t.need(not r.timed_out and r.elapsed_ms<=t.TIMEOUT_MS,'TRANSPORT_TIMEOUT')
                t.need(r.exit_code==0,'TRANSPORT_EXIT_NONZERO_OR_MISSING')
                t.need(r.stderr==b'','STDERR_REVIEW_REQUIRED')
                t.need(item.complete,'PARTIAL_OUTPUT')
                value=t.collect(t.FakeTransport({op:r}),op)
                record['row_count']=len(value) if type(value) is list else 1
                record['status']='PARSED_SYNTHETIC_PENDING_EVIDENCE_VERIFICATION'
            except t.Blocked as exc: primary=str(exc)
            except Exception: primary='UNEXPECTED_SYNTHETIC_ERROR'
        record['primary_error']=primary
        try:
            digest=self.store.save(op.value+'.json',record)
        except EvidenceError as exc: return Outcome('BLOCKED',primary,str(exc),None)
        except OSError as exc: return Outcome('BLOCKED',primary,'EVIDENCE_IO_'+type(exc).__name__,None)
        except Exception: return Outcome('BLOCKED',primary,'EVIDENCE_UNEXPECTED',None)
        return Outcome('BLOCKED' if primary else 'PARSED_SYNTHETIC_EVIDENCE_VERIFIED',primary,None,digest,None if primary else value)
