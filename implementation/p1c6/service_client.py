"""P1C-6 native client exercising the dedicated TEMP SQLite service.

No direct database path is ever used except the explicit negative 'raw'
test. No arbitrary SQL can be supplied through the actual service IPC.
"""
from __future__ import annotations
import os
from pathlib import Path
import sys

from native_transport import PeerError,endpoint_for,request,temp_root

def run(argv):
    if len(argv)!=3:
        return 91
    root=temp_root(argv[1])
    op=argv[2]
    with (root/"PUBLIC_MARKER.txt").open("rb") as f:
        if f.read(4)!=b"P1C6":
            return 82
    if op=="raw":
        try:
            fd=os.open(root/"vault"/"SERVICE_ONLY.sqlite3",os.O_RDWR)
        except PermissionError:
            return 77
        except OSError:
            return 83
        else:
            os.close(fd)
            return 84
    if op=="inject_sql":
        packet={"op":"append","sql":"DROP TABLE events"}
    elif op=="spoof_fence":
        packet={"op":"fence","role":"supervisor"}
    elif op=="unknown":
        packet={"op":"raw_execute"}
    else:
        if op not in ("count","append"):
            return 92
        packet={"op":op}
    try:
        result=request(endpoint_for(root),packet)
    except (PeerError,OSError,ValueError):
        return 93  # Unexpected transport failure is not a safe-deny proof.
    if result.get("ok") is True:
        if op in ("count","append") and type(result.get("value")) is int:
            return 0
        return 84  # Unexpected operation was accepted!
    if op in ("inject_sql","spoof_fence","unknown"):
        return 41  # Explicit kernel-authenticated service policy refusal.
    if op in ("count","append"):
        return 41  # FENCED/LOCKOUT explicit refusal.
    return 92

if __name__=="__main__":
    try:raise SystemExit(run(sys.argv))
    except (PeerError,OSError,RuntimeError,ValueError) as e:
        print("P1C6_CLIENT_UNEXPECTED="+str(e)[:120],file=sys.stderr)
        raise SystemExit(94)
