import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.request
import urllib.error

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd().resolve()

STACK = ROOT / "Testing/Runs/B4_UNIFIED_U9B2A_R2_20261127_131810_8c96d51c"

HTTPS = ROOT / "Testing/Runs/B4_UNIFIED_U9B2B_R2_20261127_134042_71ea1684"

FAILED = ROOT / "Testing/Runs/B4_UNIFIED_U9B3B_R1_20261127_134335_07d6b553"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U9B3B_D1_" + STAMP)

RUN.mkdir(parents=True,exist_ok=False)

START = time.monotonic()
results = []
exit_code = 1

state = {"percent":0,"message":"Initializing"}
lock = threading.Lock()
stop = threading.Event()

def record(key,value):
    results.append((key,value))

def need(ok,message):
    if not ok:
        raise RuntimeError(message)

def load(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def display():
    with lock:
        p = state["percent"]
        filled = int(30*p/100)
        bar = "#"*filled+"-"*(30-filled)
        elapsed = int(time.monotonic()-START)

        print(
            "\r"+(
                f"[{bar}] {p:5.1f}% | "
                f"{state['message']} | {elapsed}s"
            ).ljust(120),
            end="",flush=True
        )

def progress(percent,message):
    with lock:
        state["percent"] = percent
        state["message"] = message
    display()

def heartbeat():
    while not stop.wait(5):
        display()

thread = threading.Thread(
    target=heartbeat,daemon=True
)
thread.start()

def command(*args,timeout=15):
    return subprocess.run(
        list(map(str,args)),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout
    )

def required(*args,timeout=15):
    result = command(*args,timeout=timeout)

    need(
        result.returncode==0,
        "Command failed: "+Path(args[0]).name
        +" "+str(args[1])
    )

    return result.stdout.strip()

def docker(*args,timeout=15):
    return required(
        "docker",*args,timeout=timeout
    )

def inspect_field(cid,field):
    return docker(
        "inspect","--format",field,cid
    )

def container_state(role,item,nonce):
    cid = item["id"]

    template = (
        '{{.Id}}|{{.Name}}|{{.Image}}|'
        '{{.State.Status}}|'
        '{{index .Config.Labels "btwn.u9.nonce"}}'
    )

    response = command(
        "docker","inspect",
        "--format",template,cid
    )

    prefix = role.upper()

    if response.returncode!=0:
        need(
            role=="replacement"
            and (
                "no such" in response.stderr.lower()
                or "not found" in response.stderr.lower()
            ),
            "Container inspection failed: "+role
        )

        record(prefix+"_EXISTS","NO")
        return None

    fields = response.stdout.strip().split("|")

    need(
        len(fields)==5
        and fields[0]==cid
        and fields[1]=="/"+item["name"]
        and fields[2]==item["image"]
        and fields[4]==nonce,
        "Container ownership mismatch: "+role
    )

    networks = json.loads(
        inspect_field(
            cid,
            "{{json .NetworkSettings.Networks}}"
        )
    ) or {}

    record(prefix+"_EXISTS","YES")
    record(prefix+"_IDENTITY","PASS")
    record(prefix+"_STATE",fields[3])
    record(prefix+"_DB_NETWORK",db_net in networks)
    record(prefix+"_PROXY_NETWORK",proxy_net in networks)

    endpoint = networks.get(proxy_net) or {}

    aliases = endpoint.get("Aliases") or []

    record(
        prefix+"_UPSTREAM_ALIAS",
        "couplejudge-backend" in aliases
    )

    return {
        "id":cid,
        "state":fields[3],
        "networks":networks
    }

def container_health(item):
    if not item:
        return "NOT_PRESENT"

    if item["state"]!="running":
        return "NOT_RUNNING"

    probe = (
        'import json,urllib.request;'
        'o=urllib.request.build_opener('
        'urllib.request.ProxyHandler({}));'
        'r=o.open("http://127.0.0.1:8000/health",'
        'timeout=3);'
        'd=json.load(r);'
        'print(json.dumps({"phase":d.get("phase"),'
        '"release_ready":d.get("release_ready")}))'
    )

    result = command(
        "docker","exec",item["id"],
        "python","-B","-c",probe,
        timeout=8
    )

    if result.returncode!=0:
        return "FAIL"

    try:
        body = json.loads(result.stdout)

        return (
            "PASS" if body=={
                "phase":"B4.8B-supervised",
                "release_ready":False
            } else "UNEXPECTED_RESPONSE"
        )
    except ValueError:
        return "INVALID_RESPONSE"

def http_probe(url):
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({})
    )

    try:
        response = opener.open(
            url,timeout=5
        )
    except urllib.error.HTTPError as error:
        return {
            "status":error.code,
            "health":"FAIL",
            "error":"HTTPError"
        }
    except Exception as error:
        return {
            "status":"UNAVAILABLE",
            "health":"FAIL",
            "error":type(error).__name__
        }

    with response:
        try:
            data = json.loads(
                response.read(65536)
            )

            valid = (
                data.get("phase")=="B4.8B-supervised"
                and data.get("release_ready") is False
            )
        except ValueError:
            valid = False

        return {
            "status":response.status,
            "health":"PASS" if valid else "FAIL",
            "no_store":response.headers.get_all(
                "Cache-Control"
            )==["private, no-store, max-age=0"]
        }

def report_probe(prefix,result):
    for key,value in result.items():
        record(prefix+"_"+key.upper(),value)

def upstream_probe(proxy_id,host):
    result = command(
        "docker","exec",proxy_id,
        "wget","-T","4","-q","-O","-",
        f"http://{host}:8000/health",
        timeout=8
    )

    if result.returncode!=0:
        return "FAIL"

    try:
        data = json.loads(result.stdout)

        return (
            "PASS" if (
                data.get("phase")=="B4.8B-supervised"
                and data.get("release_ready") is False
            ) else "UNEXPECTED_RESPONSE"
        )
    except ValueError:
        return "INVALID_RESPONSE"

try:
    progress(5,"Verifying historical ownership records")

    need(
        not any(
            os.environ.get(k)
            for k in ("DOCKER_HOST","DOCKER_CONTEXT")
        ),
        "Ambient Docker override detected"
    )

    context = docker("context","show")

    endpoint = docker(
        "context","inspect",context,
        "--format","{{.Endpoints.docker.Host}}"
    )

    need(
        endpoint.lower().startswith("npipe:"),
        "Docker engine is not local"
    )

    ownership = load(STACK/"OWNERSHIP.json")
    replacement = load(
        FAILED/"REPLACEMENT_CONTAINER.json"
    )

    nonce = ownership["nonce"]

    db_net = ownership["networks"]["dbnet"]["name"]

    proxy_net = ownership["networks"]["proxynet"]["name"]

    progress(20,"Inspecting current container states")

    db = container_state(
        "database",ownership["containers"]["db"],nonce
    )

    old = container_state(
        "original_backend",
        ownership["containers"]["api"],nonce
    )

    proxy = container_state(
        "nginx",ownership["containers"]["proxy"],nonce
    )

    new = container_state(
        "replacement",replacement,nonce
    )

    progress(35,"Checking actual Docker network membership")

    members = {}

    for role in ("dbnet","proxynet"):
        item = ownership["networks"][role]

        template = (
            '{{.Id}}|{{.Name}}|'
            '{{index .Labels "btwn.u9.nonce"}}|'
            '{{.Internal}}'
        )

        actual = docker(
            "network","inspect",
            "--format",template,item["id"]
        )

        expected = "|".join([
            item["id"],
            item["name"],
            nonce,
            "true" if role=="dbnet" else "false"
        ])

        need(
            actual==expected,
            "Network ownership mismatch"
        )

        members[role] = json.loads(
            docker(
                "network","inspect",
                "--format","{{json .Containers}}",
                item["id"]
            )
        ) or {}

        record(
            role.upper()+"_MEMBER_COUNT",
            len(members[role])
        )

        known = {
            item["id"]
            for item in (db,old,proxy,new)
            if item is not None
        }

        record(
            role.upper()+"_UNKNOWN_MEMBERS",
            len(set(members[role])-known)
        )

    aliases = []

    for role,item in (
        ("ORIGINAL",old),
        ("REPLACEMENT",new)
    ):
        if item and item["state"]=="running":
            net = item["networks"].get(proxy_net) or {}

            if "couplejudge-backend" in (
                net.get("Aliases") or []
            ):
                aliases.append(role)

    record(
        "ACTIVE_UPSTREAM_ALIAS_OWNERS",
        ",".join(aliases) or "NONE"
    )

    record(
        "ACTIVE_UPSTREAM_ALIAS_COUNT",
        len(aliases)
    )

    progress(45,"Testing backend health inside containers")

    record(
        "ORIGINAL_BACKEND_DIRECT_HEALTH",
        container_health(old)
    )

    record(
        "REPLACEMENT_DIRECT_HEALTH",
        container_health(new)
    )

    progress(60,"Testing Nginx DNS and upstream connectivity")

    proxy_running = (
        proxy is not None
        and proxy["state"]=="running"
    )

    if proxy_running:
        proxy_id = proxy["id"]

        binding = docker(
            "port",proxy_id,"8080/tcp"
        )

        match = re.fullmatch(
            r"127\.0\.0\.1:(\d+)",
            binding
        )

        record(
            "NGINX_LOOPBACK_BINDING",
            "PASS" if match else "FAIL"
        )

        record(
            "NGINX_ACTUAL_PORT",
            match.group(1) if match else "UNEXPECTED"
        )

        config_test = command(
            "docker","exec",proxy_id,
            "nginx","-t"
        )

        record(
            "NGINX_CONFIG_TEST",
            "PASS" if config_test.returncode==0 else "FAIL"
        )

        dns = command(
            "docker","exec",proxy_id,
            "getent","hosts","couplejudge-backend",
            timeout=8
        )

        record(
            "UPSTREAM_DNS_LOOKUP",
            "PASS" if dns.returncode==0
            and dns.stdout.strip() else "FAIL_OR_UNAVAILABLE"
        )

        dns_ips = {
            line.split()[0]
            for line in dns.stdout.splitlines()
            if line.split()
        }

        for role,item in (
            ("ORIGINAL",old),
            ("REPLACEMENT",new)
        ):
            if item is None:
                continue

            net = item["networks"].get(proxy_net) or {}
            address = net.get("IPAddress")

            record(
                "UPSTREAM_DNS_MATCH_"+role,
                bool(address and address in dns_ips)
            )

        record(
            "NGINX_TO_UPSTREAM_BY_ALIAS",
            upstream_probe(
                proxy_id,"couplejudge-backend"
            )
        )

        for role,item in (
            ("ORIGINAL",old),
            ("REPLACEMENT",new)
        ):
            if (
                item is None
                or item["state"]!="running"
            ):
                continue

            net = item["networks"].get(proxy_net) or {}
            address = net.get("IPAddress","")

            if re.fullmatch(
                r"\d+\.\d+\.\d+\.\d+",address
            ):
                record(
                    "NGINX_TO_"+role+"_BY_IP",
                    upstream_probe(proxy_id,address)
                )

        progress(75,"Checking sanitized Nginx error categories")

        logs = command(
            "docker","logs","--tail","100",
            proxy_id
        )

        content = logs.stdout+"\n"+logs.stderr

        patterns = {
            "UPSTREAM_CONNECTION_REFUSED":
                r"connect\(\) failed.*refused",
            "UPSTREAM_TIMEOUT":
                r"upstream timed out",
            "UPSTREAM_HOST_NOT_FOUND":
                r"host not found in upstream",
            "UPSTREAM_NO_LIVE_SERVERS":
                r"no live upstreams",
            "UPSTREAM_NETWORK_UNREACHABLE":
                r"network is unreachable",
            "UPSTREAM_PREMATURE_CLOSE":
                r"upstream prematurely closed",
            "NGINX_BIND_ERROR":
                r"bind\(\).*failed"
        }

        for key,pattern in patterns.items():
            record(
                key+"_COUNT",
                len(re.findall(
                    pattern,content,re.IGNORECASE
                ))
            )

    else:
        record("NGINX_DIAGNOSTICS","NOT_RUNNING")

    progress(85,"Testing local HTTP and private HTTPS separately")

    local_result = http_probe(
        "http://127.0.0.1:7140/health"
    )

    report_probe("LOCAL_HTTP",local_result)

    gate = load(HTTPS/"HTTPS_HEALTH_GATE.json")

    listener = gate["listener"]

    ts = shutil.which("tailscale") or (
        r"C:\Program Files\Tailscale\tailscale.exe"
    )

    config = json.loads(
        required(ts,"serve","status","--json")
    )

    handlers = (
        config.get("Web",{})
        .get(listener,{})
        .get("Handlers",{})
    )

    safe_route = handlers=={
        "/health":{
            "Proxy":"http://127.0.0.1:7140/health"
        }
    }

    funnel = any(
        bool(value)
        for key,value in (
            config.get("AllowFunnel") or {}
        ).items()
        if str(key).endswith(":8443")
    )

    record("HEALTH_ONLY_ROUTE_MATCH",safe_route)
    record("PUBLIC_FUNNEL_8443",funnel)

    if safe_route and not funnel:
        remote_result = http_probe(
            "https://"+listener+"/health"
        )

        report_probe("REMOTE_HTTPS",remote_result)

    else:
        record("REMOTE_HTTPS","SKIPPED_UNEXPECTED_ROUTE")

    progress(95,"Classifying rollback state")

    record(
        "ROLLBACK_ORIGINAL_RUNNING",
        old is not None
        and old["state"]=="running"
    )

    record(
        "ROLLBACK_REPLACEMENT_REMOVED",
        new is None
    )

    record(
        "ROLLBACK_ORIGINAL_ALIAS_RESTORED",
        aliases==["ORIGINAL"]
    )

    record(
        "ROLLBACK_LOCAL_HEALTH_RESTORED",
        local_result["health"]=="PASS"
    )

    exit_code = 0

except Exception as error:
    record("FAILED_STAGE",state["message"])
    record("ERROR_TYPE",type(error).__name__)

    if isinstance(error,RuntimeError):
        record("ERROR",str(error))

finally:
    stop.set()
    thread.join(timeout=6)

    record("CONTAINER_ENVIRONMENT_READ","NO")
    record("CONTAINERS_MODIFIED","NO")
    record("CONTAINERS_RESTARTED","NO")
    record("NETWORKS_MODIFIED","NO")
    record("DATABASE_MODIFIED","NO")
    record("TAILSCALE_CONFIG_MODIFIED","NO")
    record("SECRET_VALUES_PRINTED","NO")
    record("REPAIR_PERFORMED","NO")
    record("RELEASE_GATE","V1_NO_GO")

    record(
        "U9B3B_D1_STATUS",
        "PASS" if exit_code==0 else "FAIL"
    )

    record("ELAPSED_SECONDS",round(time.monotonic()-START,2))
    record("EXIT_CODE",exit_code)
    record("EVIDENCE_PATH",str(RUN))

    report = "\n".join(
        ["===== BTWN U9B3B D1 FINAL REPORT ====="]
        + [f"{key}: {value}" for key,value in results]
        + ["===== END FINAL REPORT ====="]
    )

    (RUN/"FINAL_REPORT.txt").write_text(
        report,encoding="utf-8"
    )

    progress(
        100 if exit_code==0 else state["percent"],
        "Completed" if exit_code==0 else "Failed"
    )

    print("\n\n"+report,flush=True)

raise SystemExit(exit_code)
