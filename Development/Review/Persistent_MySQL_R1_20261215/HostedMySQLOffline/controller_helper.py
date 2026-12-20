"""Review-only controller/helper composition. No live connector, SQL, CLI or dispatch.
Injected observations and receipts are synthetic; the local child IPC is real.
This module cannot establish production isolation or confer runtime authorization.
"""
from threading import Lock
import secrets
import tempfile
from pathlib import Path
from authorization import authorize, consume_verified, canonical, digest, need, Hold
from transport import BoundTransport, IdentitySlots, Operation, plan_hash
from targets import PhaseFence, make_proof

SLOTS = ("S", "S_HELPER", "T", "T_HELPER")
PLAN = tuple(Operation(s, "GET", f"/containers/@{s}@/json", b"", 200, "observe") for s in SLOTS)
REV9 = "0009_g01_unlink_lifecycle"
REV10 = "0010_g02_account_closure"  # PR105 fixed blob 7f00a1c7126afc18392075575efdff14cd8fd43a
def _alive(lease, now, clock):
    need(lease["issued"] <= now() < lease["expires"] and clock() < lease["deadline"], "expired offline lease")

class OfflineController:
    """Single-use controller instance; no cross-instance/cross-VM replay claim."""
    def __init__(self):
        self._started = False
        self._lock = Lock()

    def run(self, **inputs):
        with self._lock:
            need(not self._started, "offline controller terminal; no retry")
            self._started = True
        return _simulate(**inputs)

def _simulate(*, grant_bytes, env, pins, api, review_pr, generation, allocator, connector,
             fixtures, phase_receipt, restore_receipt, backend_bytes, backend_sha256,
             now, clock, resource_lifecycle=None):
    """Single-use OFFLINE integration. All dependencies are synthetic seams.
    No commands sent other than fixed read-only inspect via injected fake connector.
    No real Grant: exclusive consume is restricted to an internally allocated temp root.
    The caller must NOT supply live adapters; activation remains unconditionally HOLD.
    """
    transport = None
    try:
        need(type(backend_bytes) is bytes and digest(backend_bytes) == backend_sha256,
             "backend fixture identity")
        need(pins["plan_sha256"] == plan_hash(PLAN), "fixed observation plan")
        need(("mutation_recipe_sha256" in pins)==(resource_lifecycle is not None and
             getattr(resource_lifecycle.io,"mutation_recipe",None) is not None),"mutation contract route mismatch")
        record = authorize(grant_bytes, env, observed_pins=pins, review_pr=review_pr, api=api,
                           now=now(), monotonic_ns=int(clock()*1e9))
        with tempfile.TemporaryDirectory(prefix="cj-p026-offline-") as root:
            lease = consume_verified(record, Path(root), now=now(), monotonic_ns=int(clock()*1e9))
            if resource_lifecycle is not None:
                from engine_lifecycle import Lifecycle
                need(type(resource_lifecycle) is Lifecycle and allocator==resource_lifecycle.allocate
                     and connector==resource_lifecycle.connect,"offline lifecycle identity")
                resource_lifecycle.bind_lease(lease,now,clock)
            from trusted_helper import AllocationReceipts, LocalPhase
            slots = IdentitySlots(generation, lease["run_id"], lease["plan_sha256"])
            allocation = AllocationReceipts(generation, lease["run_id"], pins)
            for slot in SLOTS:
                identifier, witness, raw = allocator(slot)
                allocation.accept(slot, raw)
                slots.bind(slot, identifier, witness)
            transport = BoundTransport(generation, PLAN, lease, connector, clock, slots)
            allocation.collect(transport)
            pair = allocation.project_pair(transport, fixtures, pins)
            s,t = pair.source,pair.restore
            fence = PhaseFence(pair)
            def phase(target, rev):
                _alive(lease, now, clock)
                key = secrets.token_bytes(32)  # local fixture channel, no GitHub Secret
                proof = make_proof(pair, target, lease, pins["source_sha"], backend_sha256,
                                   rev, now=now(), key=key, fence=fence)
                receipt = LocalPhase().run(transport=transport, allocation=allocation, pair=pair,
                    fence=fence, proof=proof, key=key, target=target, lease=lease,
                    source_sha=pins["source_sha"], backend_sha256=backend_sha256,
                    phase=rev, now=now, receipt_factory=phase_receipt)
                return digest(canonical(receipt))
            s_receipt = phase(s, "0009")
            _alive(lease, now, clock)
            # Issuing a proof is not completion: restore is unreachable until source receipt passes.
            fence.confirm_restore(restore_receipt(s,t))
            t_receipt = phase(t,"0010")
            cleaned = resource_lifecycle.finish(transport,allocation,pair,fence) if resource_lifecycle is not None else {}
            transport.closed = True
            return {**cleaned,"result":"OFFLINE_SYNTHETIC_SEQUENCE_ONLY", "source_receipt":s_receipt,
                    "restore_evidence":fence.evidence_hash, "target_receipt":t_receipt,
                    "runtime_authorization":"HOLD"}
    except BaseException:
        if transport is not None:
            transport.closed = True
        raise

def activate_live(*args, **kwargs):
    raise Hold("OFFLINE ONLY: no trusted live collector, process channel, CLI or runtime authorization")
