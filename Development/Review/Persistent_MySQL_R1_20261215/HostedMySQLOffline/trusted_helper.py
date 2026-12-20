"""Non-activated Linux controller/helper mechanisms. Only local IPC is executable.
No Engine socket dial, resource creation, SQL, CLI or Exec dispatch is implemented.
Allocation/SQL/Exec receipts are candidate validators, not authenticated live evidence.
"""
from dataclasses import asdict
import hashlib
import hmac
import os
from pathlib import Path
import re
import socket
import struct
import subprocess
import sys
import time

from authorization import Hold, need, canonical, digest, hex64, json_object
from controller_helper import REV9, REV10, SLOTS, PLAN
from targets import Target, PhaseFence, project_engine_target, verify_pair, verify_proof
from transport import BoundTransport, plan_hash

MAX_MESSAGE = 16384
IPC_TIMEOUT = 5
SESSION_QUERY = "SELECT CONNECTION_ID(), @@server_uuid, DATABASE(), CURRENT_USER()"
REVISION_QUERY = "SELECT version_num FROM alembic_version"

def process_start(pid):
    """Linux /proc starttime; comm can contain spaces and ')'."""
    need(type(pid) is int and pid > 0, "invalid PID")
    raw = Path(f"/proc/{pid}/stat").read_text()
    fields = raw[raw.rindex(")")+2:].split()
    start = int(fields[19])
    need(start > 0, "invalid process generation")
    return start

def process_namespace(pid, expected_start):
    """Sample real namespace identity with starttime on both sides (not a pidfd guarantee)."""
    need(process_start(pid) == expected_start, "process generation drift")
    s = os.stat(f"/proc/{pid}/ns/net")
    need(process_start(pid) == expected_start, "namespace process replaced")
    return f"{s.st_dev}:{s.st_ino}"

def phase_command(target, phase):
    """Exact reviewed candidate argv, never executed here. CLI wiring remains HOLD."""
    need(type(target) is Target and (target.role,phase) in (("S","0009"),("T","0010")), "phase target")
    rev = REV9 if phase == "0009" else REV10
    return {"container_id":target.container_id, "helper_id":target.helper_id, "phase":phase,
            "argv":["/cj-venv/bin/python","-m","alembic","-c","/cj-input/backend/alembic.ini","upgrade",rev],
            "cwd":"/cj-input/backend","before_revision":None if phase=="0009" else REV9,"after_revision":rev,
            "session_query":SESSION_QUERY,"revision_query":REVISION_QUERY}

def _check_request(req):
    need(set(req)=={"key","proof","target","lease","source_sha","backend_sha256","phase","now","command"},"request fields")
    target=Target(**req["target"])
    key=bytes.fromhex(req["key"]); raw=canonical(req["proof"])
    p=verify_proof(raw,key,target=target,lease=req["lease"],source_sha=req["source_sha"],
                   backend_sha256=req["backend_sha256"],phase=req["phase"],namespace=target.namespace,now=req["now"])
    need(req["command"]==phase_command(target,req["phase"]), "phase command changed")
    return key, {"kind":"LOCAL_IPC_PROOF_ONLY","proof_sha256":digest(raw),"command_sha256":digest(canonical(req["command"])),
                 "run_id":p["run_id"],"phase":p["phase"],"helper_pid":os.getpid(),
                 "helper_start":process_start(os.getpid()),
                 "helper_namespace":process_namespace(os.getpid(),process_start(os.getpid())),
                 "runtime_authorization":"HOLD"}

def _send_packet(sock,obj,deadline):
    data=canonical(obj)
    need(0<len(data)<=MAX_MESSAGE,"IPC packet size")
    remaining=deadline-time.monotonic()
    need(remaining>0,"IPC deadline")
    sock.settimeout(remaining)
    need(sock.send(data)==len(data),"IPC incomplete packet")

def _recv_packet(sock,pid,uid,start,deadline):
    remaining=deadline-time.monotonic()
    need(remaining>0,"IPC deadline")
    sock.settimeout(remaining)
    data,anc,flags,_=sock.recvmsg(MAX_MESSAGE,socket.CMSG_SPACE(12))
    need(data and not flags & (socket.MSG_TRUNC|socket.MSG_CTRUNC),"IPC packet truncated")
    need(len(anc)==1 and anc[0][:2]==(socket.SOL_SOCKET,socket.SCM_CREDENTIALS)
         and len(anc[0][2])==12,"IPC credential missing")
    peer=struct.unpack("3i",anc[0][2])
    need(peer[:2]==(pid,uid) and process_start(pid)==start,"IPC sender identity")
    return json_object(data)

def _child(fd,parent,parent_start):
    """Only an inherited private endpoint; kernel per-message credentials bind actual sender."""
    need(os.getppid()==parent,"unexpected parent")
    with socket.socket(fileno=fd) as sock:
        deadline=time.monotonic()+IPC_TIMEOUT
        req=_recv_packet(sock,parent,os.getuid(),parent_start,deadline)
        key,receipt=_check_request(req)
        _send_packet(sock,{"receipt":receipt,"mac":hmac.new(key,canonical(receipt),hashlib.sha256).hexdigest()},deadline)
        # Keep the child alive until the parent has sampled its namespace.
        ack=_recv_packet(sock,parent,os.getuid(),parent_start,deadline)
        need(ack=={"ack":digest(canonical(receipt))},"helper acknowledgement")

class LocalHelperChannel:
    """One local cross-process packet exchange. No network listener, CLI or Exec.
    Same UID is not a privilege boundary; production credential isolation pending.
    """
    def __init__(self):
        self._used=False

    def exchange(self, *, proof, key, target, lease, source_sha, backend_sha256, phase, now, command):
        need(not self._used,"channel terminal; no retry")
        self._used=True
        verify_proof(proof,key,target=target,lease=lease,source_sha=source_sha,backend_sha256=backend_sha256,
                     phase=phase,namespace=target.namespace,now=now)
        need(command==phase_command(target,phase),"phase command changed")
        req={"key":key.hex(),"proof":json_object(proof),"target":asdict(target),"lease":lease,
             "source_sha":source_sha,"backend_sha256":backend_sha256,"phase":phase,"now":now,"command":command}
        # socketpair avoids a named listening endpoint; SOCK_SEQPACKET preserves message boundaries.
        parent_sock,child_sock=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        with parent_sock,child_sock:
            for endpoint in (parent_sock,child_sock):
                endpoint.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
            deadline=time.monotonic()+IPC_TIMEOUT
            fd=child_sock.fileno()
            child=subprocess.Popen([sys.executable,"-E","-s",str(Path(__file__).resolve()),"--offline-helper",
                str(fd),str(os.getpid()),str(process_start(os.getpid()))],stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env={},close_fds=True,pass_fds=(fd,))
            try:
                child_sock.close()
                start=process_start(child.pid)
                _send_packet(parent_sock,req,deadline)
                answer=_recv_packet(parent_sock,child.pid,os.getuid(),start,deadline)
                need(set(answer)=={"receipt","mac"} and hex64(answer["mac"]),"helper receipt envelope")
                r=answer["receipt"]
                need(hmac.compare_digest(answer["mac"],hmac.new(key,canonical(r),hashlib.sha256).hexdigest()),"helper receipt MAC")
                need(r=={"kind":"LOCAL_IPC_PROOF_ONLY","proof_sha256":digest(proof),
                         "command_sha256":digest(canonical(command)),"run_id":lease["run_id"],"phase":phase,
                         "helper_pid":child.pid,"helper_start":start,
                         "helper_namespace":process_namespace(child.pid,start),
                         "runtime_authorization":"HOLD"},"helper receipt binding")
                _send_packet(parent_sock,{"ack":digest(canonical(r))},deadline)
                need(child.wait(timeout=max(0.01,deadline-time.monotonic()))==0,"helper failed")
                return r
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait()

def allocation_intent(run_id, slot, image_config):
    """Fixed resource identity recipe only; no resource creation or dispatch."""
    need(type(run_id) is str and re.fullmatch(r"[1-9][0-9]{0,18}",run_id) and slot in SLOTS
         and re.fullmatch(r"sha256:[0-9a-f]{64}",image_config),"allocation scope")
    return _allocation_intent(run_id, slot, image_config)


def _allocation_intent(run_id, slot, image_config):
    """Shared fixed renderer; only the pre-run recipe uses symbolic @RUN@."""
    role=slot[0]
    return {"slot":slot,"run_id":run_id,"name":f"cj-p026-{run_id}-{slot.lower().replace('_','-')}",
            "image_config":image_config,"label":f"{run_id}:{role}","network":"container" if slot.endswith("_HELPER") else "none",
            "volume":f"cj-p026-{run_id}-source" if slot.endswith("_HELPER") else f"cj-p026-{run_id}-{role.lower()}",
            "read_only":slot.endswith("_HELPER")}

class AllocationReceipts:
    """Bind exact generated IDs from ordered candidate create receipts, never send POST.
    Raw receipt bytes remain unauthenticated until future reviewed same-daemon creation transport.
    """
    def __init__(self,generation,run_id,pins):
        self.generation=generation;self.run_id=run_id
        self.intents=tuple(allocation_intent(run_id,s,pins["helper_config" if s.endswith("_HELPER") else "image_config"]) for s in SLOTS)
        self._ids={};self._closed=False
        self._transport=None;self._pair=None;self._stage=0
        self._pins_hash=digest(canonical(pins))
    def accept(self,slot,raw):
        need(not self._closed,"allocation terminal")
        try:
            need(len(self._ids)<len(SLOTS) and slot==SLOTS[len(self._ids)],"allocation order")
            row=json_object(raw)
            need(set(row)=={"Id","Warnings"} and hex64(row["Id"]) and row["Warnings"] in (None,[]) and row["Id"] not in self._ids.values(),"allocation receipt")
            self._ids[slot]=row["Id"]
        except BaseException:
            self._closed=True
            raise
    def collect(self, transport):
        """Collect four exact inspect responses over existing read-only transport.
        Caller must have a separately authenticated allocator/connector before live use.
        """
        need(not self._closed,"allocation terminal")
        self._closed=True
        try:
            need(type(transport) is BoundTransport and transport.g==self.generation and transport.lease["run_id"]==self.run_id
                 and transport.ops==PLAN and len(self._ids)==4 and transport.pos==0,"collector scope")
            rows={}
            for i,slot in enumerate(SLOTS):
                need(transport.slots.resolve(PLAN[i]).path==f"/containers/{self._ids[slot]}/json","allocator/collector mismatch")
                row=json_object(transport.step(slot)); intent=self.intents[i]
                need(row["Id"]==self._ids[slot] and row["Name"]=="/"+intent["name"] and row["Image"]==intent["image_config"]
                     and row["Config"]["Labels"]["cj.p026.run"]==intent["label"],"inspect resource mismatch")
                mode="container:"+self._ids[slot[0]] if intent["network"]=="container" else "none"
                need(row["HostConfig"]["NetworkMode"]==mode,"inspect network mismatch")
                rows[slot]=row
            self._transport=transport
            self._lease=canonical(transport.lease)
            self._rows=canonical(rows)
            return rows
        except BaseException:
            transport.closed=True
            raise

    def _bound(self,transport):
        need(self._transport is transport and not transport.closed and transport.pos==len(PLAN)
             and transport.ops==PLAN and transport.g==self.generation
             and canonical(transport.lease)==self._lease
             and transport.lease["run_id"]==self.run_id
             and transport.slots.generation==self.generation
             and transport.slots.run_id==self.run_id
             and transport.slots.plan_sha256==plan_hash(PLAN)==transport.lease["plan_sha256"]
             and all(transport.slots.resolve(op).path==f"/containers/{self._ids[op.name]}/json" for op in PLAN),
             "collector/transport identity drift")

    def project_pair(self,transport,fixtures,pins):
        self._bound(transport)
        need(self._pair is None and digest(canonical(pins))==self._pins_hash==transport.lease["pins_hash"],
             "collector pins or repeated projection")
        rows=json_object(self._rows)
        targets,observations=[],[]
        for role in ("S","T"):
            inp=fixtures(role)
            need(type(inp) is dict and set(inp)=={"volume","db_image","helper_image","probe"},"collector fixture shape")
            t,obs=project_engine_target(role=role,run_id=self.run_id,
                daemon_generation=digest(canonical(asdict(self.generation))),db=rows[role],
                helper=rows[role+"_HELPER"],**inp)
            targets.append(t);observations.append(obs)
        self._bound(transport)
        self._pair=verify_pair(*targets,*observations,pins,self.run_id)
        self._source_sha=pins["source_sha"]
        return self._pair

    def check_phase(self,transport,pair,fence,target,lease,proof,key,source_sha,backend_sha256,phase,now):
        self._bound(transport)
        need(self._pair is pair and type(fence) is PhaseFence and fence.pair is pair
             and canonical(lease)==self._lease and lease["pins_hash"]==pair.pins_hash
             and source_sha==self._source_sha and type(lease["attempt"]) is int and lease["attempt"]==1
             and lease["consumed"] is True and lease["issued"]<=now<lease["expires"]
             and transport.clock()<lease["deadline"]
             and (self._stage,phase,target)==((0,"0009",pair.source) if self._stage==0 else (1,"0010",pair.restore))
             and fence.state==phase+"_ISSUED","phase/collector/lease binding")
        p=verify_proof(proof,key,target=target,lease=lease,source_sha=source_sha,
            backend_sha256=backend_sha256,phase=phase,namespace=target.namespace,now=now)
        need(p["pair_observation_hash"]==pair.observation_hash and p["phase_evidence_hash"]==fence.evidence_hash,
             "proof observation/fence binding")

def session_observation(target, values, revision, helper_pid, helper_start):
    """Normalize a fixed SELECT result; no SQL call. Bind to exact local process generation."""
    need(type(values) in (list,tuple) and len(values)==4,"SQL row shape")
    cid,uuid,db,user=values
    need(type(cid) is int and cid>0 and uuid==target.server_uuid and db=="btwn_b4_synthetic"
         and user=="btwn_b4_test@localhost","SQL connection identity")
    need(process_namespace(helper_pid,helper_start)==target.namespace,"helper namespace mismatch")
    need(revision in (None,REV9,REV10),"SQL revision malformed")
    return {"container_id":target.container_id,"helper_id":target.helper_id,
            "namespace":target.namespace,"server_uuid":uuid,"session":digest(canonical([cid,uuid,helper_pid,helper_start])),
            "revision":revision}

def validate_exec(transport,target,phase,command,before,after,exec_id,out,err,raw_inspect):
    """Check exact command and session receipts, classify existing Exec response; no dispatch."""
    try:
        need(command==phase_command(target,phase),"command mismatch")
        need(type(transport) is BoundTransport and not transport.closed
             and transport.clock()<transport.lease["deadline"],"Exec receipt transport/lease")
        inspect=json_object(raw_inspect)
        need(inspect.get("ContainerID")==target.helper_id
             and type(inspect.get("ProcessConfig")) is dict
             and inspect["ProcessConfig"].get("entrypoint")==command["argv"][0]
             and inspect["ProcessConfig"].get("arguments")==command["argv"][1:],"Exec inspect command or helper mismatch")
        for row,rev in ((before,command["before_revision"]),(after,command["after_revision"])):
            need(set(row)=={"container_id","helper_id","namespace","server_uuid","session","revision"}
                 and row["container_id"]==target.container_id and row["helper_id"]==target.helper_id
                 and row["namespace"]==target.namespace and row["server_uuid"]==target.server_uuid
                 and hex64(row["session"]) and row["revision"]==rev,"SQL session or revision drift")
        need(before["session"]==after["session"],"SQL session replaced")
        return transport._finish_exec(exec_id,out,err,raw_inspect)
    except BaseException:
        transport.closed=True
        raise

def bound_session(target,raw,ipc):
    """Bind synthetic SQL row to authenticated local Helper. Local and simulated target
    namespaces are distinct evidence domains; no SQL has been executed."""
    need(type(raw) is dict and set(raw)=={"values","revision","helper_pid","helper_start","helper_namespace",
         "container_id","helper_id","namespace"},"bound session shape")
    need(all(type(raw[k]) is type(ipc[k]) and raw[k]==ipc[k] for k in ("helper_pid","helper_start","helper_namespace"))
         and raw["container_id"]==target.container_id and raw["helper_id"]==target.helper_id
         and raw["namespace"]==target.namespace,"SQL/helper identity drift")
    values=raw["values"]
    need(type(values) in (list,tuple) and len(values)==4,"SQL row shape")
    cid,uuid,db,user=values
    need(type(cid) is int and cid>0 and uuid==target.server_uuid and db=="btwn_b4_synthetic"
         and user=="btwn_b4_test@localhost","SQL connection identity")
    return {"container_id":target.container_id,"helper_id":target.helper_id,
            "namespace":target.namespace,"server_uuid":uuid,"revision":raw["revision"],
            "session":digest(canonical([cid,uuid,ipc["helper_pid"],ipc["helper_start"],
              ipc["helper_namespace"],ipc["proof_sha256"],ipc["command_sha256"],target.container_id,target.helper_id]))}

class LocalPhase:
    """Only the collected, pair-bound offline phase may receive simulated SQL/Exec."""
    def __init__(self):
        self.channel=LocalHelperChannel()
    def run(self, *, transport, allocation, pair, fence, proof, key, target, lease, source_sha,
            backend_sha256, phase, now, receipt_factory):
        try:
            # LocalPhase is deliberately fixture-only. A contextual hosted
            # transport must never turn synthetic SQL/Exec receipts into phase evidence.
            need(type(transport) is BoundTransport and callable(transport.connector)
                 and transport._connection_scope is None, "fixture-only phase transport required")
            need(type(allocation) is AllocationReceipts,"collector required")
            def check():
                allocation.check_phase(transport,pair,fence,target,lease,proof,key,source_sha,backend_sha256,phase,now())
            check()
            command=phase_command(target,phase)
            r=self.channel.exchange(proof=proof,key=key,target=target,lease=lease,source_sha=source_sha,
                backend_sha256=backend_sha256,phase=phase,now=now(),command=command)
            check()
            receipt=receipt_factory(target,phase,dict(r))
            check()
            need(type(receipt) is dict and set(receipt)=={"proof_sha256","command_sha256","before","after","exec_id","stdout","stderr","inspect"}
                 and receipt["proof_sha256"]==r["proof_sha256"] and receipt["command_sha256"]==r["command_sha256"],"phase receipt binding")
            before,after=(bound_session(target,receipt[k],r) for k in ("before","after"))
            result=validate_exec(transport,target,phase,command,before,after,
                                 receipt["exec_id"],receipt["stdout"],receipt["stderr"],receipt["inspect"])
            check()
            allocation._stage+=1
            return {"ipc":r,"session":before["session"],"exec_id":receipt["exec_id"],"exit":result[2],"runtime_authorization":"HOLD"}
        except BaseException:
            transport.closed=True
            raise

def activate_live(*args,**kwargs):
    raise Hold("LIVE HOLD: actual allocator, SQL capture, CLI/Exec wiring and runtime approval missing")

if __name__=="__main__":
    need(len(sys.argv)==5 and sys.argv[1]=="--offline-helper","offline worker only")
    _child(int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))
