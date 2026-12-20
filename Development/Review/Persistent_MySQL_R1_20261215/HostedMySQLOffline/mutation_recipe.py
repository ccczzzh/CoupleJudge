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


@dataclass(frozen=True)
class HostedAllocationBinding:
    """Planning evidence only; no resolved container IDs or dispatch methods."""
    recipe_sha256: str
    generation: object
    run_id: str
    grant_hash: str
    pins_hash: str
    operations: tuple


@dataclass(frozen=True, init=False)
class HostedAllocationRecipe:
    """Distinct pre-run allocation template, not the historical fixture recipe.

    Only run placeholder is substituted after launch. Actual container IDs
    remain symbolic until authenticated same-peer create receipts exist.
    No write authority, resource creation or real allocation witness is supplied.
    """
    _pins: bytes
    _source: str
    _operations: tuple

    def __init__(self,pins,backend_bytes):
        from authorization import PINS, digest_id, gitsha
        from controller_helper import PLAN, SLOTS
        from engine_lifecycle import _prepare_operations, _create_operation, _start_operations
        from trusted_helper import _allocation_intent
        need(not hasattr(self,"_pins") and type(pins) is dict
             and set(pins) in (PINS,PINS|{"mutation_recipe_sha256"})
             and type(backend_bytes) is bytes and gitsha(pins.get("source_sha"))
             and pins.get("plan_sha256")==plan_hash(PLAN)
             and all(digest_id(pins.get(k)) for k in
                     ("image_config","image_manifest","helper_config","helper_manifest"))
             and hex64(pins.get("dependency_lock_sha256")), "hosted recipe pins")
        stable={k:v for k,v in pins.items() if k!="mutation_recipe_sha256"}
        intents={s:_allocation_intent("@RUN@",s,stable["helper_config" if s.endswith("_HELPER") else "image_config"])
                 for s in SLOTS}
        images,absence,volumes=_prepare_operations("@RUN@",stable,intents)
        operations=images+absence+tuple(op for pair in volumes for op in pair)
        for slot in SLOTS:
            operations+=(_create_operation(slot,intents[slot],"@"+slot[0]+"@" if slot.endswith("_HELPER") else None),)
            operations+=_start_operations(slot,"@"+slot+"@")
        object.__setattr__(self,"_pins",canonical(stable))
        object.__setattr__(self,"_source",digest(backend_bytes))
        object.__setattr__(self,"_operations",operations)

    @property
    def sha256(self):
        from authorization import json_object
        return digest(canonical({"domain":"CJ_P026_HOSTED_ALLOCATION_TEMPLATE_V1",
            "pins":json_object(self._pins),"operations":plan_hash(self._operations),
            "backend_sha256":self._source}))

    def check_source(self, backend_bytes):
        need(type(backend_bytes) is bytes and digest(backend_bytes)==self._source,
             "hosted recipe source drift")

    def _render_run(self,run):
        from dataclasses import replace
        import re
        need(type(run) is str and re.fullmatch(r"[1-9][0-9]{0,18}",run),"invalid recipe run identity")
        return tuple(replace(op,path=op.path.replace("@RUN@",run),
            body=op.body.replace(b"@RUN@",run.encode("ascii"))) for op in self._operations)

    def bind_launch(self,writer,generation,lease,pins,backend_bytes):
        from hosted_engine_scope import _HostedWriter,_lease_record,_marker_check
        need(type(writer) is _HostedWriter,"reviewed launch writer required")
        try:
            record=_lease_record(lease)
            need(type(pins) is dict and canonical({k:v for k,v in pins.items()
                 if k!="mutation_recipe_sha256"})==self._pins
                 and pins.get("mutation_recipe_sha256")==lease.get("mutation_recipe_sha256")==self.sha256
                 and digest(canonical(pins))==record["pins_hash"]
                 and pins["workflow_sha"]==record["workflow_sha"]
                 and pins["execution_sha"]==record["execution_sha"]
                 and pins["plan_sha256"]==record["plan_sha256"]
                 and pins["stage"]==record["stage"]
                 and type(backend_bytes) is bytes and digest(backend_bytes)==self._source
                 and _generation_shape(generation)
                 and generation.path==f"/run/cj-p026-{record['run_id']}/e.sock",
                 "hosted recipe launch/run/pins drift")
            _marker_check(record)
            # Numeric, validated run_id, no substitution from caller data or arbitrary operation.
            run=record["run_id"]
            operations=self._render_run(run)
            binding=HostedAllocationBinding(self.sha256,generation,run,record["grant_hash"],
                                            record["pins_hash"],operations)
            writer._bind_allocation_recipe(self,generation,lease,binding)
            writer()
            return binding
        except BaseException:
            writer.retire()
            raise
