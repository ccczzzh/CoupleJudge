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


def _collect_hosted_controller(*, generation, child, lease, pins, slots, allocation, writer):
    """Review-only handoff inside an already verified hosted launch scope.

    Reuse the existing controller PLAN and Helper collector. No receipt creation,
    allocation witness minting, synthetic phase, SQL/Exec, or resource mutation.
    The future real allocator must separately authenticate the IDs/witnesses;
    successful read-only inspection does not prove that provenance.
    """
    from authorization import PINS
    from hosted_engine_scope import _HostedWriter, _hosted_observations
    from trusted_helper import AllocationReceipts

    need(type(writer) is _HostedWriter, "trusted launch writer required")
    transport = None
    try:
        need(type(pins) is dict and set(pins) in (PINS, PINS | {"mutation_recipe_sha256"})
             and digest(canonical(pins)) == lease["pins_hash"]
             and pins["workflow_sha"] == lease["workflow_sha"]
             and pins["execution_sha"] == lease["execution_sha"]
             and pins["stage"] == lease["stage"]
             and pins["plan_sha256"] == lease["plan_sha256"] == plan_hash(PLAN)
             and pins.get("mutation_recipe_sha256") == lease.get("mutation_recipe_sha256"),
             "controller grant scope or plan drift")
        sealed_pins = canonical(pins)
        sealed_lease = canonical(lease)
        need(type(allocation) is AllocationReceipts and not allocation._closed
             and allocation._transport is None and allocation._pair is None and allocation._stage == 0
             and allocation.generation == generation and allocation.run_id == lease["run_id"]
             and allocation._pins_hash == lease["pins_hash"]
             and tuple(allocation._ids) == SLOTS, "collector allocation scope")
        need(type(slots) is IdentitySlots and slots.generation == generation
             and slots.run_id == lease["run_id"] and slots.plan_sha256 == lease["plan_sha256"]
             and all(slots.resolve(op).path == f"/containers/{allocation._ids[op.name]}/json"
                     for op in PLAN), "collector slot ownership binding unavailable")

        writer()
        transport = _hosted_observations(generation, child, lease, PLAN, slots, writer)
        rows = allocation.collect(transport)
        allocation._bound(transport)
        writer()
        need(canonical(pins) == sealed_pins and canonical(lease) == sealed_lease
             and canonical(rows) == allocation._rows, "controller evidence drift")
        # Intentionally close before returning: no phase proof, fixture projection,
        # LocalPhase, synthetic receipt or second controller can use this handoff.
        transport.closed = True
        return {"kind":"HOSTED_READ_ONLY_INSPECT_ONLY",
                "run_id":lease["run_id"], "observation_sha256":digest(canonical(rows)),
                "allocation_provenance":"NOT_ESTABLISHED",
                "phase":"NOT_EXECUTED", "runtime_authorization":"HOLD"}
    except BaseException:
        if transport is not None:
            transport.closed = True
        writer.retire()
        raise

def activate_live(*args, **kwargs):
    raise Hold("OFFLINE ONLY: no trusted live collector, process channel, CLI or runtime authorization")
