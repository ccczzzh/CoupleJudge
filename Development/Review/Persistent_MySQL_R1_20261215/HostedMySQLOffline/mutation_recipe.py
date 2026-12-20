"""Immutable offline recipe definition and one-shot transcript binding."""
from dataclasses import asdict, dataclass
from threading import Lock
from weakref import WeakKeyDictionary
from authorization import need, canonical, digest, hex64, Hold
from transport import Operation, _generation_shape, plan_hash

# Binding state is separate from the immutable definition. A recipe can bind once.
_bindings = WeakKeyDictionary()
_lock = Lock()

@dataclass(frozen=True, eq=False, init=False)
class MutationRecipe:
    _generation: object
    _operations: tuple
    _source: str

    def __init__(self, generation, operations, backend_bytes):
        need(not hasattr(self,"_generation"),"recipe already initialized")
        operations=tuple(operations)
        need(_generation_shape(generation) and operations and
             all(type(op) is Operation for op in operations) and
             len({op.name for op in operations})==len(operations) and
             type(backend_bytes) is bytes,"synthetic recipe shape")
        object.__setattr__(self,"_generation",generation)
        object.__setattr__(self,"_operations",operations)
        object.__setattr__(self,"_source",digest(backend_bytes))

    @property
    def sha256(self):
        return digest(canonical({"domain":"CJ_P026_OFFLINE_MUTATION_RECIPE_V1",
            "generation":asdict(self._generation),"operations":plan_hash(self._operations),
            "backend_sha256":self._source}))

    def check_source(self, backend_bytes):
        need(type(backend_bytes) is bytes and digest(backend_bytes)==self._source,
             "recipe source drift")

    def bind(self, transcript, lease, pins):
        with _lock:
            try:
                need(self not in _bindings and not transcript.closed and transcript.pos==0
                     and transcript.g==self._generation and lease.get("consumed") is True
                     and lease.get("attempt")==1 and hex64(lease.get("grant_hash"))
                     and pins.get("mutation_recipe_sha256")==lease.get("mutation_recipe_sha256")==self.sha256
                     and lease.get("pins_hash")==digest(canonical(pins))
                     and tuple(op for op,_ in transcript.rows)==self._operations,
                     "mutation recipe/lease/peer drift")
            except Hold:
                transcript.close()
                raise
            _bindings[self]=(self.sha256,transcript)

    def check(self, transcript, operation):
        with _lock:
            binding=_bindings.get(self)
            try:
                need(binding is not None and binding[0]==self.sha256
                     and binding[1] is transcript and not transcript.closed and transcript.g==self._generation
                     and transcript.pos<len(self._operations)
                     and operation==self._operations[transcript.pos],
                     "mutation recipe operation/peer drift")
            except Hold:
                transcript.close()
                raise

def activate_live(*args,**kwargs):
    raise Hold("HOLD: fixture recipe is not real exclusive daemon or mutation authority")
