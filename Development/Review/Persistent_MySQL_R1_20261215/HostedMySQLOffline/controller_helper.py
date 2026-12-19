"""Review-only controller/helper composition. No live connector, SQL, CLI or dispatch.
Injected observations and receipts are synthetic, including the in-process channel;
this module cannot establish OS/process isolation or confer runtime authorization.
"""
from dataclasses import asdict
from threading import Lock
import secrets
import tempfile
from pathlib import Path
from authorization import authorize, consume_verified, canonical, digest, hex64, json_object, need, Hold
from transport import BoundTransport, IdentitySlots, Operation, plan_hash
from targets import project_engine_target, verify_pair, PhaseFence, make_proof, verify_proof

SLOTS = ("S", "S_HELPER", "T", "T_HELPER")
PLAN = tuple(Operation(s, "GET", f"/containers/@{s}@/json", b"", 200, "observe") for s in SLOTS)
REV9 = "0009_g01_unlink_lifecycle"
REV10 = "0010_g02_account_closure"  # PR105 fixed blob 7f00a1c7126afc18392075575efdff14cd8fd43a
def _alive(lease, now, clock):
    need(lease["issued"] <= now() < lease["expires"] and clock() < lease["deadline"], "expired offline lease")

class _Helper:
    """One delivery over a controller-private in-process seam, not an OS trust boundary."""
    def __init__(self, target, lease, source_sha, backend_sha, phase, now, clock, key):
        self.target, self.lease, self.source_sha = target, lease, source_sha
        self.backend_sha, self.phase, self.now, self.clock = backend_sha, phase, now, clock
        need(type(key) is bytes and len(key) == 32, "helper channel key")
        self._key = key
        self._used = False

    def accept(self, raw, receipt_factory, transport, expected_revision):
        need(not self._used, "helper already used")
        self._used = True
        try:
            _alive(self.lease, self.now, self.clock)
            p = verify_proof(raw, self._key, target=self.target, lease=self.lease,
                             source_sha=self.source_sha, backend_sha256=self.backend_sha,
                             phase=self.phase, namespace=self.target.namespace, now=self.now())
            # No phase fixture is evaluated until receipt of an authentic scoped proof.
            receipt = receipt_factory(self.target, self.phase, digest(raw))
            need(type(receipt) is dict and set(receipt) == {"proof_sha256", "before", "after", "exec_id", "stdout", "stderr", "inspect"}, "helper receipt shape")
            need(receipt["proof_sha256"] == digest(raw), "stale or substituted proof receipt")
            before, after = receipt["before"], receipt["after"]
            for row in (before, after):
                need(type(row) is dict and set(row) == {"container_id", "helper_id", "namespace", "server_uuid", "session", "revision"}, "session evidence shape")
                need(row["container_id"] == self.target.container_id and row["helper_id"] == self.target.helper_id
                     and row["namespace"] == self.target.namespace and row["server_uuid"] == self.target.server_uuid
                     and hex64(row["session"]), "session/target drift")
            need(before["session"] == after["session"], "session replaced")
            need(before["revision"] == (None if self.phase == "0009" else REV9)
                 and after["revision"] == expected_revision, "CLI revision mismatch")
            transport._finish_exec(receipt["exec_id"], receipt["stdout"], receipt["stderr"], receipt["inspect"])
            _alive(self.lease, self.now, self.clock)
            return digest(canonical([p, before, after, receipt["exec_id"]]))
        finally:
            self._key = None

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
             now, clock):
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
        record = authorize(grant_bytes, env, observed_pins=pins, review_pr=review_pr, api=api,
                           now=now(), monotonic_ns=int(clock()*1e9))
        with tempfile.TemporaryDirectory(prefix="cj-p026-offline-") as root:
            lease = consume_verified(record, Path(root), now=now(), monotonic_ns=int(clock()*1e9))
            slots = IdentitySlots(generation, lease["run_id"], lease["plan_sha256"])
            # The allocator's identity evidence is a fixture, not a real resource creation receipt.
            for slot in SLOTS:
                identifier, witness = allocator(slot)
                slots.bind(slot, identifier, witness)
            transport = BoundTransport(generation, PLAN, lease, connector, clock, slots)
            rows = {}
            for slot in SLOTS:
                rows[slot] = json_object(transport.step(slot))
                need(rows[slot]["Id"] == slots.resolve(PLAN[SLOTS.index(slot)]).path.split("/")[2],
                     "inspect returned different identity")
            targets, observations = [], []
            for role in ("S", "T"):
                inp = fixtures(role)
                need(type(inp) is dict and set(inp) == {"volume", "db_image", "helper_image", "probe"}, "collector fixture shape")
                t, obs = project_engine_target(role=role, run_id=lease["run_id"],
                    daemon_generation=digest(canonical(asdict(generation))), db=rows[role],
                    helper=rows[role+"_HELPER"], **inp)
                targets.append(t)
                observations.append(obs)
            s,t = targets
            pair = verify_pair(s,t,*observations,pins,lease["run_id"])
            fence = PhaseFence(pair)
            def phase(target, rev, expected):
                _alive(lease, now, clock)
                key = secrets.token_bytes(32)  # ephemeral simulation channel key, no GitHub Secret
                helper = _Helper(target, lease, pins["source_sha"], backend_sha256, rev, now, clock, key)
                proof = make_proof(pair, target, lease, pins["source_sha"], backend_sha256,
                                   rev, now=now(), key=key, fence=fence)
                return helper.accept(proof, phase_receipt, transport, expected)
            s_receipt = phase(s, "0009", REV9)
            _alive(lease, now, clock)
            # Issuing a proof is not completion: restore is unreachable until source receipt passes.
            fence.confirm_restore(restore_receipt(s,t))
            t_receipt = phase(t,"0010",REV10)
            transport.closed = True
            return {"result":"OFFLINE_SYNTHETIC_SEQUENCE_ONLY", "source_receipt":s_receipt,
                    "restore_evidence":fence.evidence_hash, "target_receipt":t_receipt,
                    "runtime_authorization":"HOLD"}
    except BaseException:
        if transport is not None:
            transport.closed = True
        raise

def activate_live(*args, **kwargs):
    raise Hold("OFFLINE ONLY: no trusted live collector, process channel, CLI or runtime authorization")
