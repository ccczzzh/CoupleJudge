"""Separate app OS process cannot redeem stolen worker-bound HTTP grant."""
from __future__ import annotations
from pathlib import Path
import sys
if len(sys.argv)!=3:
    raise SystemExit(90)
root=Path(sys.argv[1]).resolve()
if not root.name.startswith("BTWN_P1C6_"):
    raise SystemExit(91)
sys.path.insert(0,str(root))
from native_transport import request,endpoint_for,PeerError
token=sys.stdin.read(128).strip()
if (len(token)!=64 or any(ch not in "0123456789abcdef"
                          for ch in token)):
    raise SystemExit(92)
target=sys.argv[2]
try:
    commit=request(endpoint_for(root),{
        "op":"p1c10b_commit","digest":target,
        "auth_digest":token,
    },timeout=5)
    preview=request(endpoint_for(root),{
        "op":"p1c10b_view","digest":target,
        "auth_digest":token,
    },timeout=5)
    replay=request(endpoint_for(root),{
        "op":"p1c10b_recover","digest":"a"*64,
        "auth_digest":token,
    },timeout=5)
except (PeerError,OSError,ValueError):
    raise SystemExit(93)
if any(r.get("ok") is not False for r in (commit,preview,replay)):
    raise SystemExit(94)
print("DENIED",flush=True)
