"""P1B-2 independent-process lease coordinator for TEMP integration tests ONLY.

This is NOT production OS process attestation. Python BaseManager uses an
authenticated local IPC channel and pickled RPC requests: DO NOT expose it
to untrusted peers or deploy it. The caller-reported PID is checked against
a trusted TEST supervisor's expected identity, not a kernel peer credential.

Every coordinator process operates ONLY on a freshly generated
BTWN_P1B2_* OS TEMP root. Existing state on restart yields LOCKOUT.
There is no "GO" or migration capability.
"""
from __future__ import annotations
import hmac
import json
from multiprocessing.managers import BaseManager
import os
from pathlib import Path
import secrets
import stat
from tempfile import gettempdir
from threading import RLock

class Refused(RuntimeError): pass

def _root(path):
    raw=Path(os.path.abspath(str(path)))
    try:
        info=raw.lstat()
        resolved=raw.resolve(strict=True)
        temp=Path(gettempdir()).resolve(strict=True)
    except (OSError,ValueError) as e:
        raise Refused("LAB_ROOT_MISSING") from e
    if (temp not in resolved.parents or not raw.name.startswith("BTWN_P1B2_")
        or raw.is_symlink() or not stat.S_ISDIR(info.st_mode)):
        raise Refused("LAB_TEMP_ONLY_REQUIRED")
    return raw

class _Broker:
    def __init__(self, root, registry):
        self.root=_root(root)
        if type(registry) is not dict or not registry:
            raise Refused("EXPECTED_WORKERS_REQUIRED")
        for owner,(pid,secret) in registry.items():
            if (type(owner) is not str or len(owner)<3
                or type(pid) is not int or pid<1
                or type(secret) is not str or len(secret)<32):
                raise Refused("INVALID_SUPERVISOR_REGISTRY")
        self.mu=RLock()
        self.registry=dict(registry)
        self.path=self.root/"broker.json"
        self.epoch=secrets.token_hex(24)
        self.workers={}
        self.leases={}
        self.checkouts={}
        self.unknown=set()
        self.mode="OPEN"
        self.started_recovered=False
        if self.path.exists():
            try:
                old=json.loads(self.path.read_text(encoding="utf-8"))
                if old.get("mode") not in ("OPEN","FENCED","LOCKOUT"):
                    raise Refused("CORRUPTED_PERSISTENT_STATE")
            except (ValueError,OSError) as e:
                raise Refused("CORRUPTED_PERSISTENT_STATE") from e
            self.mode="LOCKOUT"
            self.started_recovered=True
        self._persist()

    def _persist(self):
        doc={
            "epoch":self.epoch,"mode":self.mode,
            "expected":sorted(self.registry),
            "workers":sorted(self.workers),
            "active_leases":len(self.leases),
            "checkedout":len(self.checkouts),
            "unknown":sorted(self.unknown),
            "recovered_into_lockout":self.started_recovered,
            "kernel_peer_os_identity_attested":False,
            "production_approved":False,
            "release_enabled":False,
            "migration_authorized":False,
        }
        draft=self.root/(".p1b2-"+secrets.token_hex(8)+".tmp")
        try:
            with draft.open("x",encoding="utf-8") as file:
                json.dump(doc,file,sort_keys=True)
                file.write("\n")
                file.flush()
                os.fsync(file.fileno())
            os.replace(draft,self.path)
        finally:
            draft.unlink(missing_ok=True)

    def _auth(self,owner,pid,token):
        record=self.registry.get(owner)
        if (record is None or type(pid) is not int or
            pid != record[0] or type(token) is not str or
            not hmac.compare_digest(record[1],token)):
            if owner not in self.registry:
                self.unknown.add(str(owner)[:128])
                self._persist()
            raise Refused("UNTRUSTED_OR_UNKNOWN_OWNER")

    def register(self,owner,pid,token):
        with self.mu:
            self._auth(owner,pid,token)
            if self.mode!="OPEN":raise Refused("REGISTRATION_FENCED")
            if owner in self.workers:raise Refused("DUPLICATE_OWNER")
            self.workers[owner]={"pid":pid,"ack":False}
            self._persist()
            return {"owner":owner,"epoch":self.epoch}

    def acquire(self,owner,pid,token,role):
        with self.mu:
            self._auth(owner,pid,token)
            if role not in ("api","auth","background"):
                raise Refused("ROLE_DENIED")
            if self.mode!="OPEN" or owner not in self.workers:
                raise Refused("ADMISSION_FENCED_OR_UNREGISTERED")
            lease=secrets.token_hex(24)
            self.leases[lease]={"owner":owner,"pid":pid,"role":role,
                                "epoch":self.epoch}
            self._persist()
            return {"role":role,"worker_pid":pid,"worker_epoch":self.epoch,
                    "lease_id":lease}

    def _lease(self,owner,pid,token,grant):
        self._auth(owner,pid,token)
        if (type(grant) is not dict or
            type(grant.get("lease_id")) is not str):
            raise Refused("INVALID_LEASE")
        lease=self.leases.get(grant["lease_id"])
        if (lease is None or lease["owner"]!=owner or lease["pid"]!=pid
            or lease["epoch"]!=self.epoch or
            grant.get("worker_epoch")!=self.epoch or
            grant.get("role")!=lease["role"] or
            grant.get("worker_pid")!=pid):
            raise Refused("STALE_FORGED_OR_FOREIGN_LEASE")
        if self.mode not in ("OPEN","FENCED"):
            raise Refused("LEASE_LOCKED")
        return grant["lease_id"]

    def verify(self,owner,pid,token,grant):
        with self.mu:
            self._lease(owner,pid,token,grant)
            return True

    def checkout(self,owner,pid,token,grant,record_id):
        with self.mu:
            lease_id=self._lease(owner,pid,token,grant)
            if type(record_id) is not str or len(record_id)<16:
                raise Refused("INVALID_CONNECTION_RECORD")
            if record_id in self.checkouts:
                raise Refused("CONNECTION_ALREADY_CHECKED_OUT")
            self.checkouts[record_id]=lease_id
            self._persist()
            return True

    def checkin(self,owner,pid,token,grant,record_id):
        with self.mu:
            lease_id=self._lease(owner,pid,token,grant)
            if self.checkouts.get(record_id)!=lease_id:
                raise Refused("CROSS_OWNER_CONNECTION_RELEASE")
            del self.checkouts[record_id]
            self._persist()
            return True

    def release(self,owner,pid,token,grant):
        with self.mu:
            lease_id=self._lease(owner,pid,token,grant)
            if lease_id in self.checkouts.values():
                raise Refused("HELD_DBAPI_CONNECTION_BLOCKS_RELEASE")
            del self.leases[lease_id]
            self._persist()
            return True

    def fence(self):
        with self.mu:
            if self.mode!="OPEN":raise Refused("ALREADY_FENCED")
            if self.unknown or set(self.registry)!=set(self.workers):
                raise Refused("UNKNOWN_OR_MISSING_WORKERS")
            self.mode="FENCED"
            self._persist()
            return True

    def ack(self,owner,pid,token):
        with self.mu:
            self._auth(owner,pid,token)
            if self.mode!="FENCED" or owner not in self.workers:
                raise Refused("ACK_REQUIRES_FENCED_OWNER")
            if (any(x["owner"]==owner for x in self.leases.values())
                or any(self.leases.get(v,{}).get("owner")==owner
                       for v in self.checkouts.values())):
                raise Refused("OWNER_STILL_HOLDS_LEASE")
            self.workers[owner]["ack"]=True
            if all(x["ack"] for x in self.workers.values()):
                self.mode="LOCKOUT"
            self._persist()
            return self.mode

    def snapshot(self):
        with self.mu:
            return {"mode":self.mode,"epoch":self.epoch,
                    "expected":sorted(self.registry),
                    "registered":sorted(self.workers),
                    "leases":len(self.leases),
                    "checkedout":len(self.checkouts),
                    "unknown":sorted(self.unknown),
                    "recovered_into_lockout":self.started_recovered,
                    "production_approved":False,
                    "kernel_peer_os_identity_attested":False,
                    "release_enabled":False,
                    "migration_authorized":False}

class LabManager(BaseManager):
    pass

LabManager.register("Broker",_Broker)

class LabClient:
    """Per-worker adapter to patched P1B-1 private hooks in test subprocesses."""
    def __init__(self,proxy,owner,pid,token):
        self.proxy=proxy;self.owner=owner;self.pid=pid;self.token=token
    def acquire(self,role):
        from app.maintenance_admission import AdmissionGrant
        try:
            info=self.proxy.acquire(self.owner,self.pid,self.token,role)
            return AdmissionGrant(**info)
        except Exception as e:
            from app.maintenance_admission import _unavailable
            raise _unavailable() from e
    def _data(self,grant):
        return {"role":grant.role,"worker_pid":grant.worker_pid,
                "worker_epoch":grant.worker_epoch,"lease_id":grant.lease_id}
    def verify(self,grant):
        from app.maintenance_admission import _unavailable
        try:
            if self.proxy.verify(self.owner,self.pid,self.token,self._data(grant)):
                return None
        except Exception as e:
            raise _unavailable() from e
        raise _unavailable()
    def checkout(self,grant,record_id):
        from app.maintenance_admission import _unavailable
        try:return self.proxy.checkout(self.owner,self.pid,self.token,
                                       self._data(grant),record_id)
        except Exception as e:raise _unavailable() from e
    def checkin(self,grant,record_id):
        from app.maintenance_admission import _unavailable
        try:return self.proxy.checkin(self.owner,self.pid,self.token,
                                      self._data(grant),record_id)
        except Exception as e:raise _unavailable() from e
    def release(self,grant):
        from app.maintenance_admission import _unavailable
        try:return self.proxy.release(self.owner,self.pid,self.token,
                                      self._data(grant))
        except Exception as e:raise _unavailable() from e
