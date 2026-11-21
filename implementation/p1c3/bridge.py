"""In-memory P1C-3 bridge: actual ORIGINAL baseline CLI, TEMP only.

Installed by the isolated test supervisor within one child interpreter,
before runpy.run_module('scripts.baseline_existing_db',run_name='__main__').
No disk config, environment switch, persistent database path, or override
may activate it. Native IPC validates the actual kernel peer PID/generation.

The legacy baseline code MUST NEVER run. The bridge raises SystemExit(0)
only after the supervisor sends STOP; otherwise it fails closed.
"""
from __future__ import annotations

import os
from pathlib import Path
import sys
import stat

_HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(_HERE.parent/"p1b4"))
from native_ipc import NativeClient, NativeRefused
from maintenance_server import TARGET_NAME


class BridgeRefused(RuntimeError):
    pass


_STATE = None


def install(pipe, root):
    global _STATE
    if _STATE is not None:
        raise BridgeRefused("BRIDGE_ALREADY_INSTALLED")
    raw = Path(os.path.abspath(str(root)))
    try:
        real = raw.resolve(strict=True)
        info = raw.lstat()
        temp = Path(__import__("tempfile").gettempdir()).resolve(strict=True)
    except (OSError,ValueError,RuntimeError) as exc:
        raise BridgeRefused("TEMP_ROOT_REQUIRED") from exc
    if (not raw.name.startswith("BTWN_P1B4_P1C3_")
        or raw.is_symlink() or not stat.S_ISDIR(info.st_mode)
        or temp not in real.parents):
        raise BridgeRefused("TEMP_ROOT_ONLY")
    _STATE = (pipe, real)


def run_from_original_entrypoint(label):
    if label != "baseline_existing_db" or _STATE is None:
        raise BridgeRefused("ORIGINAL_ENTRYPOINT_NOT_INSTALLED")
    pipe, root = _STATE
    endpoint = pipe.recv()
    if (type(endpoint) is not dict
        or type(endpoint.get("address")) is not str
        or endpoint.get("family") not in ("AF_UNIX","AF_PIPE")):
        raise BridgeRefused("NATIVE_ENDPOINT_MISSING")
    client = NativeClient(endpoint["address"],endpoint["family"],"maintenance-agent")
    client.register()
    pipe.send({"ready":True,"pid":os.getpid(),"real_entrypoint":label})
    while True:
        command = pipe.recv()
        if command == "exit":
            pipe.send({"stopped":True})
            # Exit before ANY original baseline logic, even after valid
            # TEMP maintenance authorization.
            raise SystemExit(0)
        if command not in ("ack","probe","backup"):
            pipe.send({"ok":False,"code":"UNAUTHORIZED_TEMP_COMMAND"})
            continue
        try:
            if command=="ack":
                value=client.ack()
            else:
                target=str(root/TARGET_NAME)
                operation=("maintenance_probe" if command=="probe"
                           else "maintenance_backup")
                value=client.request(operation,target)
            pipe.send({"ok":True,"value":value})
        except (NativeRefused,OSError,EOFError) as exc:
            pipe.send({"ok":False,"code":str(exc)[:120]})
