"""Different real OS app PID attempts stolen accept grant; must be denied."""
from __future__ import annotations
from pathlib import Path
import sys

if len(sys.argv)!=3:
    raise SystemExit(90)
root=Path(sys.argv[1]).resolve()
if not root.name.startswith("BTWN_P1C6_"):
    raise SystemExit(91)
sys.path.insert(0,str(root))
from native_transport import PeerError,request,endpoint_for
grant=sys.stdin.read(128).strip()
if len(grant)!=64 or any(x not in "0123456789abcdef" for x in grant):
    raise SystemExit(92)
try:
    response=request(endpoint_for(root),{
        "op":"p1c9c_accept",
        "digest":sys.argv[2],
        "auth_digest":grant,
    },timeout=5)
except (OSError,ValueError,PeerError):
    raise SystemExit(93)
if response.get("ok") is not False:
    raise SystemExit(94)
print("DENIED")
