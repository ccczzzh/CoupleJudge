"""Review-only exact synthetic recipe commitment; never a live mutation capability.

The existing four-GET plan stays separate. A new candidate pin commits to the
entire fixture operation sequence, source bytes and peer generation. Fixture
IDs are pre-known; a real recipe must use authenticated allocation receipts,
exclusive daemon ownership and staged source evidence instead. No real caller
or connection, credential reader, SQL/CLI, or filesystem staging is added.
"""
from dataclasses import asdict
from authorization import need, canonical, digest, hex64
from transport import Operation, _generation_shape, plan_hash

class MutationRecipe:
    def __init__(self, generation, operations, backend_bytes):
        operations=tuple(operations)
        need(_generation_shape(generation) and operations and
             all(type(op) is Operation for op in operations) and
             len({op.name for op in operations})==len(operations) and
             type(backend_bytes) is bytes,"synthetic recipe shape")
        self._generation=generation
        self._operations=operations
        self._source=digest(backend_bytes)
        self._binding=None
        self._transcript=None
    @property
    def sha256(self):
        return digest(canonical({"domain":"CJ_P026_OFFLINE_MUTATION_RECIPE_V1",
            "generation":asdict(self._generation),"operations":plan_hash(self._operations),
            "backend_sha256":self._source}))
    def check_source(self, backend_bytes):
        need(type(backend_bytes) is bytes and digest(backend_bytes)==self._source,
             "recipe source drift")
    def bind(self, transcript, lease, pins):
        need(self._binding is None and self._transcript is None and transcript.pos==0
             and transcript.g==self._generation and lease.get("consumed") is True
             and lease.get("attempt")==1 and hex64(lease.get("grant_hash"))
             and pins.get("mutation_recipe_sha256")==lease.get("mutation_recipe_sha256")==self.sha256
             and lease.get("pins_hash")==digest(canonical(pins))
             and tuple(op for op,_ in transcript.rows)==self._operations,
             "mutation recipe/lease/peer drift")
        self._binding=self.sha256
        self._transcript=transcript
    def check(self, transcript, operation):
        need(self._binding is not None and self._binding==self.sha256
             and self._transcript is transcript and transcript.g==self._generation
             and transcript.pos<len(self._operations)
             and operation==self._operations[transcript.pos],
             "mutation recipe operation/peer drift")

def activate_live(*args,**kwargs):
    from authorization import Hold
    raise Hold("HOLD: fixture recipe is not real exclusive daemon or mutation authority")
