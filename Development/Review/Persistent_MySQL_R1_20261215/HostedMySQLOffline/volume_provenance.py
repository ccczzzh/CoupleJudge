"""Offline evidence check only. Names and labels never authorize volume removal."""
from dataclasses import dataclass
from hashlib import sha256
from authorization import Hold, need
from engine_lifecycle import volume_labels, volume_name

ROLES = ("S", "T", "source")
SLOTS = {"S": "S", "T": "T", "S_HELPER": "source", "T_HELPER": "source"}

@dataclass(frozen=True)
class FixtureVolume:
    generation: object
    name: str
    driver: str
    scope: str
    created: str
    labels: tuple
    files: tuple

def verify_fixture_volumes(*, run_id, generation, created, current, mounts, source_files):
    need(type(run_id) is str and run_id and generation is not None, "missing fixture identity")
    need(set(created) == set(current) == set(ROLES) and set(mounts) == set(SLOTS), "role mapping")
    need(type(source_files) is dict and bool(source_files), "missing source manifest")
    for path, content in source_files.items():
        need(type(path) is str and all(p not in ("", ".", "..") for p in path.split("/"))
             and chr(92) not in path and chr(0) not in path and type(content) is bytes, "fixture source path or bytes")
    expected = tuple(sorted((p, sha256(b).hexdigest()) for p, b in source_files.items()))
    for role in ROLES:
        row = created[role]
        need(type(row) is FixtureVolume and type(current[role]) is FixtureVolume
             and row == current[role] and row.generation == generation, "volume receipt drift")
        need(row.name == volume_name(run_id, role) and row.driver == row.scope == "local"
             and type(row.created) is str and bool(row.created)
             and row.labels == tuple(sorted(volume_labels(run_id, role).items())), "volume fixture identity")
        need(row.files == (expected if role == "source" else ()), "volume content provenance")
    need(len({row.name for row in current.values()}) == len(ROLES), "aliased volumes")
    for slot, role in SLOTS.items():
        helper = slot.endswith("_HELPER")
        mount = mounts[slot]
        need(type(mount) is tuple and len(mount) == 3 and mount[:2] == (
            current[role].name, "/cj-input" if helper else "/var/lib/mysql")
            and mount[2] is (not helper), "volume mount isolation")
    return "PRESERVED_PENDING_EXCLUSIVE_OWNERSHIP"

def remove_volume(*args, **kwargs):
    raise Hold("volume deletion not authorized by offline receipts")
