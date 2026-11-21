"""App-account child: prove leaked grant cannot be redeemed by another PID."""
from __future__ import annotations
import sys
from pathlib import Path

if len(sys.argv)!=3:
    raise SystemExit(90)
ROOT=Path(sys.argv[1]).resolve()
if not ROOT.name.startswith("BTWN_P1C6_"):
    raise SystemExit(91)
sys.path.insert(0,str(ROOT))
from native_transport import request,endpoint_for,PeerError
secret=sys.stdin.read(128).strip()
if (len(secret)!=64 or not all(x in "0123456789abcdef" for x in secret)):
    raise SystemExit(92)
try:
    result=request(endpoint_for(ROOT),{
        "op":"p1c9a_redeem",
        "digest":sys.argv[2],
        "auth_digest":secret,
    },timeout=5)
except (OSError,ValueError,PeerError):
    raise SystemExit(93)
if result.get("ok") is not False:
    raise SystemExit(94)
print("DENIED")
