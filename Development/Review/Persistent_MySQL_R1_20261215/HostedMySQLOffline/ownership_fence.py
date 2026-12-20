"""Single-coordinator fixture ownership fence; not a live/atomic Engine lease."""
from dataclasses import dataclass
from threading import Lock

from authorization import Hold, hex64, need
from transport import Generation, _generation_shape


@dataclass(frozen=True)
class OwnershipEvidence:
    generation: Generation
    resource_id: str
    run_id: str
    created: str
    ownership_label: str


class OfflineOwnershipFence:
    """Compare exact creation and adjacent observations, never retry an attempt."""
    def __init__(self, expected):
        need(type(expected) is OwnershipEvidence and _generation_shape(expected.generation)
             and hex64(expected.resource_id) and all(type(x) is str and x
             for x in (expected.run_id, expected.created, expected.ownership_label)),
             "invalid ownership evidence")
        self._expected = expected
        self._lock = Lock()
        self._attempted = False

    def perform_fixture(self, observe, action):
        need(self._lock.acquire(blocking=False), "ownership check already in flight")
        try:
            need(not self._attempted, "ownership attempt unavailable")
            self._attempted = True
            for _ in range(2):
                evidence = observe()
                need(type(evidence) is OwnershipEvidence and evidence == self._expected,
                     "resource ownership or generation drift")
            receipt = action(self._expected.resource_id)
            evidence = observe()
            need(type(evidence) is OwnershipEvidence and evidence == self._expected,
                 "ownership changed; result unusable; no retry")
            return receipt
        finally:
            self._lock.release()

    def activate_live(self, *_args, **_kwargs):
        raise Hold("atomic exclusive Engine ownership not established")
