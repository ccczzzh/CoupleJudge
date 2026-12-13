"""H3 host-side primitives. No implicit execution, container calls or rule writes."""
import hashlib
from pathlib import Path
import re
import runpy
import socket
import time

PREFLIGHT_SHA = "a2cca437eef2a701c8e695568f7aab67badcd096ed71467f5c89c37f7015fe9b"
FAMILIES = {"tcp4":1, "udp4":1, "dns-tcp4":1, "dns-udp4":1, "new3306":1,
            "tcp6":2, "udp6":2, "dns-tcp6":2, "dns-udp6":2, "echo":0}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def challenge(token):
    require(re.fullmatch("[a-f0-9]{32}",token), "invalid synthetic challenge")
    return token.encode("ascii")


def read_guard():
    path = Path(__file__).resolve().parent.parent / "h3_preflight.py"
    require(hashlib.sha256(path.read_bytes()).hexdigest()==PREFLIGHT_SHA,"H3 source drift")
    return runpy.run_path(str(path))  # definitions only, never call main()


def observe():
    """Future authorized read-only snapshot via the installed, hash-bound helper."""
    guard = read_guard()
    installer, before, installed = guard["receipt"](guard["ROOT"])
    mod = runpy.run_path(str(installer))
    require(mod["api"]("commits/main")["sha"]==guard["MERGE"],"main drift")
    mod["verify"](before,installed)
    mod["live_guard"]()
    raw = mod["nft"](guard["LIST"])
    mod["verify"](before,raw)
    guard["compare"](installed,raw)
    mod["live_guard"]()
    return installed,raw


def echo_client(token):
    """One fixed Windows client/receiver. Future separately approved field use only."""
    expected = challenge(token)
    deadline = time.monotonic()+2
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as client:
        client.settimeout(2)
        client.connect(("127.0.0.1",11987))
        client.settimeout(deadline-time.monotonic())
        client.sendall(expected)
        received = bytearray()
        while len(received)<32:
            client.settimeout(deadline-time.monotonic())
            part = client.recv(32-len(received))
            require(part,"truncated echo")
            received.extend(part)
        require(received==expected,"challenge mismatch")
    return "ECHO_MATCH"


def evaluate(case, token, sender, receiver, installed, start, end):
    """Consume separately captured child results and verified nft JSON snapshots."""
    require(case in FAMILIES,"unsupported path")
    challenge(token)
    require(sender["id"]!=receiver["id"] and sender["id"] and receiver["id"],"distinct observations required")
    for result in (sender,receiver):
        require(result["case"]==case and result["token"]==token and result["exit"]==0
                and result["stderr"]=="","fixture receipt mismatch")
    require(receiver["ready"] is True and receiver["ready_ns"] < sender["start_ns"]
            < min(sender["end_ns"],receiver["end_ns"]),"observation window")
    if case=="echo":
        require(sender["event"]=="ECHO_MATCH" and receiver["event"]=="CHALLENGE_ECHOED","reply missing")
    else:
        require(sender["end_ns"] <= receiver["end_ns"],"receiver stopped early")
        allowed = ("DATAGRAM_SENT","LOCAL_DENY") if "udp" in case else ("SYN_PENDING","LOCAL_DENY")
        require(sender["event"] in allowed and receiver["event"]=="NO_DELIVERY","negative evidence")
    compare = read_guard()["compare"]
    first = compare(installed,start)
    last = compare(start,end)
    deltas = [(b[1]-a[1],b[2]-a[2]) for a,b in zip(first,last)]
    for i,(packets,size) in enumerate(deltas):
        if i==FAMILIES[case]:
            require(packets>0 and size>0,"missing counter hit")
        else:
            require((packets,size)==(0,0),"unrelated counter activity")
    return deltas
