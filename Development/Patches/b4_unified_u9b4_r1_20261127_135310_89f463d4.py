import copy
import hashlib
import json
import os
import shutil
import ssl
import subprocess
import threading
import time
import urllib.request
import urllib.error

from pathlib import Path
from datetime import datetime
from uuid import UUID, uuid4

ROOT = Path.cwd().resolve()

STACK = ROOT / "Testing/Runs/B4_UNIFIED_U9B3B_R2_20261127_134741_f5595212"

HTTPS = ROOT / "Testing/Runs/B4_UNIFIED_U9B2B_R2_20261127_134042_71ea1684"

PROXY_FIX = ROOT / "Testing/Runs/B4_UNIFIED_U9B3B_PROXY_FIX_R1_20261127_134734_92fd3e23"

STAGE = ROOT / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"

BASE = ROOT / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

U9A = ROOT / "Testing/Runs/B4_UNIFIED_U9A_R1_20261127_121749_886e3984"

FINGERPRINT = "0868263fdb577cd8151009676ce85cf0cddad10817d9c8b4e98c017fac55a609"

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U9B4_R1_" + STAMP)

RUN.mkdir(parents=True,exist_ok=False)

START = time.monotonic()
results = []
http_results = []
exit_code = 1

baseline = None
attempted = []

LOCAL = "http://127.0.0.1:7140"

MOUNTS = (
    "/api/v1/auth/wechat/login",
    "/api/v1/auth/logout",
    "/api/v1/couples",
    "/api/v1/decisions"
)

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

def save_json(name,value):
    (RUN/name).write_text(
        json.dumps(value,indent=2),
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
        bar = "#"*filled+"-"*(30-filled)
        elapsed = int(time.monotonic()-START)

        print(
            "\r"+(
                f"[{bar}] {p:5.1f}% | "
                f"{state['message']} | {elapsed}s"
            ).ljust(125),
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

def command(*args,timeout=30):
    result = subprocess.run(
        list(map(str,args)),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout
    )

    need(
        result.returncode==0,
        "Command failed: "+Path(args[0]).name
        +" "+str(args[1])
    )

    return result.stdout.strip()

def docker(*args):
    return command("docker",*args)

def ts_command(*args):
    return command(ts,*args,timeout=45)

def manifest(folder):
    result = {}

    for parent,dirs,files in os.walk(
        folder,followlinks=False
    ):
        for name in dirs+files:
            p = Path(parent)/name

            need(
                not p.is_symlink()
                and not (
                    getattr(
                        p.lstat(),
                        "st_file_attributes",0
                    ) & 0x400
                ),
                "Unexpected reparse point"
            )

        for name in files:
            p = Path(parent)/name

            result[
                p.relative_to(folder).as_posix()
            ] = sha(p)

    return result

def verify_source():
    source = load(
        BASE/"SOURCE_INTEGRATED_SHA256.json"
    )

    need(
        len(source)==139
        and manifest(STAGE)==source,
        "Candidate source mismatch"
    )

    frozen = manifest(U9A/"frozen_weapp")

    need(
        len(frozen)==56
        and frozen==load(U9A/"DIST_SHA256.json"),
        "Frozen artifact mismatch"
    )

    fingerprint = hashlib.sha256(
        json.dumps(
            frozen,
            sort_keys=True,
            separators=(",",":")
        ).encode()
    ).hexdigest()

    need(
        fingerprint==FINGERPRINT,
        "Build fingerprint mismatch"
    )

    need(
        command("git","rev-parse","HEAD")==CHECKPOINT,
        "Checkpoint changed"
    )

    need(
        not command(
            "git","status","--porcelain",
            "--untracked-files=no"
        ),
        "Tracked source changed"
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
        "Unexpected Docker endpoint"
    )

    ownership = load(STACK/"OWNERSHIP.json")

    need(
        ownership["build_fingerprint"]==FINGERPRINT,
        "Stack fingerprint mismatch"
    )

    nonce = ownership["nonce"]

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
            nonce
        ])

        need(
            actual==expected,
            "Owned container identity mismatch: "+role
        )

    for role in ("db","api"):
        item = ownership["containers"][role]

        bindings = json.loads(
            docker(
                "inspect","--format",
                "{{json .HostConfig.PortBindings}}",
                item["id"]
            )
        )

        need(
            not bindings,
            "Unexpected published port: "+role
        )

    proxy = ownership["containers"]["proxy"]["id"]

    bindings = json.loads(
        docker(
            "inspect","--format",
            "{{json .HostConfig.PortBindings}}",
            proxy
        )
    )

    need(
        bindings=={
            "8080/tcp":[{
                "HostIp":"127.0.0.1",
                "HostPort":"7140"
            }]
        },
        "Fixed proxy binding mismatch"
    )

    need(
        docker("port",proxy,"8080/tcp")
        =="127.0.0.1:7140",
        "Actual proxy port mismatch"
    )

    db_net = ownership["networks"]["dbnet"]["name"]
    proxy_net = ownership["networks"]["proxynet"]["name"]

    expected_networks = {
        "db":{db_net},
        "api":{db_net,proxy_net},
        "proxy":{proxy_net}
    }

    for role,expected in expected_networks.items():
        cid = ownership["containers"][role]["id"]

        networks = json.loads(
            docker(
                "inspect","--format",
                "{{json .NetworkSettings.Networks}}",
                cid
            )
        )

        need(
            set(networks)==expected,
            "Network segmentation mismatch: "+role
        )

    for role,container_roles in (
        ("dbnet",("db","api")),
        ("proxynet",("api","proxy"))
    ):
        item = ownership["networks"][role]

        actual = docker(
            "network","inspect","--format",
            '{{.Id}}|{{.Name}}|'
            '{{index .Labels "btwn.u9.nonce"}}|'
            '{{.Internal}}',
            item["id"]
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

        members = json.loads(
            docker(
                "network","inspect","--format",
                "{{json .Containers}}",
                item["id"]
            )
        ) or {}

        expected_ids = {
            ownership["containers"][r]["id"]
            for r in container_roles
        }

        need(
            set(members)==expected_ids,
            "Unexpected active network members"
        )

def config():
    obj = json.loads(
        ts_command("serve","status","--json")
    )

    need(
        isinstance(obj,dict),
        "Invalid Serve config"
    )

    return obj

def check_private_listener(obj):
    tcp = (obj.get("TCP") or {}).get("8443")

    need(
        tcp=={"HTTPS":True},
        "Unexpected HTTPS listener"
    )

    keys = [
        key for key in (obj.get("Web") or {})
        if str(key).endswith(":8443")
    ]

    need(
        keys==[listener],
        "Unexpected HTTPS host scope"
    )

    need(
        not any(
            bool(value)
            for key,value in (
                obj.get("AllowFunnel") or {}
            ).items()
            if str(key).endswith(":8443")
        ),
        "Public Funnel enabled"
    )

def expected_config(paths):
    obj = copy.deepcopy(baseline)

    handlers = obj["Web"][listener]["Handlers"]

    for path in paths:
        handlers[path] = {"Proxy":LOCAL+path}

    return obj

def verify_routes(paths):
    current = config()

    check_private_listener(current)

    need(
        current==expected_config(paths),
        "Unexpected Serve configuration change"
    )

def set_route(path,target):
    ts_command(
        "serve","--bg","--https=8443",
        "--set-path="+path,target
    )

class NoRedirect(
    urllib.request.HTTPRedirectHandler
):
    def redirect_request(
        self,req,fp,code,msg,headers,newurl
    ):
        return None

ctx = ssl.create_default_context()

ctx.minimum_version = ssl.TLSVersion.TLSv1_2

opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    urllib.request.HTTPSHandler(context=ctx),
    NoRedirect()
)

def request(base,method,path,body=None):
    headers = {}

    if body is not None:
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(
        base+path,
        data=body,
        method=method,
        headers=headers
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

def cache_ok(headers):
    expected = {
        "Cache-Control":
            "private, no-store, max-age=0",
        "Pragma":"no-cache",
        "Expires":"0",
        "Surrogate-Control":"no-store",
        "X-Accel-Buffering":"no"
    }

    return all(
        headers.get_all(key)==[value]
        for key,value in expected.items()
    ) and "X-Accel-Redirect" not in headers

def health(base):
    status,body,headers = request(
        base,"GET","/health"
    )

    need(
        status==200 and cache_ok(headers),
        "Health status or cache policy mismatch"
    )

    data = json.loads(body)

    need(
        data.get("phase")=="B4.8B-supervised"
        and data.get("release_ready") is False,
        "Unexpected health identity"
    )

    return data

def probe(base,scope,method,path,expected,
          check_cache=True):

    body = (
        b"{}"
        if method in ("POST","PATCH","PUT")
        else None
    )

    status,_,headers = request(
        base,method,path,body
    )

    cache = (
        cache_ok(headers)
        if check_cache else None
    )

    item = {
        "scope":scope,
        "method":method,
        "path":path,
        "expected_status":expected,
        "actual_status":status,
        "cache_policy":cache,
        "passed":(
            status==expected
            and cache is not False
        )
    }

    http_results.append(item)

    need(
        item["passed"],
        f"{scope} {method} {path}: "
        f"expected {expected}, got {status}, "
        f"cache={cache}"
    )

# Historical B4 regression route inventory.
# UUID is fictitious, never an actual user/couple/case ID.
u = str(UUID(int=100))

detail = "/decisions/"+u
bank = "/couples/"+u+"/love-bank"

unlink = "/couples/unlink/requests"
invite = "/couples/invites"

login = "/auth/wechat/login"
logout = "/auth/logout"

gets = [
    "/couples/me",
    "/decisions",
    "/decisions/invitations/pending",
    detail,
    detail+"/constraints",
    detail+"/outcome",
    detail+"/outcome/reviews",
    detail+"/recommendation",
    bank,
    bank+"/insights",
    bank+"/history",
    unlink+"/pending"
]

writes = [
    ("POST","/decisions"),
    ("PATCH",detail+"/proposal"),
    ("PATCH",detail+"/constraints"),
    ("POST",detail+"/invitation/respond"),
    ("POST",detail+"/recommendation"),
    ("POST",detail+"/outcome"),
    ("POST",detail+"/outcome/confirmation"),
    ("POST",detail+"/outcome/feedback"),
    ("POST",detail+"/outcome/revision")
]

accounts = [
    ("POST",path)
    for path in (
        login,logout,invite,
        invite+"/accept",
        invite+"/revoke"
    )
]

unlinks = [
    ("POST",path)
    for path in (
        unlink,
        unlink+"/"+u+"/respond",
        unlink+"/"+u+"/cancel",
        "/couples/unlink/safety-exit"
    )
]

ROUTES = [
    (
        method,
        "/api/v1"+path,
        422 if path==login else 401
    )
    for method,path in (
        [("GET",path) for path in gets]
        +writes+accounts+unlinks
    )
]

# Wrong-method and unknown-child probes.
MOUNTED_DENIALS = [
    ("GET","/api/v1/auth/wechat/login"),
    ("GET","/api/v1/auth/logout"),
    ("DELETE","/api/v1/couples/me"),
    ("GET","/api/v1/couples/unknown"),
    ("GET","/api/v1/couples/"+u+"/unknown"),
    ("DELETE","/api/v1/decisions"),
    ("GET","/api/v1"+detail+"/unknown"),
    ("DELETE","/api/v1"+detail),
    ("GET","/api/v1/couples/me/unknown"),
    ("GET","/api/v1/decisions/unknown/extra")
]

UNMOUNTED_DENIALS = [
    "/",
    "/docs",
    "/openapi.json",
    "/redoc",
    "/api/v1/unknown",
    "/api/v1/auth/unknown",
    "/api/v1/users",
    "/api/v1/admin"
]

try:
    progress(3,"Verifying previous gates and frozen source")

    prior = (
        STACK/"FINAL_REPORT.txt"
    ).read_text(encoding="utf-8-sig")

    for marker in (
        "U9B3B_STATUS: PASS",
        "SERVER_ONLY_CREDENTIAL_INJECTION: PASS",
        "LOCAL_AND_HTTPS_HEALTH: PASS",
        "EXIT_CODE: 0"
    ):
        need(marker in prior,"Credential gate missing")

    repair = load(
        PROXY_FIX/"PROXY_FIX_GATE.json"
    )

    need(
        repair["status"]=="PASS"
        and repair["fixed_port"]==7140
        and repair["restart_verified"] is True,
        "Fixed proxy repair gate missing"
    )

    need(
        len(ROUTES)==30
        and len({
            (method,path)
            for method,path,_ in ROUTES
        })==30,
        "Route inventory mismatch"
    )

    verify_source()

    record("U9B3B_GATE","PASS")
    record("FIXED_PROXY_GATE","PASS")
    record("ROUTE_INVENTORY",30)
    record("SOURCE_MANIFEST_BEFORE","139/139 PASS")
    record("FROZEN_ARTIFACT_BEFORE","56/56 PASS")

    record(
        "TAILNET_ACCESS_REVIEW",
        "USER_CONFIRMED_PRIVATE_TEST"
    )

    progress(10,"Checking current owned test stack")

    verify_stack()

    record("OWNED_TEST_STACK","PASS")
    record("FIXED_PROXY_PORT",7140)

    progress(18,"Checking private health-only HTTPS baseline")

    gate = load(HTTPS/"HTTPS_HEALTH_GATE.json")

    need(
        gate["status"]=="PASS"
        and gate["build_fingerprint"]==FINGERPRINT,
        "HTTPS gate mismatch"
    )

    listener = gate["listener"]

    REMOTE = "https://"+listener

    ts = shutil.which("tailscale") or (
        r"C:\Program Files\Tailscale\tailscale.exe"
    )

    status = json.loads(
        ts_command("status","--json")
    )

    need(
        status.get("BackendState")=="Running"
        and status.get("Self",{}).get("Online") is True
        and (
            status["Self"]["DNSName"].rstrip(".")
            +":8443"
        ).lower()==listener.lower(),
        "Tailscale identity or connection mismatch"
    )

    baseline = config()

    check_private_listener(baseline)

    need(
        baseline["Web"][listener]["Handlers"]=={
            "/health":{"Proxy":LOCAL+"/health"}
        },
        "Expected health-only baseline missing"
    )

    need(
        health(LOCAL)==health(REMOTE),
        "Initial health mismatch"
    )

    save_json(
        "BASELINE_CONFIG_FINGERPRINT.json",
        {
            "sha256":hashlib.sha256(
                json.dumps(
                    baseline,
                    sort_keys=True,
                    separators=(",",":")
                ).encode()
            ).hexdigest()
        }
    )

    record("INITIAL_HEALTH_ONLY_ROUTING","PASS")
    record("PUBLIC_FUNNEL_BEFORE","DISABLED")
    record("INITIAL_LOCAL_AND_HTTPS_HEALTH","PASS")

    progress(25,"Validating local API authorization contracts")

    for index,(method,path,expected) in enumerate(
        ROUTES,1
    ):
        probe(
            LOCAL,"LOCAL",
            method,path,expected
        )

        progress(
            25+index/30*15,
            f"Local API contracts: {index}/30"
        )

    record("LOCAL_API_CONTRACTS","30/30 PASS")

    for method,path in MOUNTED_DENIALS:
        probe(
            LOCAL,"LOCAL_DENIAL",
            method,path,404
        )

    record(
        "LOCAL_WRONG_METHOD_AND_PATH_DENIAL",
        f"{len(MOUNTED_DENIALS)}/"
        f"{len(MOUNTED_DENIALS)} PASS"
    )

    progress(42,"Opening limited private business routes")

    opened = []

    for index,path in enumerate(MOUNTS,1):
        verify_routes(opened)

        # Track attempts before changing configuration
        # so partial command failures can be rolled back.
        attempted.append(path)

        set_route(path,LOCAL+path)

        opened.append(path)

        verify_routes(opened)

        matching = [
            item for item in ROUTES
            if item[1]==path
            or item[1].startswith(path+"/")
        ]

        for method,endpoint,expected in matching:
            probe(
                REMOTE,"HTTPS",
                method,endpoint,expected
            )

        progress(
            42+index*9,
            f"Private route mounts verified: {index}/4"
        )

    verified = [
        item for item in http_results
        if item["scope"]=="HTTPS"
    ]

    need(
        len(verified)==30
        and all(item["passed"] for item in verified),
        "HTTPS route coverage incomplete"
    )

    record("PRIVATE_BUSINESS_MOUNTS","4/4 PASS")
    record("HTTPS_API_CONTRACTS","30/30 PASS")
    record("HTTPS_EMPTY_LOGIN_REJECTED",422)
    record("HTTPS_UNAUTHENTICATED_API_DENIAL","29/29 PASS")
    record("HTTPS_API_CACHE_POLICY","30/30 PASS")

    progress(80,"Checking HTTPS wrong methods and unknown paths")

    for index,(method,path) in enumerate(
        MOUNTED_DENIALS,1
    ):
        probe(
            REMOTE,"HTTPS_MOUNTED_DENIAL",
            method,path,404
        )

        progress(
            80+index/len(MOUNTED_DENIALS)*6,
            f"HTTPS mounted denials: "
            f"{index}/{len(MOUNTED_DENIALS)}"
        )

    record(
        "HTTPS_WRONG_METHOD_AND_PATH_DENIAL",
        f"{len(MOUNTED_DENIALS)}/"
        f"{len(MOUNTED_DENIALS)} PASS"
    )

    progress(87,"Checking unrelated unmounted endpoints")

    for path in UNMOUNTED_DENIALS:
        probe(
            REMOTE,"HTTPS_UNMOUNTED_DENIAL",
            "GET",path,404,
            check_cache=False
        )

    record(
        "HTTPS_UNMOUNTED_ROUTE_DENIAL",
        f"{len(UNMOUNTED_DENIALS)}/"
        f"{len(UNMOUNTED_DENIALS)} PASS"
    )

    progress(94,"Checking final stack and source integrity")

    verify_routes(list(MOUNTS))
    verify_stack()
    verify_source()

    need(
        health(LOCAL)==health(REMOTE),
        "Final health mismatch"
    )

    record("FINAL_LOCAL_AND_HTTPS_HEALTH","PASS")
    record("PUBLIC_FUNNEL_AFTER","DISABLED")
    record("UNRELATED_SERVE_CONFIG_UNCHANGED","PASS")
    record("NETWORK_SEGMENTATION","PASS")
    record("SOURCE_MANIFEST_AFTER","139/139 PASS")
    record("FROZEN_ARTIFACT_AFTER","56/56 PASS")
    record("CHECKPOINT_UNCHANGED","PASS")

    save_json(
        "U9_GATE.json",
        {
            "status":"PASS",
            "build_fingerprint":FINGERPRINT,
            "fixed_proxy_port":7140,
            "https_health":True,
            "business_mounts":list(MOUNTS),
            "http_contracts":30,
            "public_funnel":False,
            "tailnet_access_review":
                "USER_CONFIRMED_PRIVATE_TEST",
            "real_wechat_login_verified":False,
            "simulator_verified":False,
            "real_devices_verified":False,
            "release_ready":False
        }
    )

    exit_code = 0

except (Exception,KeyboardInterrupt) as error:
    record("FAILED_STAGE",state["message"])
    record("ERROR_TYPE",type(error).__name__)

    if isinstance(error,RuntimeError):
        record("ERROR",str(error))

finally:
    if exit_code!=0 and attempted:
        progress(
            state["percent"],
            "Rolling back newly attempted private routes"
        )

        try:
            current = config()

            check_private_listener(current)

            handlers = current["Web"][listener]["Handlers"]

            added = [
                path for path in attempted
                if path in handlers
            ]

            # Refuse to overwrite unrelated changes.
            verify_routes(added)

            for path in reversed(added):
                verify_routes(added)

                set_route(path,"off")

                added.remove(path)

                verify_routes(added)

            verify_routes([])

            need(
                health(LOCAL)==health(REMOTE),
                "Rollback health verification failed"
            )

            record("ROUTE_ROLLBACK","PASS")

        except Exception as rollback_error:
            record(
                "ROUTE_ROLLBACK",
                "MANUAL_REVIEW_REQUIRED"
            )

            record(
                "ROLLBACK_ERROR_TYPE",
                type(rollback_error).__name__
            )

            if isinstance(
                rollback_error,RuntimeError
            ):
                record(
                    "ROLLBACK_ERROR",
                    str(rollback_error)
                )

    save_json(
        "HTTP_CONTRACT_RESULTS.json",
        http_results
    )

    stop.set()
    thread.join(timeout=6)

    record(
        "HTTP_CONTRACT_PROBES_PASSED",
        sum(
            item["passed"]
            for item in http_results
        )
    )

    record(
        "HTTP_CONTRACT_PROBES_TOTAL",
        len(http_results)
    )

    record(
        "BUSINESS_ROUTES_RETAINED",
        "YES" if exit_code==0 else "NOT_CONFIRMED"
    )

    record("REAL_WECHAT_CODES_SUBMITTED","NO")
    record("AUTHENTICATED_BUSINESS_MUTATIONS","NO")
    record("CREDENTIAL_VALUES_READ_BY_RUNNER","NO")
    record("CONTAINERS_RESTARTED","NO")
    record("DATABASE_MIGRATIONS_REPEATED","NO")
    record("PRODUCTION_DEPLOYMENT","NO")
    record("REAL_WECHAT_LOGIN","PENDING_U10")
    record("SIMULATOR_ACCEPTANCE","PENDING_U10")
    record("REAL_DEVICE_ACCEPTANCE","PENDING_U11")

    record(
        "U9B4_STATUS",
        "PASS" if exit_code==0 else "FAIL"
    )

    record(
        "U9_INTEGRATION_GATE",
        "PASS" if exit_code==0 else "PENDING"
    )

    record(
        "B4_COMPLETED_TASKS",
        "9/13" if exit_code==0 else "8/13"
    )

    record("RELEASE_GATE","V1_NO_GO")
    record("ELAPSED_SECONDS",round(time.monotonic()-START,2))
    record("EXIT_CODE",exit_code)
    record("EVIDENCE_PATH",str(RUN))

    report = "\n".join(
        ["===== BTWN U9B4 FINAL REPORT ====="]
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
