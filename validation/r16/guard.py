"""R16 file-based SYNTHETIC coordinator. No CoupleJudge imports or DB access.

This proves a candidate launcher protocol in isolated TEMP subprocesses only.
It does NOT enforce anything in existing production entrypoints.
"""
from __future__ import annotations
from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import tempfile
import time

ROLES = frozenset(("online_backup", "scheduled_backup", "persistent_startup",
                   "dev_startup", "docker_startup", "readonly_cli"))
DENIED = frozenset(("alembic_sqlite", "alembic_mysql", "db_init",
                    "baseline_existing", "legacy_upgrade", "g01_0009"))
MODES = frozenset(("OPEN", "FENCED", "LOCKOUT"))

class Refused(RuntimeError):
    pass

def assert_lab_root(root: Path) -> Path:
    raw = Path(root)
    if raw.is_symlink():
        raise Refused("R16_ROOT_SYMLINK_DENIED")
    try:
        resolved = raw.resolve(strict=True)
        temp = Path(tempfile.gettempdir()).resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise Refused("R16_ROOT_INVALID") from exc
    if temp not in resolved.parents or not resolved.name.startswith("BTWN_R16_"):
        raise Refused("R16_TEMP_ONLY_ROOT_REQUIRED")
    if not resolved.is_dir() or resolved.is_symlink():
        raise Refused("R16_ROOT_INVALID")
    return resolved

def owner_id(role: str, instance: str) -> str:
    if role not in ROLES or not isinstance(instance, str) or not (
        1 <= len(instance) <= 32 and instance.isascii() and
        all(c.isalnum() or c in "_-" for c in instance)
    ):
        raise Refused("R16_OWNER_ROLE_OR_INSTANCE_DENIED")
    return role + ":" + instance

class Coordinator:
    def __init__(self, root: Path):
        self.root = assert_lab_root(root)
        self.path = self.root / "state.json"
        self.lock_path = self.root / ".state-lock"

    @classmethod
    def create(cls, root: Path, expected: list[str]) -> "Coordinator":
        c = cls(root)
        if not expected or len(set(expected)) != len(expected):
            raise Refused("R16_OWNER_ROSTER_INVALID")
        for name in expected:
            role,sep,inst = name.partition(":")
            try:
                good = sep and owner_id(role, inst) == name
            except Refused:
                good = False
            if not good:
                raise Refused("R16_OWNER_ROSTER_INVALID")
        with c._lock():
            if c.path.exists():
                raise Refused("R16_STATE_EXISTS")
            c._write({
                "version": 1, "epoch": secrets.token_hex(16), "mode": "OPEN",
                "expected": sorted(expected), "owners": {}, "leases": {},
                "unknown": [], "fence_written": False,
                "real_os_attestation": False, "production_interlock": False,
                "migration_authorized": False, "release_enabled": False,
            })
        return c

    @contextmanager
    def _lock(self):
        # mkdir is atomic on both Windows and POSIX. An unreleased lock fails
        # closed; never auto-break a lock left by a crashed coordinator.
        deadline = time.monotonic() + 3
        while True:
            try:
                os.mkdir(self.lock_path)
                break
            except FileExistsError:
                if time.monotonic() >= deadline:
                    raise Refused("R16_COORDINATOR_LOCK_UNAVAILABLE")
                time.sleep(.01)
        try:
            yield
        finally:
            os.rmdir(self.lock_path)

    def _read(self):
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise Refused("R16_STATE_MISSING_OR_CORRUPT") from exc
        if (not isinstance(raw,dict) or raw.get("version") != 1
            or raw.get("mode") not in MODES
            or any(raw.get(k) is not False for k in
                   ("real_os_attestation","production_interlock",
                    "migration_authorized","release_enabled"))
            or type(raw.get("expected")) is not list
            or type(raw.get("owners")) is not dict
            or type(raw.get("leases")) is not dict
            or type(raw.get("unknown")) is not list):
            raise Refused("R16_STATE_SCHEMA_OR_AUTHORITY_DENIED")
        return raw

    def _write(self, state):
        name = self.root / (".r16-state-" + secrets.token_hex(8) + ".tmp")
        try:
            with name.open("x", encoding="utf-8") as file:
                json.dump(state, file, sort_keys=True)
                file.write("\n")
                file.flush()
                os.fsync(file.fileno())
            os.replace(name, self.path)
            if os.name != "nt":
                fd = os.open(self.root, os.O_RDONLY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
        finally:
            name.unlink(missing_ok=True)

    def snapshot(self):
        with self._lock():
            return self._read()

    def _mutate(self, action):
        with self._lock():
            state = self._read()
            result = action(state)
            self._write(state)
            return result

    def register(self, role: str, instance: str):
        key = owner_id(role, instance)
        def work(s):
            if key not in s["expected"]:
                if key not in s["unknown"]:
                    s["unknown"].append(key)
                raise_unknown = True
            else:
                raise_unknown = False
            if raise_unknown:
                return "UNKNOWN"
            if s["mode"] != "OPEN" or s["fence_written"]:
                return "LOCKED"
            if key in s["owners"]:
                return "DUPLICATE"
            s["owners"][key] = {"pid": os.getpid(), "ack": False}
            return "OK"
        status=self._mutate(work)
        if status!="OK":
            raise Refused("R16_OWNER_REGISTER_"+status)
        return key

    def _require_owner(self, s, key):
        item = s["owners"].get(key)
        if not item or item["pid"] != os.getpid():
            raise Refused("R16_OWNER_PROCESS_MISMATCH")
        return item

    def admit(self, key, action):
        if action in DENIED or action not in ROLES:
            raise Refused("R16_MIGRATION_OR_UNKNOWN_ENTRYPOINT_DENIED")
        if not key.startswith(action+":"):
            raise Refused("R16_ROLE_ACTION_MISMATCH")
        def work(s):
            self._require_owner(s, key)
            if s["mode"] != "OPEN" or s["fence_written"]:
                raise Refused("R16_FENCED_NEW_ENTRYPOINT_DENIED")
            lease = secrets.token_hex(12)
            s["leases"][lease] = {"owner": key, "handle_held": action in
                ("online_backup","scheduled_backup"), "finished": False}
            return lease
        return self._mutate(work)

    def release_handle(self, key, lease):
        def work(s):
            self._require_owner(s,key)
            item=s["leases"].get(lease)
            if not item or item["owner"] != key or item["finished"]:
                raise Refused("R16_LEASE_NOT_OWNED")
            item["handle_held"] = False
            return True
        return self._mutate(work)

    def finish(self, key, lease):
        def work(s):
            self._require_owner(s,key)
            item = s["leases"].get(lease)
            if not item or item["owner"] != key or item["finished"]:
                raise Refused("R16_LEASE_NOT_OWNED")
            if item["handle_held"]:
                raise Refused("R16_HANDLE_NOT_RELEASED")
            item["finished"] = True
            return True
        return self._mutate(work)

    def fence(self):
        def work(s):
            if s["mode"] != "OPEN" or s["fence_written"]:
                raise Refused("R16_ALREADY_FENCED")
            if s["unknown"] or set(s["expected"]) != set(s["owners"]):
                raise Refused("R16_ROSTER_UNKNOWN_OR_INCOMPLETE")
            s["fence_written"] = True
            s["mode"] = "FENCED"
            return True
        return self._mutate(work)

    def ack(self, key):
        def work(s):
            owner=self._require_owner(s,key)
            if s["mode"] != "FENCED" or not s["fence_written"]:
                raise Refused("R16_ACK_REQUIRES_FENCE")
            if any(v["owner"]==key and not v["finished"]
                   for v in s["leases"].values()):
                raise Refused("R16_ACTIVE_LEASE_BLOCKS_ACK")
            owner["ack"] = True
            if set(s["owners"])==set(s["expected"]) and all(
                    s["owners"][v]["ack"] for v in s["expected"]):
                s["mode"] = "LOCKOUT"
            return s["mode"]
        return self._mutate(work)
