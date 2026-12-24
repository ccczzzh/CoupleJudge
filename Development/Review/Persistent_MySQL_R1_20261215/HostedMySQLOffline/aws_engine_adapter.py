"""Non-activating AWS pair observation-plan adapter.

The reviewed Hosted four-slot Controller/Helper expects one daemon and a real
numeric GitHub Run lease. A dual-account AWS pair must NOT pass a fabricated
Run, consumed marker, or cross-host socket to it. This adapter reuses the fixed
GET templates, existing Engine generation shape, and Helper phase/query
identity for two disjoint host-specific plans. No dispatcher is provided.
"""
from dataclasses import asdict, dataclass, field

from authorization import Hold, canonical, digest, need
from aws_authorization import AwsCandidateBinding, evaluate_candidate
from controller_helper import PLAN, SLOTS, REV9, REV10
from source_staging import MAX_SOURCE_BYTES
from transport import Generation, Operation, _generation_shape, _permitted_template, plan_hash
from trusted_helper import SESSION_QUERY, REVISION_QUERY


def host_operations(role):
    """Project only the exact existing immutable read-only inspection templates."""
    expected = {"source": ("S", "S_HELPER"), "recovery": ("T", "T_HELPER")}
    need(type(role) is str and role in expected, "AWS host role")
    names = expected[role]
    need(tuple(op.name for op in PLAN) == tuple(SLOTS) == ("S","S_HELPER","T","T_HELPER"),
         "existing Controller/Helper observation order drift")
    ops = tuple(op for op in PLAN if op.name in names)
    need(tuple(op.name for op in ops) == names and all(_permitted_template(op) for op in ops),
         "AWS host observation template drift")
    return ops


@dataclass(frozen=True)
class HostObservationPlan:
    role: str
    host_pin_sha256: str
    generation: Generation = field(repr=False)
    operations: tuple[Operation, ...]
    plan_sha256: str
    phase_revision: str
    helper_contract_sha256: str

    @property
    def binding_sha256(self):
        # Kernel PID/inode values can match on different hosts. Scope the actual
        # Generation pin to the independent EC2 boot/launch identity, not just the
        # local namespace tuple or path.
        return digest(canonical({"schema":"CJ_P026_AWS_HOST_OBSERVATION_V1",
            "role":self.role, "host_pin_sha256":self.host_pin_sha256,
            "generation":asdict(self.generation), "plan_sha256":self.plan_sha256,
            "phase_revision":self.phase_revision, "helper_contract_sha256":self.helper_contract_sha256}))


@dataclass(frozen=True)
class AwsEnginePlan:
    """Review-only bound planning result. No connector, allocation or phase entry."""
    request_sha256: str
    once_key: str
    source: HostObservationPlan = field(repr=False)
    recovery: HostObservationPlan = field(repr=False)
    backend_sha256: str
    deadline_ns: int
    allocation_provenance: str = "NOT_ESTABLISHED"
    phase: str = "NOT_EXECUTED"
    runtime_authorization: str = "HOLD"

    @property
    def binding_sha256(self):
        return digest(canonical({"schema":"CJ_P026_AWS_DUAL_OBSERVATION_V1",
            "request_sha256":self.request_sha256, "once_key":self.once_key,
            "source":self.source.binding_sha256, "recovery":self.recovery.binding_sha256,
            "backend_sha256":self.backend_sha256, "deadline_ns":self.deadline_ns}))


def bind_candidate(candidate, *, source_generation, recovery_generation, backend_bytes, now, monotonic_ns):
    """Compare the pinned offline contract against existing host-specific plan projections.

    Generation arguments are caller-supplied review candidates, NOT remote PID,
    socket or process observations. Future real entrance must bind verified AWS
    instance identity, host launcher/owner, actual process generation, same-peer
    lifetime and exclusive writer evidence separately on BOTH hosts. Merely
    projecting existing templates cannot establish any of those gates.
    """
    try:
        need(type(candidate) is AwsCandidateBinding and candidate.kind == "AWS_OFFLINE_BINDING_ONLY"
             and candidate.runtime_authorization == "HOLD" and candidate.consumed is False,
             "AWS non-activating binding required")
        fresh = evaluate_candidate(candidate.request_bytes, expected_pins_raw=candidate.pins_bytes,
                    review_raw=candidate.review_bytes, owner_raw=candidate.owner_bytes,
                    now=now, monotonic_ns=monotonic_ns)
        need((candidate.request_sha256,candidate.once_key,candidate.expires) ==
             (fresh.request_sha256,fresh.once_key,fresh.expires)
             and type(candidate.deadline_ns) is int and monotonic_ns < candidate.deadline_ns,
             "AWS binding drift or original deadline expired")
        deadline = min(candidate.deadline_ns, fresh.deadline_ns)
        p = candidate.pins
        need(type(backend_bytes) is bytes and 0 < len(backend_bytes) <= MAX_SOURCE_BYTES
             and digest(backend_bytes) == p["backend_sha256"], "AWS reviewed source payload drift")
        plans=[]
        for role, g, rev in (("source",source_generation,REV9),("recovery",recovery_generation,REV10)):
            need(_generation_shape(g) and type(g.uid) is int, "AWS private Engine generation shape")
            ops=host_operations(role)
            ph=plan_hash(ops)
            need(ph == p[role+"_plan_sha256"], "AWS reviewed per-host observation plan mismatch")
            helper_hash=digest(canonical({"session_query":SESSION_QUERY,"revision_query":REVISION_QUERY,
                                          "phase_revision":rev}))
            plans.append(HostObservationPlan(role,digest(canonical(p[role])),g,ops,ph,rev,helper_hash))
        return AwsEnginePlan(candidate.request_sha256,candidate.once_key,*plans,
                             p["backend_sha256"],deadline)
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError, RecursionError):
        raise Hold("malformed AWS Engine candidate evidence") from None


def activate_live(*args, **kwargs):
    raise Hold("AWS host-specific plan only; no live authorization, allocator, Engine, Helper or SQL dispatch")
