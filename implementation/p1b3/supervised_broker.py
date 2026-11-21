"""P1B-3 TEMP-only OS-generation checks + physical pooled-connection ledger.

Even on Windows/Linux where we read the target PID's creation generation
directly from the OS, an untrusted RPC caller could still *claim* that PID.
The supervisor secret and pickle-based BaseManager transport are NOT kernel
peer-credentials. This design must NOT be deployed as an OS-authenticated
production broker or used to close a production safety gate.

Extends the tested P1B-2 TEMP-only broker; unknown/dead workers leave
conservative LOCKOUT and all lease/handle evidence intact. No recovery API.
"""
from __future__ import annotations

from multiprocessing.managers import BaseManager
import secrets
from threading import RLock
from lab_coordinator import _Broker, Refused, LabClient
from os_generation import capture, must_match, IdentityRefused


class SupervisedBroker(_Broker):
    def __init__(self, root, registry):
        # Capture OS creation times at the coordinator process, not from
        # self-reported child data. If any are inaccessible, refuse startup.
        if type(registry) is not dict or not registry:
            raise Refused("EXPECTED_WORKERS_REQUIRED")
        try:
            generations = {owner: capture(pid) for owner, (pid, _) in registry.items()}
        except (IdentityRefused, TypeError, ValueError) as exc:
            raise Refused("OS_GENERATION_PRECHECK_FAILED") from exc
        self.generations = generations
        self.physical = {}
        self.dead_workers = set()
        super().__init__(root, registry)

    def _persist(self):
        super()._persist()
        # The inherited schema remains NO-GO. Physical handles are only
        # evidence counters here; there is no automatic reconciliation.
        if hasattr(self, "physical"):
            import json, os
            from pathlib import Path
            draft = self.root / (".p1b3-" + secrets.token_hex(8) + ".tmp")
            try:
                current = json.loads(self.path.read_text(encoding="utf-8"))
                current["physical_open"] = len(self.physical)
                current["lost_os_generation"] = sorted(self.dead_workers)
                current["os_generation_observed"] = len(self.generations)
                current["production_approved"] = False
                with draft.open("x", encoding="utf-8") as stream:
                    json.dump(current, stream, sort_keys=True)
                    stream.write("\n")
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(draft, self.path)
            finally:
                draft.unlink(missing_ok=True)

    def _observe_os(self):
        for owner, identity in self.generations.items():
            try:
                must_match(identity)
            except IdentityRefused:
                if owner not in self.dead_workers:
                    self.dead_workers.add(owner)
                    # Never discard a crashed worker's outstanding leases,
                    # checked-out records, or physical connections.
                    self.mode = "LOCKOUT"
                    self._persist()
        if self.dead_workers:
            raise Refused("OS_GENERATION_LOST_LOCKOUT")

    def _auth(self, owner, pid, token):
        super()._auth(owner, pid, token)
        self._observe_os()

    def fence(self):
        with self.mu:
            self._observe_os()
            return super().fence()

    def physical_open(self, owner, pid, token, grant, record_id):
        with self.mu:
            self._lease(owner, pid, token, grant)
            if (type(record_id) is not str or len(record_id) < 16
                or record_id in self.physical):
                raise Refused("PHYSICAL_ID_INVALID_OR_DUPLICATE")
            proof = secrets.token_hex(24)
            self.physical[record_id] = {"owner": owner, "proof": proof}
            self._persist()
            return proof

    def physical_close(self, owner, pid, token, record_id, proof):
        with self.mu:
            self._auth(owner, pid, token)
            original = self.physical.get(record_id)
            if (original is None or original["owner"] != owner or
                type(proof) is not str or
                not secrets.compare_digest(original["proof"], proof)):
                raise Refused("FOREIGN_OR_FORGED_PHYSICAL_CLOSE")
            if record_id in self.checkouts:
                raise Refused("PHYSICAL_CLOSE_WITH_ACTIVE_CHECKOUT")
            del self.physical[record_id]
            self._persist()
            return True

    def ack(self, owner, pid, token):
        with self.mu:
            self._auth(owner, pid, token)
            if any(obj["owner"] == owner for obj in self.physical.values()):
                raise Refused("IDLE_POOL_CONNECTION_BLOCKS_ACK")
            return super().ack(owner, pid, token)

    def snapshot(self):
        with self.mu:
            # Observation is conservative: report persistent lockout on a lost
            # worker, but still return evidence without claiming safe drainage.
            try:
                self._observe_os()
            except Refused as exc:
                if str(exc) != "OS_GENERATION_LOST_LOCKOUT":
                    raise
            result = super().snapshot()
            result.update({
                "physical_open": len(self.physical),
                "os_generation_observed": len(self.generations),
                "lost_os_generation": sorted(self.dead_workers),
                "kernel_target_process_generation_checked": True,
                "kernel_peer_os_identity_attested": False,
                "production_approved": False,
            })
            return result


class SupervisedManager(BaseManager):
    pass


SupervisedManager.register("Broker", SupervisedBroker)


class SupervisedClient(LabClient):
    """TEMP injection hooks consumed by *actual* SQLAlchemy pool events."""

    def physical_open(self, grant, record_id):
        from app.maintenance_admission import _unavailable
        try:
            return self.proxy.physical_open(
                self.owner, self.pid, self.token, self._data(grant), record_id)
        except Exception as exc:
            raise _unavailable() from exc

    def physical_close(self, record_id, proof):
        from app.maintenance_admission import _unavailable
        try:
            return self.proxy.physical_close(
                self.owner, self.pid, self.token, record_id, proof)
        except Exception as exc:
            raise _unavailable() from exc
