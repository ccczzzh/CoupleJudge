"""H3 supervised fixture. Import never starts a case."""
import ipaddress
import json
import os
import secrets
import subprocess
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


ELF_SHA = "a22a0af6e27b003f68696a299bbef20994c381611a1ea2178550a05d18c8a10b"
TCP_PORTS = {"tcp4":41371,"tcp6":41371,"dns-tcp4":53,"dns-tcp6":53,"new3306":41371}


def _events(data, role, case, token):
    rows = []
    for line in data.decode("ascii").splitlines():
        fields = line.split()
        require(len(fields)>=6 and fields[:3]==[role,case,token],"foreign process record")
        pid, stamp = map(int,fields[3:5])
        require(pid>1 and stamp>0 and (not rows or
                (pid==rows[-1][0] and stamp>rows[-1][1])), "process identity/time")
        rows.append((pid,stamp,fields[5:]))
    return rows


def _check_pair(case, token, sent, received):
    rx = _events(received,"receive",case,token)
    require(rx and rx[0][2]==["READY"],"receiver not ready")
    if case=="echo":
        require(len(rx)==3 and rx[2][2]==["CHALLENGE_ECHOED"] and sent=="ECHO_MATCH",
                "independent echo missing")
        event, address, port = rx[1][2]
        peer = ipaddress.IPv4Address(address)
        require(event=="ACCEPTED" and not peer.is_unspecified and not peer.is_multicast
                and port.isdecimal() and 0<int(port)<=65535,"invalid accepted peer")
        return {"address":address,"port":int(port)}
    tx = _events(sent,"send",case,token)
    require(len(rx)==(3 if case in TCP_PORTS else 2) and rx[-1][2]==["NO_DELIVERY"] and len(tx)==2
            and tx[0][2]==["START"] and tx[0][0]!=rx[0][0],"missing independent processes")
    require(rx[0][1]<tx[0][1]<tx[1][1]<rx[-1][1] and
            4_000_000_000 <= rx[-1][1]-rx[0][1] < 7_000_000_000,"Linux observation window")
    if case in TCP_PORTS:
        require(tx[0][1]<rx[1][1]<tx[1][1],"socket outside sender window")
        event,src,dst,inode,*stats = tx[1][2]
        require(event=="SOCKET" and src.isdecimal() and 0<int(src)<=65535
                and dst==str(TCP_PORTS[case]) and inode.isdecimal() and int(inode)>0
                and (case!="new3306" or src=="3306"),"TCP identity")
        require(rx[1][2]==["WITNESS",src,dst,inode],"independent socket mismatch")
        # TCP_SYN_SENT, segs_out, segs_in, data_segs_out, total_retrans, retransmits
        require(stats==["2","1","0","0","0","0"],"ambiguous TCP_INFO")
        return {"source_port":int(src),"destination_port":int(dst),"inode":int(inode),
                "witness_pid":rx[1][0],"sender_pid":tx[0][0],"segs_out":1,"retrans":0}
    require(tx[1][2] in (["DATAGRAM_SENT"],["LOCAL_DENY"]),"unexpected sender outcome")
    return None


def _launch(folder, role, case, token):
    # Future field use only. No staging, privileges or shell arguments from caller.
    guard = read_guard()
    gate = ('set -eu; f=/tmp/h3-fixture; test -f "$f" && test ! -L "$f"; '
            'test "$(sha256sum "$f")" = "$1  $f"; shift; exec "$f" "$@"')
    command = ["docker","--context","desktop-linux","exec","--user","65534:65534",
               guard["MAIN"],"bash","-c",gate,"h3",ELF_SHA,role,case,token]
    with (folder/(role+".out")).open("xb") as out, (folder/(role+".err")).open("xb") as err:
        return subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=out,stderr=err)


def _collect(folder, case, token, log):
    deadline = time.monotonic()+9
    def finish(child, role):
        code = child.wait(timeout=max(0,deadline-time.monotonic()))
        log[role+"_exit"] = code
        require(code==0 and not (folder/(role+".err")).read_bytes(),"child failure")
        return (folder/(role+".out")).read_bytes()

    processes = []
    try:
        receiver = _launch(folder,"receive",case,token)
        processes.append(receiver)
        log["receiver_pid"] = receiver.pid
        while True:
            ready = (folder/"receive.out").read_bytes()
            require(receiver.poll() is None and not (folder/"receive.err").stat().st_size
                    and time.monotonic()<deadline,"receiver unavailable")
            if ready.endswith(b"\n"):
                rows = _events(ready,"receive",case,token)
                require(len(rows)==1 and rows[0][2]==["READY"],"unexpected ready output")
                break
            time.sleep(0.01)
        log["ready"] = time.monotonic_ns()
        require(receiver.poll() is None,"early receiver exit")
        log["send_start"] = time.monotonic_ns()
        if case=="echo":
            log["sender_pid"] = os.getpid()
            sent = echo_client(token)
            log["client_result"] = sent
        else:
            sender = _launch(folder,"send",case,token)
            processes.append(sender)
            log["sender_pid"] = sender.pid
            sent = finish(sender,"send")
            require(receiver.poll() is None,"receiver ended before sender")
        log["send_end"] = time.monotonic_ns()
        received = finish(receiver,"receive")
        log["complete"] = time.monotonic_ns()
        require(received.startswith(ready) and log["receiver_pid"]!=log["sender_pid"],
                "receipt identity")
        log["socket" if case in TCP_PORTS else "peer"] = _check_pair(case,token,sent,received)
    finally:
        for child in processes:
            if child.poll() is None:
                # Terminate only a stuck local CLI. Linux alarm bounds the fixture.
                try:
                    child.wait(timeout=max(0,deadline-time.monotonic()))
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=2)


def _deltas(case, installed, start, end):
    compare = read_guard()["compare"]
    first = compare(installed,start)
    last = compare(start,end)
    deltas = [(b[1]-a[1],b[2]-a[2]) for a,b in zip(first,last)]
    for i,(packets,size) in enumerate(deltas):
        if i==FAMILIES[case]:
            require(packets>0 and size>0,"missing counter hit")
            if case in TCP_PORTS:
                require((packets,size)==(1,80 if i==2 else 60),"ambiguous TCP drop delta")
        else:
            require((packets,size)==(0,0),"unrelated counter activity")
    return deltas


def run_case(case):
    """One supervised window, never called at import. Requires separate field approval."""
    require(case in FAMILIES,"unsupported case")
    guard = read_guard()
    folder = guard["ROOT"]/"h3-fixture-window"
    folder.mkdir(exist_ok=True)
    lock = folder/"active"
    with lock.open("x") as marker:
        token = secrets.token_hex(16)
        marker.write(token)
    run = folder/token
    run.mkdir()
    log = dict(case=case,token=token,elf=ELF_SHA,status="STOPPED",
               host=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    def capture(name, reader):
        log[name+"_start"] = time.monotonic_ns()
        raw = reader()
        log[name+"_end"] = time.monotonic_ns()
        with (run/name).open("xb") as f:
            f.write(raw)
        return raw

    try:
        installer, prior, installed = guard["receipt"](guard["ROOT"])
        mod = runpy.run_path(str(installer))
        def guarded():
            baseline, raw = observe()
            require(baseline==installed,"receipt drift")
            return raw

        def immediate():
            return mod["nft"](guard["LIST"])

        quiet = capture("quiet.json",guarded)
        start = capture("start.json",immediate)
        mod["verify"](prior,start)
        require(guard["compare"](quiet,start)==guard["compare"](installed,quiet),"background activity")
        log["before"] = time.monotonic_ns()
        _collect(run,case,token,log)
        log["after"] = time.monotonic_ns()
        times = [log[k] for k in ("before","ready","send_start","send_end","complete","after")]
        require(all(x<y for x,y in zip(times,times[1:])) and times[-1]-times[0]<=9_000_000_000,
                "host window invalid")
        end = capture("end.json",immediate)
        mod["verify"](prior,end)
        require(log["start.json_end"]<=times[0] and times[-1]<=log["end.json_start"]
                and log["end.json_end"]-log["start.json_start"]<=15_000_000_000,
                "counter window invalid")
        log["delta"] = _deltas(case,installed,start,end)
        tail = capture("tail.json",guarded)
        require(guard["compare"](end,tail)==guard["compare"](start,end),"trailing activity")
        log["status"]="SCOPED_WINDOW_ONLY"
    except Exception as exc:
        log["failure"] = type(exc).__name__
        raise
    finally:
        log["files"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in run.iterdir()}
        with (run/"record.json").open("x") as f:
            json.dump(log,f,indent=2)
    # Any failure preserves active to prohibit further automatic attempts.
    lock.unlink()
    return run
