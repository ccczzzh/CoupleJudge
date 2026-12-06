import copy
import hashlib
import json
import os
import shutil
import socket
import ssl
import subprocess
import threading
import time
import urllib.request
import urllib.error

from pathlib import Path
from datetime import datetime
from urllib.parse import urlsplit
from uuid import uuid4

ROOT = Path.cwd().resolve()

STACK = ROOT / "Testing/Runs/B4_UNIFIED_U9B2A_R2_20261127_131810_8c96d51c"

U9A = ROOT / "Testing/Runs/B4_UNIFIED_U9A_R1_20261127_121749_886e3984"

U5C = ROOT / "Testing/Runs/B4_UNIFIED_U5C_R1_20261127_112603_133d302e"

STAGE = ROOT / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"

BASE = ROOT / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

FINGERPRINT = "0868263fdb577cd8151009676ce85cf0cddad10817d9c8b4e98c017fac55a609"

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U9B2B_R2_" + STAMP)

RUN.mkdir(parents=True, exist_ok=False)

START = time.monotonic()
results = []
exit_code = 1

attempted = False
baseline = None
ownership = None
target_key = None
target_proxy = None
tailscale = None

state = {"percent": 0, "message": "Initializing"}
stop = threading.Event()
lock = threading.Lock()

def record(key, value):
    results.append((key, value))

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def save_json(name, value):
    (RUN / name).write_text(
        json.dumps(value, indent=2),
        encoding="utf-8"
    )

def sha(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def display():
    with lock:
        p = state["percent"]
        filled = int(30*p/100)
        elapsed = int(time.monotonic()-START)
        bar = "#"*filled + "-"*(30-filled)

        print(
            "\r" + (
                f"[{bar}] {p:5.1f}% | "
                f"{state['message']} | {elapsed}s"
            ).ljust(120),
            end="", flush=True
        )

def progress(percent, message):
    with lock:
        state["percent"] = percent
        state["message"] = message
    display()

def heartbeat():
    while not stop.wait(5):
        display()

thread = threading.Thread(
    target=heartbeat, daemon=True
)

thread.start()

def command(args, timeout=30):
    result = subprocess.run(
        list(map(str,args)),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        input=""
    )

    need(
        result.returncode == 0,
        "Command failed: " + Path(args[0]).name
        + " " + str(args[1])
    )

    return result.stdout.strip()

def docker(*args):
    return command(["docker",*args])

def ts(*args):
    return command([tailscale,*args],timeout=45)

def manifest(folder):
    result = {}

    for parent,dirs,files in os.walk(
        folder,followlinks=False
    ):
        for name in dirs+files:
            path = Path(parent)/name

            need(
                not path.is_symlink()
                and not (
                    getattr(
                        path.lstat(),
                        "st_file_attributes",0
                    ) & 0x400
                ),
                "Unexpected reparse point"
            )

        for name in files:
            path = Path(parent)/name
            result[
                path.relative_to(folder).as_posix()
            ] = sha(path)

    return result

def verify_sources():
    expected = read_json(
        BASE/"SOURCE_INTEGRATED_SHA256.json"
    )

    need(
        len(expected)==139
        and manifest(STAGE)==expected,
        "Candidate source mismatch"
    )

    dist = manifest(U9A/"frozen_weapp")

    need(
        len(dist)==56
        and dist==read_json(U9A/"DIST_SHA256.json"),
        "Frozen artifact mismatch"
    )

    canonical = json.dumps(
        dist,sort_keys=True,
        separators=(",",":")
    ).encode()

    need(
        hashlib.sha256(canonical).hexdigest()
        ==FINGERPRINT,
        "Frozen fingerprint mismatch"
    )

    need(
        command([
            "git","-C",ROOT,
            "rev-parse","HEAD"
        ])==CHECKPOINT,
        "Checkpoint mismatch"
    )

    need(
        not command([
            "git","-C",ROOT,
            "status","--porcelain",
            "--untracked-files=no"
        ]),
        "Tracked working tree changed"
    )

def verify_stack():
    need(
        not any(
            os.environ.get(k)
            for k in ("DOCKER_HOST","DOCKER_CONTEXT")
        ),
        "Ambient Docker override detected"
    )

    context = docker("context","show")

    host = docker(
        "context","inspect",context,
        "--format","{{.Endpoints.docker.Host}}"
    )

    need(
        host.lower().startswith("npipe:"),
        "Unexpected Docker engine"
    )

    for role in ("db","api","proxy"):
        item = ownership["containers"][role]

        template = (
            '{{.Id}}|{{.Name}}|{{.Image}}|'
            '{{.State.Running}}|'
            '{{index .Config.Labels "btwn.u9.nonce"}}'
        )

        actual = docker(
            "inspect","--format",template,
            item["id"]
        )

        expected = "|".join([
            item["id"],
            "/"+item["name"],
            item["image"],
            "true",
            ownership["nonce"]
        ])

        need(
            actual==expected,
            "Owned container mismatch: "+role
        )

    for role in ("db","api"):
        ports = docker(
            "port",
            ownership["containers"][role]["id"]
        )

        need(not ports,"Unexpected published port")

    proxy_port = docker(
        "port",
        ownership["containers"]["proxy"]["id"],
        "8080/tcp"
    )

    need(
        proxy_port=="127.0.0.1:7140",
        "Proxy port changed"
    )

def serve_config():
    value = ts("serve","status","--json")

    if not value or value=="null":
        return {}

    obj = json.loads(value)

    need(
        isinstance(obj,dict),
        "Unexpected Serve configuration format"
    )

    return obj

def canonical_config(config):
    return json.dumps(
        config,
        sort_keys=True,
        separators=(",",":")
    )

def without_owned_route(config):
    result = copy.deepcopy(config)

    for section,key in (
        ("TCP","8443"),
        ("Web",target_key),
        ("AllowFunnel",target_key)
    ):
        mapping = result.get(section)

        if isinstance(mapping,dict):
            mapping.pop(key,None)

            if not mapping:
                result.pop(section,None)

    return result

def port_is_unused(config):
    need(
        "8443" not in (config.get("TCP") or {}),
        "Existing 8443 listener detected"
    )

    for section in ("Web","AllowFunnel"):
        need(
            not any(
                str(key).endswith(":8443")
                for key in (config.get(section) or {})
            ),
            "Existing 8443 configuration detected"
        )


OLD_PORT = 18069
OLD_PROXY_CONTAINER = "btwn-b6d-proxy-a95760f3badd"

OLD_PATHS = (
    "/api/v1/auth/wechat/login",
    "/api/v1/couples/invites",
    "/api/v1/couples/invites/accept",
    "/api/v1/couples/invites/revoke",
    "/api/v1/couples/me",
    "/api/v1/decisions",
    "/health"
)

OLD_HANDLERS = {
    path: {
        "Proxy":f"http://127.0.0.1:{OLD_PORT}{path}"
    }
    for path in OLD_PATHS
}

def verify_old_proxy():
    template = (
        '{{.Name}}|{{.State.Running}}|{{.Image}}'
    )

    actual = docker(
        "inspect","--format",template,
        OLD_PROXY_CONTAINER
    )

    expected = (
        "/"+OLD_PROXY_CONTAINER+"|false|"
        "sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3"
    )

    need(
        actual==expected,
        "Historical proxy identity or state differs"
    )

    bindings = json.loads(
        docker(
            "inspect",
            "--format",
            "{{json .HostConfig.PortBindings}}",
            OLD_PROXY_CONTAINER
        )
    )

    need(
        bindings=={
            "8080/tcp":[
                {
                    "HostIp":"127.0.0.1",
                    "HostPort":str(OLD_PORT)
                }
            ]
        },
        "Historical proxy port ownership mismatch"
    )

    with socket.socket(
        socket.AF_INET,socket.SOCK_STREAM
    ) as sock:
        sock.settimeout(2)

        need(
            sock.connect_ex(
                ("127.0.0.1",OLD_PORT)
            )!=0,
            "Historical port is actively listening"
        )

def current_handlers(config):
    need(
        not any(
            bool(value)
            for key,value in (
                config.get("AllowFunnel") or {}
            ).items()
            if str(key).endswith(":8443")
        ),
        "Public Funnel enabled on test listener"
    )

    web = config.get("Web") or {}

    keys = [
        key for key in web
        if str(key).endswith(":8443")
    ]

    need(
        not keys or keys==[target_key],
        "Unexpected 8443 listener hostname"
    )

    tcp = (config.get("TCP") or {}).get("8443")

    if not keys:
        need(
            tcp is None,
            "Unexpected empty 8443 TCP listener"
        )
        return {}

    need(
        tcp=={"HTTPS":True},
        "Unexpected 8443 listener properties"
    )

    entry = web[target_key]

    need(
        set(entry)=={"Handlers"},
        "Unexpected HTTPS listener metadata"
    )

    handlers = entry["Handlers"]

    need(
        isinstance(handlers,dict),
        "Invalid handler map"
    )

    return handlers

def verify_transition(config, expected):
    need(
        canonical_config(
            without_owned_route(config)
        )==canonical_config(
            without_owned_route(baseline)
        ),
        "Unrelated Serve configuration changed"
    )

    need(
        current_handlers(config)==expected,
        "Unexpected route transition"
    )

def set_route(path,target):
    ts(
        "serve","--bg","--https=8443",
        "--set-path="+path,target
    )

def restore_historical_routes():
    config = serve_config()

    actual = current_handlers(config)

    verify_transition(config,actual)

    # Roll back only when every existing route belongs
    # to the known old/new test configuration.
    allowed = dict(OLD_HANDLERS)

    for path,handler in actual.items():
        need(
            handler==allowed.get(path)
            or (
                path=="/health"
                and handler=={"Proxy":target_proxy}
            ),
            "Unknown route; manual rollback required"
        )

    verify_old_proxy()

    if actual.get("/health")=={
        "Proxy":target_proxy
    }:
        set_route("/health","off")
        actual.pop("/health")

        verify_transition(
            serve_config(),actual
        )

    for path,handler in OLD_HANDLERS.items():
        if path not in actual:
            set_route(path,handler["Proxy"])
            actual[path]=handler

            verify_transition(
                serve_config(),actual
            )

    need(
        canonical_config(serve_config())
        ==canonical_config(baseline),
        "Historical configuration not fully restored"
    )


def verify_owned_route(config):
    tcp = (config.get("TCP") or {}).get("8443") or {}

    need(
        tcp.get("HTTPS") is True,
        "HTTPS listener not confirmed"
    )

    web = config.get("Web") or {}

    keys = [
        key for key in web
        if str(key).endswith(":8443")
    ]

    need(
        keys==[target_key],
        "Unexpected HTTPS listener scope"
    )

    handlers = web[target_key].get("Handlers") or {}

    need(
        set(handlers)=={"/health"},
        "Unexpected HTTPS routes"
    )

    need(
        handlers["/health"].get("Proxy")==target_proxy,
        "HTTPS proxy target mismatch"
    )

    need(
        not any(
            bool(value)
            for key,value in (
                config.get("AllowFunnel") or {}
            ).items()
            if str(key).endswith(":8443")
        ),
        "Public Funnel enabled on test port"
    )

    need(
        canonical_config(without_owned_route(config))
        ==canonical_config(without_owned_route(baseline)),
        "Unrelated Serve configuration changed"
    )

ctx = ssl.create_default_context()
ctx.minimum_version = ssl.TLSVersion.TLSv1_2

need(
    ctx.check_hostname
    and ctx.verify_mode==ssl.CERT_REQUIRED,
    "TLS verification disabled"
)

opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    urllib.request.HTTPSHandler(context=ctx)
)

def request(url):
    req = urllib.request.Request(
        url,method="GET"
    )

    try:
        response = opener.open(req,timeout=8)
    except urllib.error.HTTPError as error:
        response = error

    with response:
        return (
            response.getcode(),
            response.read(65536),
            response.headers
        )

def check_headers(headers):
    expected = {
        "Cache-Control":"private, no-store, max-age=0",
        "Pragma":"no-cache",
        "Expires":"0",
        "Surrogate-Control":"no-store",
        "X-Accel-Buffering":"no"
    }

    for key,value in expected.items():
        need(
            headers.get_all(key)==[value],
            "Cache policy mismatch: "+key
        )

try:
    progress(2,"Verifying candidate and local stack gate")

    prior = (
        STACK/"FINAL_REPORT.txt"
    ).read_text(encoding="utf-8-sig")

    for marker in (
        "U9B2A_STATUS: PASS",
        "RUNNING_BACKEND_SOURCE: 73/73 PASS",
        "LOCAL_TEST_STACK: RUNNING",
        "EXIT_CODE: 0"
    ):
        need(marker in prior,"Previous gate missing")

    verify_sources()

    record("U9B2A_GATE","PASS")
    record("SOURCE_MANIFEST_BEFORE","139/139 PASS")
    record("FROZEN_ARTIFACT_BEFORE","56/56 PASS")

    progress(12,"Checking owned running containers")

    ownership = read_json(STACK/"OWNERSHIP.json")

    need(
        ownership["build_fingerprint"]==FINGERPRINT,
        "Ownership fingerprint mismatch"
    )

    verify_stack()

    record("OWNED_CONTAINERS_RUNNING","3/3 PASS")
    record("DATABASE_AND_BACKEND_PUBLIC_PORTS",0)

    local = "http://127.0.0.1:7140"

    status,body,headers = request(local+"/health")

    need(status==200,"Local health failed")
    check_headers(headers)

    local_health = json.loads(body)

    need(
        local_health.get("phase")=="B4.8B-supervised"
        and local_health.get("release_ready") is False,
        "Unexpected local backend identity"
    )

    record("LOCAL_HEALTH","PASS")

    progress(25,"Checking Tailscale connection")

    tailscale = shutil.which("tailscale")

    if not tailscale:
        path = Path(
            r"C:\Program Files\Tailscale\tailscale.exe"
        )

        need(path.is_file(),"Tailscale not found")
        tailscale = str(path)

    endpoint_lines = (
        U5C/"frontend/.env.production"
    ).read_text(encoding="utf-8-sig").splitlines()

    values = [
        line.split("=",1)[1].strip().strip('"').strip("'")
        for line in endpoint_lines
        if line.startswith("TARO_APP_API_BASE_URL=")
    ]

    need(len(values)==1,"Frozen endpoint missing")

    endpoint = urlsplit(values[0])

    need(
        endpoint.scheme=="https"
        and endpoint.hostname
        and endpoint.hostname.endswith(".ts.net")
        and endpoint.port==8443
        and endpoint.username is None
        and endpoint.password is None
        and not endpoint.query
        and not endpoint.fragment,
        "Unexpected frozen HTTPS endpoint"
    )

    target_key = endpoint.hostname+":8443"
    target_proxy = local+"/health"
    remote = "https://"+target_key

    info = json.loads(ts("status","--json"))

    backend_state = info.get("BackendState","UNKNOWN")

    record("TAILSCALE_STATE",backend_state)

    need(
        backend_state=="Running",
        "Tailscale is not Running"
    )

    self_info = info.get("Self") or {}

    need(
        self_info.get("Online") is True,
        "Tailscale device offline"
    )

    need(
        self_info.get("DNSName","").rstrip(".").lower()
        ==endpoint.hostname.lower(),
        "Frozen HTTPS hostname mismatch"
    )

    record("TAILSCALE_HOST_MATCH","PASS")

    progress(35,"Checking existing Serve configuration")

    baseline = serve_config()

    verify_old_proxy()

    record("HISTORICAL_PROXY_IDENTITY","PASS")
    record("HISTORICAL_PROXY_STOPPED","PASS")
    record("HISTORICAL_PORT_18069_INACTIVE","PASS")

    need(
        current_handlers(baseline)==OLD_HANDLERS,
        "Historical route inventory differs"
    )

    record("HISTORICAL_ROUTE_INVENTORY","7/7 PASS")
    record("PUBLIC_FUNNEL_8443_BEFORE","DISABLED")

    save_json(
        "HISTORICAL_ROUTE_MAP.json",
        OLD_HANDLERS
    )

    record("HTTPS_8443_REUSE","APPROVED")

    # Keep only a fingerprint of unrelated configuration.
    save_json("SERVE_BASELINE_FINGERPRINT.json",{
        "sha256":hashlib.sha256(
            canonical_config(baseline).encode()
        ).hexdigest()
    })

    progress(40,"Disabling six historical business routes")

    verify_transition(
        serve_config(),OLD_HANDLERS
    )

    attempted = True
    remaining = copy.deepcopy(OLD_HANDLERS)

    for index,path in enumerate(OLD_PATHS[:-1],1):
        verify_transition(
            serve_config(),remaining
        )

        set_route(path,"off")

        remaining.pop(path)

        verify_transition(
            serve_config(),remaining
        )

        progress(
            40+index*2,
            f"Historical business routes closed: {index}/6"
        )

    record(
        "HISTORICAL_BUSINESS_ROUTES_CLOSED",
        "6/6 PASS"
    )

    progress(54,"Switching health route to new test proxy")

    verify_transition(
        serve_config(),remaining
    )

    set_route("/health","off")

    verify_transition(
        serve_config(),{}
    )

    set_route("/health",target_proxy)

    configured = serve_config()

    verify_owned_route(configured)

    record("PRIVATE_HEALTH_ROUTE","PASS")
    record("PUBLIC_FUNNEL_8443","DISABLED")
    record("UNRELATED_SERVE_CONFIG_UNCHANGED","PASS")

    progress(60,"Validating actual HTTPS and certificate")

    deadline = time.monotonic()+60

    while True:
        try:
            status,body,headers = request(
                remote+"/health"
            )

            if status==200:
                break

        except (
            urllib.error.URLError,
            TimeoutError
        ):
            pass

        need(
            time.monotonic()<deadline,
            "HTTPS health connection failed"
        )

        time.sleep(2)

    check_headers(headers)

    need(
        json.loads(body)==local_health,
        "Remote and local health response differ"
    )

    record("TLS_CERTIFICATE_VERIFICATION","PASS")
    record("HTTPS_HEALTH_STATUS",200)
    record("REMOTE_LOCAL_HEALTH_MATCH","PASS")
    record("HTTPS_NO_STORE_POLICY","PASS")

    progress(80,"Verifying unopened routes")

    denied_paths = (
        *OLD_PATHS[:-1],
        "/",
        "/api/v1/auth/login",
        "/docs",
        "/openapi.json"
    )

    for path in denied_paths:
        status,body,headers = request(remote+path)

        need(
            status==404,
            "Unexpected exposed route: "+path
        )

    record(
        "UNOPENED_ROUTE_DENIAL",
        f"{len(denied_paths)}/{len(denied_paths)} PASS"
    )

    progress(90,"Verifying configuration and stack integrity")

    verify_owned_route(serve_config())
    verify_stack()
    verify_sources()

    record("SOURCE_MANIFEST_AFTER","139/139 PASS")
    record("FROZEN_ARTIFACT_AFTER","56/56 PASS")
    record("CHECKPOINT_UNCHANGED","PASS")
    record("LOCAL_STACK_RETAINED","PASS")

    save_json("HTTPS_HEALTH_GATE.json",{
        "status":"PASS",
        "listener":target_key,
        "path":"/health",
        "proxy":target_proxy,
        "build_fingerprint":FINGERPRINT,
        "tls_verified":True,
        "funnel_enabled":False,
        "business_routes_opened":False
    })

    exit_code = 0

except Exception as error:
    record("ERROR_TYPE",type(error).__name__)
    record("FAILED_STAGE",state["message"])

    if isinstance(error,RuntimeError):
        record("ERROR",str(error))

finally:
    if exit_code!=0 and attempted:
        progress(
            state["percent"],
            "Checking owned route rollback"
        )

        try:
            restore_historical_routes()

            record("OWNED_ROUTE_ROLLBACK","PASS")
            record("HISTORICAL_ROUTES_RESTORED",7)

        except Exception:
            record(
                "OWNED_ROUTE_ROLLBACK",
                "MANUAL_REVIEW_REQUIRED"
            )

    try:
        verify_sources()
        record("FINAL_SOURCE_INTEGRITY","PASS")
    except Exception:
        record("FINAL_SOURCE_INTEGRITY","FAIL")
        exit_code = 1

    if ownership is not None:
        try:
            verify_stack()
            record("FINAL_STACK_INTEGRITY","PASS")
        except Exception:
            record("FINAL_STACK_INTEGRITY","FAIL")
            exit_code = 1

    stop.set()
    thread.join(timeout=6)

    record("BUSINESS_ROUTES_OPENED","NO")
    record("WECHAT_CREDENTIALS_INJECTED","NO")
    record("PUBLIC_FUNNEL_ENABLED_BY_RUNNER","NO")
    record("NEW_CONTAINERS_CREATED","NO")
    record("DATABASE_ACCESSED_BY_RUNNER","NO")
    record("HEALTH_ROUTE_RETAINED",
           "YES" if exit_code==0 else "NOT_CONFIRMED")
    record("TAILNET_ACCESS_REVIEW","PENDING")
    record("REAL_WECHAT_LOGIN","PENDING")
    record("RELEASE_GATE","V1_NO_GO")

    record(
        "U9B2B_STATUS",
        "PASS" if exit_code==0 else "FAIL"
    )

    record("EXIT_CODE",exit_code)
    record("EVIDENCE_PATH",str(RUN))

    report = "\n".join(
        ["===== BTWN U9B2B R2 FINAL REPORT ====="]
        + [f"{k}: {v}" for k,v in results]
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
