"""R17 candidate ownership topology for inert SQLAlchemy only.

NO production OS provenance, DB or migration. File state is TEMP-only.
A worker restart is never silently reauthorised.
"""
from __future__ import annotations
from contextlib import contextmanager
from contextvars import ContextVar
import json
import os
from pathlib import Path
import secrets
import tempfile
from threading import RLock
from sqlalchemy import event
from inert_driver import METER, engine as inert_engine

_ACTIVE=ContextVar("r17_active_synthetic_lease",default=None)
ROLES=frozenset(("api","auth","background","backup","cli"))
class Refused(RuntimeError):pass

class Topology:
    def __init__(self, root: Path, expected: tuple[str,...], create: bool=True):
        self.root=Path(root)
        temp=Path(tempfile.gettempdir()).resolve()
        try: resolved=self.root.resolve(strict=True)
        except OSError as exc: raise Refused("ROOT_NOT_PRESENT") from exc
        if (self.root.is_symlink() or temp not in resolved.parents
                or not resolved.name.startswith("BTWN_R17_")):
            raise Refused("TEMP_ONLY_ROOT_REQUIRED")
        if not expected or len(set(expected))!=len(expected):
            raise Refused("INVALID_ROSTER")
        for who in expected:
            role,sep,instance=who.partition(":")
            if (not sep or role not in ROLES or not instance
                or not instance.isascii() or len(instance)>32
                or any(not(c.isalnum() or c in "_-") for c in instance)):
                raise Refused("INVALID_OWNER")
        self.expected=frozenset(expected)
        self.statefile=resolved/"topology.json"
        self.mu=RLock()
        self.mode="RUNNING" if create else "LOCKOUT"
        self.epoch=secrets.token_hex(16)
        self.owners={}
        self.unknown=set()
        self.leases={}
        self.checkedout={}
        self.engines=[]
        if create:
            if self.statefile.exists():raise Refused("STATE_ALREADY_EXISTS")
            self._persist()
        else:
            try:s=json.loads(self.statefile.read_text(encoding="utf-8"))
            except (OSError,ValueError) as exc:raise Refused("UNKNOWN_PREEXISTING_STATE") from exc
            if (s.get("mode") not in ("RUNNING","FENCED","LOCKOUT")
                or s.get("real_os_attested") is not False
                or s.get("production_owner_verified") is not False
                or s.get("release_authorized") is not False):
                raise Refused("INVALID_SAVED_STATE")
            # Existing LIVE leases and connection handles cannot be reconstructed.
            # Always refuse new admissions after restart, including if old state was RUNNING.
            self.mode="LOCKOUT"
            self.epoch=s.get("epoch","uncertain")
            self._persist()

    def _persist(self):
        content={"mode":self.mode,"epoch":self.epoch,
                 "expected":sorted(self.expected),
                 "registered":sorted(self.owners),
                 "unknown":sorted(self.unknown),
                 "active_leases":len(self.leases),
                 "checkedout":len(self.checkedout),
                 "real_os_attested":False,
                 "production_owner_verified":False,
                 "release_authorized":False}
        dst=self.statefile
        path=self.root/(".r17-state-"+secrets.token_hex(8)+".tmp")
        try:
            with path.open("x",encoding="utf-8") as f:
                json.dump(content,f,sort_keys=True)
                f.write("\n");f.flush();os.fsync(f.fileno())
            os.replace(path,dst)
        finally:path.unlink(missing_ok=True)

    def register(self,who):
        with self.mu:
            if who not in self.expected:
                self.unknown.add(str(who))
                self._persist()
                raise Refused("UNKNOWN_WRITER_RECORDED")
            if self.mode!="RUNNING":raise Refused("REGISTRATION_LOCKED")
            if who in self.owners:raise Refused("DUPLICATE_WRITER")
            self.owners[who]={"pid":os.getpid(),"ack":False}
            self._persist()

    @contextmanager
    def scope(self,who):
        with self.mu:
            if self.mode!="RUNNING":raise Refused("NEW_LEASE_FENCED")
            if who not in self.owners:raise Refused("WRITER_NOT_REGISTERED")
            if self.owners[who]["pid"]!=os.getpid():raise Refused("PID_NOT_CURRENT")
            ticket=secrets.token_hex(16)
            self.leases[ticket]=who
            self._persist()
        cv=_ACTIVE.set((id(self),ticket,who))
        try:yield ticket
        finally:_ACTIVE.reset(cv)

    def _active_owner(self):
        ctx=_ACTIVE.get()
        if (ctx is None or ctx[0]!=id(self) or ctx[1] not in self.leases
                or self.leases[ctx[1]]!=ctx[2] or self.mode!="RUNNING"):
            # Existing scope is permitted to complete during FENCE, see checkout:
            if (ctx and ctx[0]==id(self) and ctx[1] in self.leases
                    and self.leases[ctx[1]]==ctx[2] and self.mode=="FENCED"):
                return ctx[1],ctx[2]
            raise Refused("UNLEASED_DBAPI_CHECKOUT_DENIED")
        return ctx[1],ctx[2]

    def bind_engine(self):
        with self.mu:
            ticket,who=self._active_owner()
            if self.mode!="RUNNING":raise Refused("NEW_ENGINE_AFTER_FENCE")
            e=inert_engine()
            @event.listens_for(e.pool,"checkout")
            def checkout(dbapi_conn, record, proxy):
                with self.mu:
                    current,owner=self._active_owner()
                    if owner not in self.owners or current not in self.leases:
                        raise Refused("ENGINE_OWNER_OR_LEASE_MISMATCH")
                    self.checkedout[id(record)]=(who,current)
                    self._persist()
            @event.listens_for(e.pool,"checkin")
            def checkin(dbapi_conn,record):
                with self.mu:
                    self.checkedout.pop(id(record),None)
                    self._persist()
            self.engines.append((who,e))
            return e

    def finish(self,ticket):
        with self.mu:
            if ticket not in self.leases:raise Refused("UNKNOWN_LEASE")
            if any(v[1]==ticket for v in self.checkedout.values()):
                raise Refused("CHECKEDOUT_CONNECTION_BLOCKS_FINISH")
            del self.leases[ticket]
            self._persist()

    def fence(self):
        with self.mu:
            if self.mode!="RUNNING":raise Refused("ALREADY_FENCED")
            if self.unknown or set(self.owners)!=self.expected:
                raise Refused("UNKNOWN_OR_MISSING_WRITER")
            self.mode="FENCED"
            self._persist()

    def ack(self,who):
        with self.mu:
            if self.mode!="FENCED":raise Refused("FENCE_REQUIRED")
            if who not in self.owners:raise Refused("UNKNOWN_ACK_OWNER")
            if any(v==who for v in self.leases.values()) or any(
                v[0]==who for v in self.checkedout.values()):
                raise Refused("OWNER_STILL_ACTIVE")
            self.owners[who]["ack"]=True
            self._persist()

    def drain(self):
        with self.mu:
            if self.mode!="FENCED":raise Refused("FENCE_REQUIRED")
            if (set(self.owners)!=self.expected
                or self.unknown or self.leases or self.checkedout
                or not all(v["ack"] for v in self.owners.values())
                or any(e.pool.checkedout()>0 for _,e in self.engines)
                or METER.snapshot()["cursors"]):
                raise Refused("UNCERTAIN_WRITER_OR_CONNECTION")
            for _,e in self.engines:e.dispose(close=True)
            if METER.snapshot()["active"]:
                raise Refused("UNREGISTERED_RAW_DBAPI_HANDLE")
            self.mode="LOCKOUT"
            self._persist()

    def snapshot(self):
        with self.mu:
            return {"mode":self.mode,"owners":sorted(self.owners),
                    "registered_engines":len(self.engines),
                    "checkedout":len(self.checkedout),"active_leases":len(self.leases),
                    "unknown":sorted(self.unknown),"dbapi":METER.snapshot(),
                    "real_os_attested":False,"production_owner_verified":False,
                    "release_authorized":False}
