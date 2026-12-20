"""Read-only Linux isolation evidence gate; no activation or privilege changes."""
from pathlib import Path
from dataclasses import dataclass
import os
from authorization import Hold, need
from trusted_helper import process_start

_NAMES = ("pid", "mnt", "net")
_CAPS = ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb")

@dataclass(frozen=True)
class ProcessEvidence:
    pid: int
    start: int
    uid: tuple
    gid: tuple
    groups: tuple
    caps: tuple
    no_new_privs: int
    namespaces: tuple

def observe(pid, start):
    """Sample twice; not an atomic or pidfd-backed lifetime proof."""
    need(type(pid) is int and pid > 0 and type(start) is int and start > 0, "invalid process pin")
    proc = Path(f"/proc/{pid}")
    def sample():
        need(process_start(pid) == start, "process generation drift")
        fields = {}
        for line in (proc / "status").read_text().splitlines():
            key, _, value = line.partition(":")
            if key in ("Uid", "Gid", "Groups", "NoNewPrivs", *_CAPS):
                need(key not in fields, "duplicate process status")
                fields[key] = value.split()
        ns = []
        for name in _NAMES:
            st = os.stat(proc / "ns" / name)
            ns.append((st.st_dev, st.st_ino))
        need(process_start(pid) == start, "process generation drift")
        return ProcessEvidence(pid, start, tuple(map(int, fields["Uid"])),
              tuple(map(int, fields["Gid"])), tuple(map(int, fields["Groups"])),
              tuple(int(fields[k][0], 16) for k in _CAPS),
              int(fields["NoNewPrivs"][0]), tuple(ns))
    try:
        first = sample()
        need(first == sample(), "process isolation evidence drift")
    except (OSError, LookupError, ValueError) as exc:
        raise Hold("process isolation evidence unavailable") from exc
    return first

def verify_isolation(controller_pin, helper_pin, expected_uid, expected_gid, expected_namespaces):
    need(type(expected_uid) is int and expected_uid > 0 and
         type(expected_gid) is int and expected_gid > 0, "invalid helper principal pin")
    controller, helper = observe(*controller_pin), observe(*helper_pin)
    need(helper.pid != controller.pid and expected_uid not in controller.uid and
         expected_gid not in (*controller.gid, *controller.groups), "helper principal/process aliases controller")
    need(helper.uid == (expected_uid,)*4 and helper.gid == (expected_gid,)*4 and
         helper.groups in ((), (expected_gid,)), "helper principal drift")
    need(helper.caps == (0,)*len(_CAPS) and helper.no_new_privs == 1,
         "helper privilege ceiling not established")
    need(helper.namespaces == expected_namespaces and len(helper.namespaces) == len(_NAMES)
         and all(h != c for h, c in zip(helper.namespaces, controller.namespaces)),
         "helper namespace pin or separation mismatch")
    need(observe(*controller_pin) == controller and observe(*helper_pin) == helper,
         "process isolation evidence changed")
    return helper
