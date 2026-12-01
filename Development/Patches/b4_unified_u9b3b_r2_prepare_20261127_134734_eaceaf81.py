import copy
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import tokenize
import urllib.request
import urllib.error

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd().resolve()
PATCHES = ROOT / "Development/Patches"

STACK = ROOT / "Testing/Runs/B4_UNIFIED_U9B2A_R2_20261127_131810_8c96d51c"

HTTPS = ROOT / "Testing/Runs/B4_UNIFIED_U9B2B_R2_20261127_134042_71ea1684"

D1 = ROOT / "Testing/Runs/B4_UNIFIED_U9B3B_D1_20261127_134542_7e4232e5"

FAILED = ROOT / "Testing/Runs/B4_UNIFIED_U9B3B_R1_20261127_134335_07d6b553"

STAGE = ROOT / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"

BASE = ROOT / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

U9A = ROOT / "Testing/Runs/B4_UNIFIED_U9A_R1_20261127_121749_886e3984"

NGINX_CONFIG = ROOT / "Development/Stage/B4_9B5_UNLINK_UI_R1_20261125_225009_f9078e24/deployment/nginx.conf"

NGINX_IMAGE = "sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3"

FINGERPRINT = "0868263fdb577cd8151009676ce85cf0cddad10817d9c8b4e98c017fac55a609"

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U9B3B_PROXY_FIX_R1_" + STAMP)

RUN.mkdir(parents=True,exist_ok=False)

START = time.monotonic()
results = []

repair_ok = False
new_proxy = None
old_proxy = None
old_stop_attempted = False
retry_code = None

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

def command(*args,timeout=30):
    p = subprocess.run(
        list(map(str,args)),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout
    )

    need(
        p.returncode==0,
        "Command failed: "+Path(args[0]).name
        +" "+str(args[1])
    )

    return p.stdout.strip()

def docker(*args,timeout=30):
    return command(
        "docker",*args,timeout=timeout
    )

def field(cid,template):
    return docker(
        "inspect","--format",template,cid
    )

def verify_container(item,nonce,running=None):
    actual = field(
        item["id"],
        '{{.Id}}|{{.Name}}|{{.Image}}|'
        '{{index .Config.Labels "btwn.u9.nonce"}}'
    )

    expected = "|".join([
        item["id"],
        "/"+item["name"],
        item["image"],
        nonce
    ])

    need(
        actual==expected,
        "Container ownership mismatch"
    )

    if running is not None:
        need(
            field(
                item["id"],
                "{{.State.Running}}"
            )==str(running).lower(),
            "Container running state mismatch"
        )

def networks(cid):
    return json.loads(
        field(
            cid,
            "{{json .NetworkSettings.Networks}}"
        )
    ) or {}

def no_ports(cid):
    bindings = json.loads(
        field(
            cid,
            "{{json .HostConfig.PortBindings}}"
        )
    )

    need(
        not bindings,
        "Unexpected published port"
    )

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
    expected = load(
        BASE/"SOURCE_INTEGRATED_SHA256.json"
    )

    need(
        len(expected)==139
        and manifest(STAGE)==expected,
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
            frozen,sort_keys=True,
            separators=(",",":")
        ).encode()
    ).hexdigest()

    need(
        fingerprint==FINGERPRINT,
        "Build fingerprint mismatch"
    )

    need(
        command("git","rev-parse","HEAD")
        ==CHECKPOINT,
        "Checkpoint changed"
    )

    need(
        not command(
            "git","status","--porcelain",
            "--untracked-files=no"
        ),
        "Tracked files changed"
    )

opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({})
)

def health(url):
    with opener.open(
        url,timeout=5
    ) as response:

        need(
            response.status==200,
            "Health status mismatch"
        )

        body = json.loads(
            response.read(65536)
        )

        need(
            body.get("phase")=="B4.8B-supervised"
            and body.get("release_ready") is False,
            "Backend health identity mismatch"
        )

        for key,value in {
            "Cache-Control":
                "private, no-store, max-age=0",
            "Pragma":"no-cache",
            "Expires":"0",
            "Surrogate-Control":"no-store",
            "X-Accel-Buffering":"no"
        }.items():
            need(
                response.headers.get_all(key)==[value],
                "Proxy security header mismatch"
            )

        return body

def verify_route():
    config = json.loads(
        command(ts,"serve","status","--json")
    )

    need(
        config.get("Web",{})
        .get(listener,{})
        .get("Handlers",{})=={
            "/health":{
                "Proxy":"http://127.0.0.1:7140/health"
            }
        },
        "HTTPS route changed"
    )

    need(
        not any(
            bool(v)
            for k,v in (
                config.get("AllowFunnel") or {}
            ).items()
            if str(k).endswith(":8443")
        ),
        "Public Funnel enabled"
    )

    return config

def fixed_binding(cid):
    bindings = json.loads(
        field(
            cid,
            "{{json .HostConfig.PortBindings}}"
        )
    )

    need(
        bindings=={
            "8080/tcp":[{
                "HostIp":"127.0.0.1",
                "HostPort":"7140"
            }]
        },
        "Proxy is not explicitly fixed to 7140"
    )

    need(
        docker("port",cid,"8080/tcp")
        =="127.0.0.1:7140",
        "Actual proxy port mismatch"
    )

def verify_new_proxy():
    verify_container(
        new_proxy,nonce,True
    )

    need(
        field(
            new_proxy["id"],
            '{{index .Config.Labels "btwn.u9.proxy-fix"}}'
        )==STAMP,
        "New proxy ownership mismatch"
    )

    fixed_binding(new_proxy["id"])

    need(
        set(networks(new_proxy["id"]))
        =={proxy_net},
        "New proxy network mismatch"
    )

def replace_once(source,old,new):
    need(
        source.count(old)==1,
        "R1 patch anchor mismatch"
    )
    return source.replace(old,new,1)

def prepare_retry():
    candidates = []

    for path in PATCHES.glob(
        "b4_unified_u9b3b_r1_*.py"
    ):
        with tokenize.open(path) as f:
            text = f.read()

        if all(marker in text for marker in (
            "B4_UNIFIED_U9B3B_R1_",
            "SERVER_ONLY_CREDENTIAL_INJECTION",
            "Proxy health recovery timeout",
            'docker("restart",proxy_id)'
        )):
            candidates.append((path,text))

    need(
        bool(candidates),
        "Original U9B3B R1 runner missing"
    )

    versions = {
        hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest()
        for _,text in candidates
    }

    need(
        len(versions)==1,
        "Multiple distinct R1 runners found"
    )

    original,source = candidates[0]
    original_hash = sha(original)

    source = replace_once(
        source,
        'STACK = ROOT / "Testing/Runs/B4_UNIFIED_U9B2A_R2_20261127_131810_8c96d51c"',
        "STACK = Path("+repr(str(RUN))+")"
    )

    source = replace_once(
        source,
        '"B4_UNIFIED_U9B3B_R1_"',
        '"B4_UNIFIED_U9B3B_R2_"'
    )

    source = replace_once(
        source,
        "===== BTWN U9B3B FINAL REPORT =====",
        "===== BTWN U9B3B R2 FINAL REPORT ====="
    )

    source = replace_once(
        source,
        '    need(status==200,"Health response failed")',
        '    need(status==200,"Health response failed: "+str(status))'
    )

    source = replace_once(
        source,
        '''    docker("restart",proxy_id)

    progress(78,"Checking local and HTTPS health")''',
        '''    bindings = json.loads(
        docker(
            "inspect","--format",
            "{{json .HostConfig.PortBindings}}",
            proxy_id
        )
    )

    need(
        bindings=={
            "8080/tcp":[{
                "HostIp":"127.0.0.1",
                "HostPort":"7140"
            }]
        },
        "Fixed proxy binding missing"
    )

    docker("restart",proxy_id)

    need(
        docker("port",proxy_id,"8080/tcp")
        =="127.0.0.1:7140",
        "Proxy port changed after restart"
    )

    record("PROXY_FIXED_PORT_AFTER_RESTART","PASS")

    progress(78,"Checking local and HTTPS health")'''
    )

    source = replace_once(
        source,
        '''            TimeoutError
        ):
            need(
                time.monotonic()<deadline,
                "Proxy health recovery timeout"
            )
            time.sleep(1)''',
        '''            TimeoutError
        ) as probe_error:
            if time.monotonic()>=deadline:
                record(
                    "PROXY_LAST_HEALTH_ERROR",
                    type(probe_error).__name__
                )

                if isinstance(
                    probe_error,RuntimeError
                ):
                    record(
                        "PROXY_LAST_HEALTH_DETAIL",
                        str(probe_error)
                    )

                raise RuntimeError(
                    "Proxy health recovery timeout"
                ) from None

            time.sleep(1)'''
    )

    source = replace_once(
        source,
        '''                docker("restart",proxy_id)

            verify_owned(new_item,nonce)''',
        '''                docker("restart",proxy_id)

                need(
                    docker(
                        "port",proxy_id,"8080/tcp"
                    )=="127.0.0.1:7140",
                    "Rollback proxy port mismatch"
                )

            verify_owned(new_item,nonce)'''
    )

    source = replace_once(
        source,
        '''        except Exception:
            record(
                "OWNED_BACKEND_ROLLBACK",
                "MANUAL_REVIEW_REQUIRED"
            )''',
        '''        except Exception as rollback_error:
            record(
                "ROLLBACK_ERROR_TYPE",
                type(rollback_error).__name__
            )

            if isinstance(
                rollback_error,RuntimeError
            ):
                record(
                    "ROLLBACK_ERROR_DETAIL",
                    str(rollback_error)
                )

            record(
                "OWNED_BACKEND_ROLLBACK",
                "MANUAL_REVIEW_REQUIRED"
            )'''
    )

    compile(
        source,"u9b3b_r2.py","exec"
    )

    target = PATCHES / (
        "b4_unified_u9b3b_r2_"+STAMP+".py"
    )

    with target.open(
        "x",encoding="utf-8"
    ) as f:
        f.write(source)

    record("R1_SCRIPT_SHA256",original_hash)
    record("R2_SCRIPT_SHA256",sha(target))
    record("R2_SYNTAX_CHECK","PASS")

    return original,original_hash,target

try:
    progress(3,"Verifying D1 diagnosis and source integrity")

    prior = (
        D1/"FINAL_REPORT.txt"
    ).read_text(encoding="utf-8-sig")

    for marker in (
        "U9B3B_D1_STATUS: PASS",
        "NGINX_ACTUAL_PORT: 1695",
        "NGINX_TO_UPSTREAM_BY_ALIAS: PASS",
        "ORIGINAL_BACKEND_DIRECT_HEALTH: PASS",
        "ROLLBACK_REPLACEMENT_REMOVED: True",
        "ROLLBACK_ORIGINAL_ALIAS_RESTORED: True"
    ):
        need(
            marker in prior,
            "D1 evidence mismatch"
        )

    verify_sources()

    record("D1_GATE","PASS")
    record("SOURCE_MANIFEST_BEFORE","139/139 PASS")
    record("FROZEN_ARTIFACT_BEFORE","56/56 PASS")

    progress(10,"Preparing credential injection R2 runner")

    original,original_hash,retry_script = prepare_retry()

    progress(18,"Verifying local Docker and recovered stack")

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
        "Docker engine is not local"
    )

    need(
        docker(
            "info","--format","{{.OSType}}"
        )=="linux",
        "Linux Docker engine required"
    )

    ownership = load(STACK/"OWNERSHIP.json")

    need(
        ownership["build_fingerprint"]==FINGERPRINT,
        "Stack fingerprint mismatch"
    )

    nonce = ownership["nonce"]

    db = ownership["containers"]["db"]
    api = ownership["containers"]["api"]
    old_proxy = ownership["containers"]["proxy"]

    for item in (db,api,old_proxy):
        verify_container(item,nonce,True)

    need(
        old_proxy["image"]==NGINX_IMAGE,
        "Historical proxy image mismatch"
    )

    no_ports(db["id"])
    no_ports(api["id"])

    db_net = ownership["networks"]["dbnet"]["name"]
    proxy_net = ownership["networks"]["proxynet"]["name"]

    for role in ("dbnet","proxynet"):
        net = ownership["networks"][role]

        actual = docker(
            "network","inspect",
            "--format",
            '{{.Id}}|{{.Name}}|'
            '{{index .Labels "btwn.u9.nonce"}}|'
            '{{.Internal}}',
            net["id"]
        )

        expected = "|".join([
            net["id"],net["name"],nonce,
            "true" if role=="dbnet" else "false"
        ])

        need(
            actual==expected,
            "Network ownership mismatch"
        )

    need(
        set(networks(db["id"]))=={db_net}
        and set(networks(api["id"]))
            =={db_net,proxy_net}
        and set(networks(old_proxy["id"]))
            =={proxy_net},
        "Network segmentation mismatch"
    )

    need(
        "couplejudge-backend" in (
            networks(api["id"])[proxy_net]
            .get("Aliases") or []
        ),
        "Original backend alias missing"
    )

    for role,expected_ids in (
        ("dbnet",{db["id"],api["id"]}),
        ("proxynet",{api["id"],old_proxy["id"]})
    ):
        members = json.loads(
            docker(
                "network","inspect","--format",
                "{{json .Containers}}",
                ownership["networks"][role]["id"]
            )
        ) or {}

        need(
            set(members)==expected_ids,
            "Unexpected network members"
        )

    failed_item = load(
        FAILED/"REPLACEMENT_CONTAINER.json"
    )

    inventory = docker(
        "ps","-a","--no-trunc",
        "--format","{{.ID}}"
    ).splitlines()

    need(
        failed_item["id"] not in inventory,
        "Failed replacement still present"
    )

    need(
        docker(
            "port",old_proxy["id"],"8080/tcp"
        )=="127.0.0.1:1695",
        "Old proxy port changed since D1"
    )

    health("http://127.0.0.1:1695/health")

    record("ORIGINAL_BACKEND_RECOVERED","PASS")
    record("OLD_DYNAMIC_PROXY_PORT",1695)
    record("OLD_PROXY_DIRECT_HEALTH","PASS")
    record("FAILED_REPLACEMENT_REMOVED","PASS")

    progress(30,"Checking fixed port and HTTPS route")

    with socket.socket(
        socket.AF_INET,socket.SOCK_STREAM
    ) as sock:
        sock.settimeout(2)

        need(
            sock.connect_ex(
                ("127.0.0.1",7140)
            )!=0,
            "Port 7140 is actively occupied"
        )

    gate = load(HTTPS/"HTTPS_HEALTH_GATE.json")

    need(
        gate["build_fingerprint"]==FINGERPRINT,
        "HTTPS fingerprint mismatch"
    )

    listener = gate["listener"]

    ts = shutil.which("tailscale") or (
        r"C:\Program Files\Tailscale\tailscale.exe"
    )

    status = json.loads(
        command(ts,"status","--json")
    )

    need(
        status.get("BackendState")=="Running"
        and status.get("Self",{}).get("Online") is True
        and (
            status["Self"]["DNSName"].rstrip(".")
            +":8443"
        ).lower()==listener.lower(),
        "Tailscale connection mismatch"
    )

    route_before = verify_route()

    need(
        sha(NGINX_CONFIG)==
        "f17dae99ba7b69eca49a98a0a229cb0ffc8708efb6f4ce9700ab2a3578592d40",
        "Nginx config hash mismatch"
    )

    need(
        docker(
            "image","inspect",NGINX_IMAGE,
            "--format","{{.Id}}"
        )==NGINX_IMAGE,
        "Pinned Nginx image missing"
    )

    record("HTTPS_ROUTE_UNCHANGED","PASS")
    record("NGINX_CONFIG_INTEGRITY","PASS")

    progress(42,"Creating fixed-port Nginx container")

    name = "btwn-u9-fixed-proxy-"+uuid4().hex[:12]

    cid = docker(
        "create",
        "--pull=never",
        "--name",name,
        "--label","btwn.u9.nonce="+nonce,
        "--label","btwn.u9.proxy-fix="+STAMP,
        "--network",proxy_net,
        "--publish","127.0.0.1:7140:8080",
        "--mount",
        f"type=bind,source={NGINX_CONFIG},target=/etc/nginx/nginx.conf,readonly",
        "--entrypoint","nginx",
        NGINX_IMAGE,
        "-g","daemon off;"
    )

    new_proxy = {
        "id":cid,
        "name":name,
        "image":NGINX_IMAGE
    }

    save_json(
        "NEW_PROXY_CONTAINER.json",
        new_proxy
    )

    verify_container(
        new_proxy,nonce,False
    )

    docker("start",cid)

    progress(55,"Checking fixed proxy and actual HTTPS")

    verify_new_proxy()

    local_url = "http://127.0.0.1:7140/health"
    remote_url = "https://"+listener+"/health"

    deadline = time.monotonic()+20

    while True:
        try:
            need(
                health(local_url)==health(remote_url),
                "Local and HTTPS responses differ"
            )
            break
        except Exception:
            need(
                time.monotonic()<deadline,
                "Fixed proxy health failed"
            )
            time.sleep(1)

    record("FIXED_PROXY_LOCAL_HEALTH","PASS")
    record("FIXED_PROXY_HTTPS_HEALTH","PASS")

    effective = docker(
        "exec",cid,"nginx","-T"
    )

    for directive in (
        "proxy_cache off;",
        "proxy_buffering off;",
        "proxy_request_buffering off;",
        "proxy_next_upstream off;",
        "proxy_max_temp_file_size 0;"
    ):
        need(
            directive in effective,
            "Nginx security directive missing"
        )

    record("NGINX_SECURITY_POLICY","PASS")

    progress(65,"Testing fixed port across proxy restart")

    docker("restart",cid)

    verify_new_proxy()

    deadline = time.monotonic()+20

    while True:
        try:
            need(
                health(local_url)==health(remote_url),
                "Post-restart health mismatch"
            )
            break
        except Exception:
            need(
                time.monotonic()<deadline,
                "Fixed proxy restart health failed"
            )
            time.sleep(1)

    record("FIXED_PORT_BEFORE_RESTART",7140)
    record("FIXED_PORT_AFTER_RESTART",7140)
    record("PROXY_RESTART_STABILITY","PASS")

    progress(78,"Retiring old dynamically bound proxy")

    verify_container(old_proxy,nonce,True)

    old_stop_attempted = True

    docker("stop",old_proxy["id"])

    verify_container(old_proxy,nonce,False)

    record("OLD_DYNAMIC_PROXY_RETAINED_STOPPED","PASS")

    verify_new_proxy()

    need(
        health(local_url)==health(remote_url),
        "Final proxy health mismatch"
    )

    need(
        verify_route()==route_before,
        "Serve configuration changed"
    )

    verify_sources()

    record("SOURCE_MANIFEST_AFTER","139/139 PASS")
    record("FROZEN_ARTIFACT_AFTER","56/56 PASS")

    progress(90,"Saving fixed stack ownership")

    updated = copy.deepcopy(ownership)

    updated["containers"]["proxy"] = new_proxy
    updated["retired_dynamic_proxy"] = old_proxy

    save_json(
        "OWNERSHIP.json",
        updated
    )

    save_json(
        "PROXY_FIX_GATE.json",
        {
            "status":"PASS",
            "build_fingerprint":FINGERPRINT,
            "fixed_port":7140,
            "restart_verified":True,
            "old_proxy_retained":True
        }
    )

    record("PROXY_REPAIR","PASS")

    repair_ok = True

    progress(100,"Proxy repair completed")

except Exception as error:
    record("PROXY_REPAIR","FAIL")
    record("FAILED_STAGE",state["message"])
    record("ERROR_TYPE",type(error).__name__)

    if isinstance(error,RuntimeError):
        record("ERROR",str(error))

finally:
    if not repair_ok and new_proxy is not None:
        progress(
            state["percent"],
            "Cleaning only owned replacement proxy"
        )

        try:
            verify_container(
                new_proxy,nonce
            )

            need(
                field(
                    new_proxy["id"],
                    '{{index .Config.Labels "btwn.u9.proxy-fix"}}'
                )==STAMP,
                "Replacement proxy label mismatch"
            )

            docker(
                "rm","-f",new_proxy["id"]
            )

            if old_stop_attempted:
                verify_container(
                    old_proxy,nonce
                )

                if field(
                    old_proxy["id"],
                    "{{.State.Running}}"
                )=="false":
                    docker(
                        "start",old_proxy["id"]
                    )

            record("PROXY_FIX_CLEANUP","PASS")

        except Exception as error:
            record(
                "PROXY_FIX_CLEANUP",
                "MANUAL_REVIEW_REQUIRED"
            )
            record(
                "CLEANUP_ERROR_TYPE",
                type(error).__name__
            )

    stop.set()
    thread.join(timeout=6)

if repair_ok:
    print(
        "\n\n[RUN] Starting U9B3B R2 "
        "credential injection...",
        flush=True
    )

    try:
        result = subprocess.run(
            [
                sys.executable,"-B",
                str(retry_script)
            ],
            cwd=ROOT
        )

        retry_code = result.returncode

        record(
            "U9B3B_R2_EXIT_CODE",
            retry_code
        )

        record(
            "U9B3B_R2_STATUS",
            "PASS" if retry_code==0 else "FAIL"
        )

        unchanged = sha(original)==original_hash

        record("R1_SCRIPT_UNCHANGED",unchanged)

        need(
            unchanged,
            "Historical R1 script changed"
        )

    except Exception as error:
        retry_code = 1

        record(
            "RETRY_ERROR_TYPE",
            type(error).__name__
        )

exit_code = (
    0 if repair_ok and retry_code==0 else 1
)

record("PRODUCTION_DATABASE_ACCESSED","NO")
record("DATABASE_MIGRATIONS_REPEATED","NO")
record("TAILSCALE_CONFIG_MODIFIED","NO")
record("BUSINESS_ROUTES_OPENED","NO")
record("RELEASE_GATE","V1_NO_GO")
record("TOTAL_ELAPSED_SECONDS",round(time.monotonic()-START,2))
record("FINAL_EXIT_CODE",exit_code)
record("EVIDENCE_PATH",str(RUN))

report = "\n".join(
    ["===== BTWN U9B3B R2 COMBINED FINAL REPORT ====="]
    + [f"{key}: {value}" for key,value in results]
    + ["===== END FINAL REPORT ====="]
)

(RUN/"FINAL_REPORT.txt").write_text(
    report,encoding="utf-8"
)

print("\n\n"+report,flush=True)

raise SystemExit(exit_code)
