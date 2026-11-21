"""Other OS process of same app SID/UID must not redeem original Main grant."""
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
secret=sys.stdin.read(128).strip()
if len(secret)!=64 or any(ch not in "0123456789abcdef" for ch in secret):
    raise SystemExit(92)
try:
    view=request(endpoint_for(root),{
        "op":"p1c10a_view","digest":sys.argv[2],
        "auth_digest":secret,"bearer_digest":"a"*64,
    },timeout=5)
    commit=request(endpoint_for(root),{
        "op":"p1c10a_commit","digest":sys.argv[2],
        "auth_digest":secret,
    },timeout=5)
except (PeerError,OSError,ValueError):
    raise SystemExit(93)
if view.get("ok") is not False or commit.get("ok") is not False:
    raise SystemExit(94)
print("DENIED",flush=True)
