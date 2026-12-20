"""Offline Engine lifecycle adapter. NO real socket, POST, DELETE, SQL or CLI dispatch.

The existing BoundTransport still permits only read-only observations. This module
consumes an ordered, immutable *synthetic HTTP transcript* of lifecycle operations,
using the same peer and bounded response parser. An actual daemon, runtime grant,
source staging, credentials and exclusive volume ownership remain HOLD.
"""
from dataclasses import asdict
import re
import stat
import struct
from types import SimpleNamespace

from authorization import need, Hold, canonical, digest, json_object, hex64
from controller_helper import PLAN, SLOTS, OfflineController
from trusted_helper import AllocationReceipts, allocation_intent
from transport import API, Operation, Reader, open_peer, plan_hash, _generation_shape, resolve_operation
import time

def _op(name,method,path,status,body=None):
    return Operation(name,method,path,b"" if body is None else canonical(body),status,"offline-resource")

def volume_name(run_id,role):
    return f"cj-p026-{run_id}-{role.lower()}"

def volume_labels(run_id,role):
    return {"cj.p026.run":f"{run_id}:{role}","cj.p026.lifecycle":"offline-candidate"}

def container_body(intent,db_id=None):
    helper=intent["read_only"]
    return {"Image":intent["image_config"],"Labels":{"cj.p026.run":intent["label"],
        "cj.p026.lifecycle":"offline-candidate"},"User":"1000" if helper else "",
        "HostConfig":{"NetworkMode":"container:"+db_id if helper else "none",
        "Privileged":False,"PublishAllPorts":False,"PortBindings":{},
        "RestartPolicy":{"Name":"no"},"Binds":[],
        "SecurityOpt":["no-new-privileges"],"Mounts":[{"Type":"volume","Source":intent["volume"],
        "Target":"/cj-input" if helper else "/var/lib/mysql","ReadOnly":helper}]}}

def _prepare_operations(run_id,pins,intents):
    """Exact existing prefix, shared by fixture lifecycle and pre-run template."""
    images=tuple(_op("image-"+role,"GET","/images/"+pins[key]+"/json",200)
                 for role,key in (("db","image_config"),("helper","helper_config")))
    absence=tuple(_op("absent-volume-"+r,"GET","/volumes/"+volume_name(run_id,r),404)
                  for r in ("S","T","source")) + tuple(
        _op("absent-"+s,"GET","/containers/"+intents[s]["name"]+"/json",404) for s in SLOTS)
    volumes=tuple((_op("create-volume-"+r,"POST","/volumes/create",201,
                      {"Name":volume_name(run_id,r),"Driver":"local","DriverOpts":{},"Labels":volume_labels(run_id,r)}),
                   _op("inspect-volume-"+r,"GET","/volumes/"+volume_name(run_id,r),200))
                  for r in ("S","T","source"))
    return images,absence,volumes


def _create_operation(slot,intent,db_id):
    return _op("create-"+slot,"POST","/containers/create?name="+intent["name"],201,
               container_body(intent,db_id))


def _start_operations(slot,identifier):
    path="/containers/"+identifier
    return (_op("created-"+slot,"GET",path+"/json",200),
            _op("start-"+slot,"POST",path+"/start",204),
            _op("started-"+slot,"GET",path+"/json",200))


class _TranscriptSocket:
    """In-memory socket protocol for open_peer / Reader; no OS socket construction."""
    def __init__(self,generation,wire,response):
        self.g=generation;self.wire=wire;self.response=bytes(response);self.sent=False;self.closed=False
    def settimeout(self,seconds):need(seconds>0,"fixture deadline")
    def connect(self,path):need(path==self.g.path and not self.closed,"fixture peer path")
    def getsockopt(self,*args):return struct.pack("3i",self.g.pid,self.g.uid,0)
    def sendall(self,data):
        need(not self.sent and not self.closed and data==self.wire,"transcript request mismatch")
        self.sent=True
    def recv(self,count):
        need(self.sent and not self.closed,"fixture read before send")
        out,self.response=self.response[:count],self.response[count:]
        return out
    def close(self):self.closed=True

def _wire(op):
    return (f"{op.method} {API}{op.path} HTTP/1.1\r\nHost: local\r\nConnection: close\r\n"
            f"Content-Type: application/json\r\nContent-Length: {len(op.body)}\r\n\r\n").encode("ascii")+op.body

class Transcript:
    """Exact pre-recorded fake responses, no injected network connector or dispatch callback."""
    __slots__=("g","clock","deadline","outcome","log",
               "__recipe","__rows","__state","__weakref__")
    _SEALED=frozenset(("_Transcript__recipe","_Transcript__rows","g"))
    _STATE_FIELDS=frozenset(("pos","closed","_Transcript__state"))

    def __setattr__(self,name,value):
        if name in self._STATE_FIELDS:
            self.close()
            raise AttributeError("transcript cursor/terminal state is read-only")
        if name in self._SEALED and hasattr(self,name):
            raise AttributeError("transcript definition is read-only")
        object.__setattr__(self,name,value)

    def __delattr__(self,name):
        if name in self._STATE_FIELDS:
            self.close()
            raise AttributeError("transcript cursor/terminal state is read-only")
        if name in self._SEALED:
            raise AttributeError("transcript definition is read-only")
        object.__delattr__(self,name)

    @property
    def pos(self):
        return self.__state[0]

    @property
    def closed(self):
        return self.__state[1]

    def close(self):
        # Only terminal transition is public; no reset or cursor setter.
        object.__setattr__(self,"_Transcript__state",(self.pos,True))

    @property
    def mutation_recipe(self):
        return self.__recipe

    @property
    def rows(self):
        return self.__rows

    def __init__(self,generation,rows,clock,deadline,mutation_recipe=None):
        need(not hasattr(self,"_Transcript__state"),"transcript already initialized")
        need(_generation_shape(generation) and type(rows) in (list,tuple),"transcript scope")
        need(all(type(o) is Operation and type(raw) is bytes for o,raw in rows),"transcript entry")
        self.__rows=tuple((op, raw) for op,raw in rows)
        self.__recipe=mutation_recipe
        self.g=generation;self.clock=clock;self.deadline=deadline
        object.__setattr__(self,"_Transcript__state",(0,False))
        self.outcome="NOT_SENT";self.log=[]
    def connect(self,op,generation,deadline):
        try:
            need(not self.closed and generation==self.g and deadline<=self.deadline
                 and self.clock()<deadline and self.pos<len(self.rows),"transcript scope/deadline")
            if self.__recipe is not None:
                self.__recipe.check(self,op)
            expected,raw=self.rows[self.pos]
            need(expected==op,"transcript operation order/body")
            con=_TranscriptSocket(self.g,_wire(op),raw)
            peer=open_peer(self.g,lstat=lambda _:SimpleNamespace(st_mode=stat.S_IFSOCK,st_dev=self.g.dev,st_ino=self.g.ino),
                process_start=lambda _:self.g.start,socket_factory=lambda *_:con,deadline=deadline,clock=self.clock)
            object.__setattr__(self,"_Transcript__state",(self.pos+1,False))
            self.log.append(op.name)
            return peer
        except BaseException:
            self.close()
            raise
    def exchange(self,op):
        need(not self.closed,"transcript closed; no retry")
        con=None;self.outcome="NOT_SENT"
        try:
            con=self.connect(op,self.g,self.deadline)
            self.outcome="UNKNOWN_NO_RETRY"
            con.sendall(_wire(op));raw=Reader(con,self.deadline,self.clock).response(op)
            need(self.clock()<self.deadline,"receipt after deadline")
            self.outcome="RESPONSE_RECEIVED_UNVERIFIED";return raw
        except BaseException:
            self.close();raise
        finally:
            if con is not None:con.close()

class Lifecycle:
    """One synthetic lifecycle, fixed operation order, no fallback or automatic cleanup.
    Name-based volume deletion is deliberately withheld pending exclusive ownership
    and real cleanup authorization; do not confuse a clean fixture with a clean daemon.
    """
    def __init__(self,*,generation,pins,run_id,transcript):
        need(type(transcript) is Transcript and transcript.g==generation and
             type(run_id) is str and re.fullmatch(r"[1-9][0-9]{0,18}",run_id)
             and pins["plan_sha256"]==plan_hash(PLAN),"lifecycle scope")
        self._initialize(generation,pins,run_id,transcript)
    def _initialize(self,generation,pins,run_id,io):
        self.g=generation;self.pins=dict(pins);self.run_id=run_id;self.io=io
        self.intents={s:allocation_intent(run_id,s,pins["helper_config" if s.endswith("_HELPER") else "image_config"]) for s in SLOTS}
        self.ids={};self.volumes={};self.images={};self.created={};self.running={}
        self._begun=False;self._finished=False;self.cleanup=[];self._lease=None
    def bind_lease(self,lease,now,clock):
        need(self._lease is None and not self._begun and lease["run_id"]==self.run_id
             and lease["consumed"] is True and type(lease["attempt"]) is int and lease["attempt"]==1
             and lease["pins_hash"]==digest(canonical(self.pins)) and lease["plan_sha256"]==plan_hash(PLAN)
             and self.io.clock is clock and self.io.deadline>=lease["deadline"],"lifecycle lease identity")
        if self.io.mutation_recipe is not None:
            self.io.mutation_recipe.bind(self.io,lease,self.pins)
        self._lease=canonical(lease);self.now=now
        self.io.deadline=lease["deadline"]
        self._alive()
    def _alive(self):
        need(self._lease is not None and not self.io.closed,"lifecycle unbound/closed")
        l=json_object(self._lease)
        need(l["issued"]<=self.now()<l["expires"] and self.io.clock()<self.io.deadline,"lifecycle expired")
    def _request(self,op):
        self._alive()
        raw=self.io.exchange(op)
        self._alive()
        return raw
    def _json(self,op):
        return json_object(self._request(op))
    def _volume(self,role,row):
        name=volume_name(self.run_id,role)
        need(row["Name"]==name and row["Driver"]=="local" and row["Scope"]=="local"
             and row["Labels"]==volume_labels(self.run_id,role) and row["Options"] in ({},None)
             and type(row["CreatedAt"]) is str and row["CreatedAt"],"volume ownership")
        return canonical(row)
    def prepare(self):
        self._alive()
        need(not self._begun,"lifecycle already used");self._begun=True
        # Fixed exact image INSPECT, never pull. Pin RepoDigests as well as config and platform.
        images,absence,volumes=_prepare_operations(self.run_id,self.pins,self.intents)
        for op,(role,config,manifest) in zip(images,(("db",self.pins["image_config"],self.pins["image_manifest"]),
                                      ("helper",self.pins["helper_config"],self.pins["helper_manifest"]))):
            row=self._json(op)
            need(row["Id"]==config and row["Os"]=="linux" and row["Architecture"]=="amd64"
                 and type(row["RepoDigests"]) is list
                 and any(type(x) is str and x.rsplit("@",1)[-1]==manifest and "@" in x for x in row["RepoDigests"]),
                 "image pin mismatch")
            self.images[role]=canonical(row)
        # All names must be absent before any candidate mutation. A name alone is never ownership.
        for op in absence:
            self._request(op)
        for r,(create,inspect) in zip(("S","T","source"),volumes):
            row=self._json(create)
            snapshot=self._volume(r,row)
            observed=self._json(inspect)
            need(self._volume(r,observed)==snapshot,"volume create/inspect drift")
            self.volumes[r]=snapshot
    def _inspect(self,slot,row,running):
        i=self.intents[slot];helper=i["read_only"];host=row["HostConfig"];cfg=row["Config"];state=row["State"]
        need(row["Id"]==self.ids[slot] and row["Name"]=="/"+i["name"] and row["Image"]==i["image_config"]
             and cfg["Labels"]=={"cj.p026.run":i["label"],"cj.p026.lifecycle":"offline-candidate"}
             and cfg["User"]==("1000" if helper else "") and state["Running"] is running
             and type(row["Created"]) is str and row["Created"]
             and host["NetworkMode"]==("container:"+self.ids[slot[0]] if helper else "none")
             and host["Privileged"] is False and host["PublishAllPorts"] is False and not host["PortBindings"]
             and not host.get("Binds") and host["RestartPolicy"]["Name"]=="no"
             and host["SecurityOpt"]==["no-new-privileges"]
             and len(row["Mounts"])==1,"container identity/config")
        mount=row["Mounts"][0]
        need(mount["Type"]=="volume" and mount["Name"]==i["volume"]
             and mount["Destination"]==("/cj-input" if helper else "/var/lib/mysql")
             and mount["RW"] is (not helper),"container mount")
        if slot in self.created:need(row["Created"]==self.created[slot],"container generation changed")
        if running:
            need(type(state["StartedAt"]) is str and state["StartedAt"],"start generation")
            if slot in self.running:need(state["StartedAt"]==self.running[slot],"container restart drift")
        return row
    def allocate(self,slot):
        if not self._begun:self.prepare()
        need(self._begun and not self.io.closed and len(self.volumes)==3 and len(self.ids)<4
             and slot==SLOTS[len(self.ids)],"allocator sequence")
        i=self.intents[slot]
        op=_create_operation(slot,i,self.ids.get(slot[0]) if i["read_only"] else None)
        raw=self._request(op);row=json_object(raw)
        need(set(row)=={"Id","Warnings"} and hex64(row["Id"]) and row["Warnings"] in ([],None)
             and row["Id"] not in self.ids.values(),"container create receipt")
        self.ids[slot]=row["Id"]
        created,start,started=_start_operations(slot,row["Id"])
        before=self._inspect(slot,self._json(created),False)
        need(before["State"]["Status"]=="created","not pristine created")
        self.created[slot]=before["Created"]
        self._request(start)
        after=self._inspect(slot,self._json(started),True)
        self.running[slot]=after["State"]["StartedAt"]
        witness=dict(id=row["Id"],slot=slot,engine=self.g,run_id=self.run_id,
            plan_sha256=self.pins["plan_sha256"],ownership_verified=True)
        return row["Id"],witness,raw
    def connect(self,generation,deadline):
        # Existing Controller only consumes the next four GETs. Return fake peer
        # whose raw response is already validated for resource identity and start generation.
        self._alive()
        need(len(self.ids)==4 and len(self.running)==4 and self.io.pos<len(self.io.rows),"all four allocated")
        op,wire_response=self.io.rows[self.io.pos]
        slot=op.name
        need(slot in SLOTS and op==Operation(slot,"GET","/containers/"+self.ids[slot]+"/json",b"",200,"observe"),
             "collector exact op")
        # Use the same bounded parser on a separate in-memory copy, before presenting it.
        copy=_TranscriptSocket(self.g,_wire(op),wire_response);copy.sendall(_wire(op))
        self._inspect(slot,json_object(Reader(copy,deadline,self.io.clock).response(op)),True)
        copy.close()
        return self.io.connect(op,generation,deadline)
    def fixtures(self,role,probe):
        row=self._json(_op("collect-volume-"+role,"GET","/volumes/"+volume_name(self.run_id,role),200))
        need(self._volume(role,row)==self.volumes[role],"collected volume drift")
        # Images are pinned by immutable config and manifest, observed before mutation.
        return dict(volume=row,
                    db_image=json_object(self.images["db"]),helper_image=json_object(self.images["helper"]),probe=probe)
    def finish(self,transport,allocation,pair,fence):
        from targets import PhaseFence
        self._alive()
        need(type(allocation) is AllocationReceipts and allocation._pair is pair and allocation._stage==2
             and type(fence) is PhaseFence and fence.pair is pair and fence.state=="0010_ISSUED"
             and canonical(transport.lease)==self._lease and transport.g==self.g
             and allocation._ids==self.ids and transport.connector==self.connect
             and not self._finished and len(self.ids)==4 and not self.io.closed,"cleanup scope")
        allocation._bound(transport)
        self._finished=True
        # Reverse dependency order. Full IDs only, no force, no volume deletion.
        for slot in reversed(SLOTS):
            path="/containers/"+self.ids[slot]
            self._inspect(slot,self._json(_op("cleanup-check-"+slot,"GET",path+"/json",200)),True)
            self._request(_op("stop-"+slot,"POST",path+"/stop?t=10",204))
            stopped=self._inspect(slot,self._json(_op("stopped-"+slot,"GET",path+"/json",200)),False)
            need(stopped["State"]["Status"]=="exited" and stopped["State"]["StartedAt"]==self.running[slot],
                 "stop not confirmed or generation drift")
            self._request(_op("delete-"+slot,"DELETE",path+"?v=false&force=false",204))
            self._request(_op("removed-"+slot,"GET",path+"/json",404))
            self.cleanup.append(slot)
        need(self.io.pos==len(self.io.rows),"unused lifecycle transcript")
        self.io.close()
        return {"container_cleanup":"SYNTHETIC_4_OF_4","volumes":"PRESERVED_PENDING_EXCLUSIVE_OWNERSHIP",
                "runtime_authorization":"HOLD"}


def _require_hosted_mutation_acceptance():
    # Deliberate source-level stop, not a configuration switch. Replacing this
    # requires separate fixed runtime acceptance of the real exclusive writer.
    raise Hold("HOSTED MUTATION HOLD: real writer and resource atomicity not accepted")


class _HostedAllocationIO:
    """Exact launched-plan exchange. No caller supplied receipt or generated ID.

    The actual mutation gate is unconditional HOLD; existing in-memory fixture
    tests may exercise the downstream parser/receipt path with mocked peers.
    """
    def __init__(self,binding,writer,child,lease,pins):
        from mutation_recipe import HostedAllocationBinding
        from hosted_engine_scope import _HostedWriter,_lease_record,_marker_check
        need(type(writer) is _HostedWriter,"trusted launch writer required")
        try:
            record=_lease_record(lease)
            need(type(binding) is HostedAllocationBinding and type(pins) is dict
                 and binding.recipe_sha256==record.get("mutation_recipe_sha256")
                 and binding.run_id==record["run_id"] and binding.grant_hash==record["grant_hash"]
                 and binding.pins_hash==record["pins_hash"]==digest(canonical(pins))
                 and len(binding.operations)==31 and pins.get("plan_sha256")==plan_hash(PLAN),
                 "allocation binding/lease mismatch")
            _marker_check(record)
            self.binding,self.writer,self.child=binding,writer,child
            self.g,self.deadline=binding.generation,lease["deadline"]
            self.lease,self.record=canonical(lease),canonical(record)
            self.clock=time.monotonic
            self.receipts=AllocationReceipts(self.g,binding.run_id,pins)
            self._pos=0;self._ids_snapshot=canonical({});self.closed=False;self.outcome="NOT_SENT"
            writer._claim_allocation(binding,self,child,lease)
        except BaseException:
            writer.retire()
            raise

    @property
    def pos(self):
        return self._pos

    def _receipt_state_intact(self):
        return canonical(self.receipts._ids)==self._ids_snapshot

    def close(self):
        self.closed=True
        self.writer.retire()

    def exchange(self,op):
        from hosted_engine_scope import _connect_hosted_peer,_marker_check
        self.outcome="NOT_SENT"
        try:
            need(not self.closed and self.pos<len(self.binding.operations),"allocation terminal")
            cursor=self.pos
            def check():
                self.writer()
                _marker_check(json_object(self.record))
                need(not self.closed and self.pos==cursor and self.clock()<self.deadline
                     and self.binding is self.writer._allocation_binding and self._receipt_state_intact()
                     and op==resolve_operation(self.binding.operations[cursor],self.receipts._ids),
                     "allocation operation/slot drift")
            check()
            # Only GETs can actually pass the gate in this candidate.
            if op.method!="GET":
                _require_hosted_mutation_acceptance()
            wire=_wire(op)
            def request_check(actual):
                check()
                need(actual==wire,"allocation wire drift")
                if op.method!="GET":
                    _require_hosted_mutation_acceptance()
            complete=False
            with self.writer.connection(allocation=self):
                with _connect_hosted_peer(self.g,self.child,self.deadline,self.writer,
                                          request_check=request_check) as peer:
                    self.outcome="UNKNOWN_NO_RETRY"
                    peer.sendall(wire)
                    raw=Reader(peer,self.deadline,self.clock).response(op)
                    check()
                    complete=True
                check()
            need(complete and self.clock()<self.deadline,"allocation response incomplete")
            self.writer()
            # Commit IDs only after successful same-connection response and final
            # peer close. Existing receipt parser rejects alias/order/shape drift.
            if op.name in ("create-"+s for s in SLOTS):
                self.receipts.accept(op.name[len("create-"):],raw)
            self.writer()
            self._ids_snapshot=canonical(self.receipts._ids)
            self._pos+=1
            self.outcome="RESPONSE_RECEIVED_UNVERIFIED"
            return raw
        except BaseException:
            self.close()
            raise


class _HostedLifecycle(Lifecycle):
    """Reuse existing prepare/allocate validations, not a second allocator.

    No fixture controller entry or cleanup path accepts this subtype. Actual
    mutation remains denied in _HostedAllocationIO.
    """
    def __init__(self,*,binding,writer,child,lease,pins):
        io=_HostedAllocationIO(binding,writer,child,lease,pins)
        try:
            self._initialize(binding.generation,pins,binding.run_id,io)
            self._lease=canonical(lease)
            self.now=time.time
            self._alive()
        except BaseException:
            io.close()
            raise

    def prepare(self):
        try:
            super().prepare()
        except BaseException:
            self.io.close()
            raise

    def allocate(self,slot):
        try:
            identifier,_,raw=super().allocate(slot)
            need(self.io.receipts._ids==self.ids,"same-peer receipt/validated ID drift")
            if len(self.ids)==len(SLOTS):
                need(self.io.pos==len(self.io.binding.operations) and len(self.running)==len(SLOTS),
                     "allocation incomplete")
                self.io.writer._complete_allocation(self.io)
                self.io.closed=True
            # Do not publish the fixture ownership witness as live authority.
            return {"slot":slot,"id":identifier,"receipt_sha256":digest(raw),
                    "allocation_provenance":"NOT_ESTABLISHED","runtime_authorization":"HOLD"}
        except BaseException:
            self.io.close()
            raise

    def bind_lease(self,*args,**kwargs):
        raise Hold("hosted lifecycle consumes no additional lease")

    def connect(self,*args,**kwargs):
        raise Hold("hosted observation route requires separate verified handoff")

    def fixtures(self,*args,**kwargs):
        raise Hold("hosted fixture projection prohibited")

    def finish(self,*args,**kwargs):
        raise Hold("hosted cleanup not authorized")

def run_offline_engine(*,transcript,generation,pins,env,probe,**controller_inputs):
    """Wrap PR143 Controller without touching its reviewed source. Synthetic transcript
    only. Any failure preserves resources/evidence, closes transcript and never retries."""
    # Controller binds its exact consumed synthetic lease before allocating anything.
    try:
        need(type(transcript) is Transcript and not transcript.closed and transcript.pos==0,"one transcript only")
        lifecycle=Lifecycle(generation=generation,pins=pins,run_id=env["GITHUB_RUN_ID"],transcript=transcript)
        if transcript.mutation_recipe is not None:
            from mutation_recipe import MutationRecipe
            need(type(transcript.mutation_recipe) is MutationRecipe,"offline recipe type")
            transcript.mutation_recipe.check_source(controller_inputs["backend_bytes"])
        return OfflineController().run(generation=generation,pins=pins,env=env,allocator=lifecycle.allocate,
            connector=lifecycle.connect,fixtures=lambda role:lifecycle.fixtures(role,probe(role)),
            resource_lifecycle=lifecycle,**controller_inputs)
    except BaseException:
        if type(transcript) is Transcript:
            transcript.close()
        raise

def activate_live(*args,**kwargs):
    raise Hold("LIVE ENGINE HOLD: no live dispatcher or real resource authorization")
