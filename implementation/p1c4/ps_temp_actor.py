"""TEMP-only helper launched by the ORIGINAL backup-local-persistent.ps1.

This helper is not a replacement for the real backup and MUST NOT be shipped.
It never receives a database path, only a strictly constrained new TEMP lab
directory. The actual native IPC peer is THIS supervised Python child of the
real PowerShell script, not the PowerShell PID itself. The original persistent
PowerShell body remains unreachable even after successful TEMP lab permission.

All file rendezvous markers are test-only orchestration, NOT authority. The
kernel-derived native IPC PID, worker epoch, and FENCE/ACK/LOCKOUT govern the
separate temporary backup server's authorization decision.
"""
from __future__ import annotations
import json
import os
from pathlib import Path
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"p1b4"))
sys.path.insert(0,str(HERE.parent/"p1c2"))
from native_ipc import NativeClient, NativeRefused, temp_root
from maintenance_server import TARGET_NAME


class TempRefused(RuntimeError):
    pass


def write_marker(root:Path,name:str,payload):
    path=root/name
    with path.open("x",encoding="utf-8") as f:
        json.dump(payload,f,sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def wait_file(root:Path,name:str,timeout=18):
    path=root/name
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if path.is_file() and not path.is_symlink():
            return path
        time.sleep(.07)
    raise TempRefused("SUPERVISOR_TEMP_SIGNAL_MISSING:"+name)


def run():
    if len(sys.argv)!=3 or sys.argv[2] not in ("check","backup"):
        raise TempRefused("TEMP_ONLY_EXACT_ARGUMENTS_REQUIRED")
    root=temp_root(sys.argv[1])
    if not root.name.startswith("BTWN_P1B4_P1C4_"):
        raise TempRefused("P1C4_EXACT_TEMP_LAB_ROOT_REQUIRED")
    source=root/TARGET_NAME
    if not source.is_file() or source.is_symlink():
        raise TempRefused("P1C4_DISPOSABLE_FIXTURE_REQUIRED")
    mode=sys.argv[2]
    write_marker(root,"actor.intent.json",{
        "pid":os.getpid(),"mode":mode,
        "temporary_only":True,
        "production_authorized":False,
    })
    raw=wait_file(root,"endpoint.json").read_bytes()
    if len(raw)>4096:raise TempRefused("NATIVE_ENDPOINT_OVERSIZE")
    endpoint=json.loads(raw.decode("utf-8"))
    if (type(endpoint) is not dict or
        type(endpoint.get("address")) is not str or
        endpoint.get("family") not in ("AF_UNIX","AF_PIPE")):
        raise TempRefused("NATIVE_ENDPOINT_MISSING")
    client=NativeClient(endpoint["address"],endpoint["family"],"maintenance-agent")
    registered=client.register()
    if not registered.get("epoch"):
        raise TempRefused("NATIVE_KERNEL_PEER_REGISTER_DENIED")
    try:
        client.request("maintenance_probe",str(source))
    except NativeRefused:
        write_marker(root,"actor.prefence.json",{
            "denied":True,
            "production_authorized":False,
        })
    else:
        raise TempRefused("MAINTENANCE_PRE_FENCE_WAS_ACCEPTED")
    wait_file(root,"go.signal")
    if client.ack()!="LOCKOUT":
        raise TempRefused("MAINTENANCE_ACK_DID_NOT_SEAL_LOCKOUT")
    probe=client.request("maintenance_probe",str(source))
    if (probe.get("decision")!="TEMP_READ_ONLY_PREFLIGHT_PASS" or
        probe.get("rows")!=1 or probe.get("release_authorized") is not False or
        probe.get("migration_authorized") is not False):
        raise TempRefused("TEMP_MAINTENANCE_PREFLIGHT_DENIED")
    result={"mode":mode,"rows":probe["rows"],
            "pre_fence_denied":True,
            "migration_authorized":False,
            "release_authorized":False,
            "real_production_backup_ran":False}
    if mode=="backup":
        backup=client.request("maintenance_backup",str(source))
        if (backup.get("decision")!="TEMP_BACKUP_VALIDATED" or
            backup.get("rows")!=1):
            raise TempRefused("TEMP_BACKUP_REJECTED")
        result["backup_sha256"]=backup["sha256"]
    write_marker(root,"actor.done.json",result)
    print("P1C4_ORIGINAL_POWERSHELL_LAB_MODE="+mode.upper(),flush=True)
    print("P1C4_NATIVE_TEMP_MAINTENANCE_ADMISSION=PASS",flush=True)
    print("P1C4_ORIGINAL_PERSISTENT_BACKUP_BODY_EXECUTED=FALSE",flush=True)
    return 0


if __name__=="__main__":
    try:
        raise SystemExit(run())
    except (TempRefused,NativeRefused,OSError,ValueError) as exc:
        print("P1C4_TEMP_ONLY_DENIED:"+str(exc)[:180],file=sys.stderr,flush=True)
        raise SystemExit(91)
