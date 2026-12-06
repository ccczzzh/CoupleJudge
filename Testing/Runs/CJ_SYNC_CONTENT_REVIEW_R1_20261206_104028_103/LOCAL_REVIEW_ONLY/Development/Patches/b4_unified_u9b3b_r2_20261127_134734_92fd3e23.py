import copy
import hashlib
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
from urllib.parse import urlsplit
from uuid import uuid4

ROOT = Path.cwd().resolve()

STACK = Path('E:\\Code\\Unity Hub\\Code\\CoupleJudge\\Testing\\Runs\\B4_UNIFIED_U9B3B_PROXY_FIX_R1_20261127_134734_92fd3e23')

HTTPS = ROOT / "Testing/Runs/B4_UNIFIED_U9B2B_R2_20261127_134042_71ea1684"

PREFLIGHT = ROOT / "Testing/Runs/B4_UNIFIED_U9B3A_R1_20261127_134205_125eb181"

STAGE = ROOT / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"

BASE = ROOT / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

U9A = ROOT / "Testing/Runs/B4_UNIFIED_U9A_R1_20261127_121749_886e3984"

IMAGE = "sha256:902451100580c2614a487eaeac218ef0f84fec4f03b6f8dfef5ef325c0825dc0"

FINGERPRINT = "0868263fdb577cd8151009676ce85cf0cddad10817d9c8b4e98c017fac55a609"

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U9B3B_R2_" + STAMP)

RUN.mkdir(parents=True,exist_ok=False)

START = time.monotonic()
results = []
exit_code = 1

state = {"percent":0,"message":"Initializing"}
lock = threading.Lock()
stop = threading.Event()

new_id = None
old_id = None
old_disconnected = False
old_stopped = False
new_connected = False

def record(key,value):
    results.append((key,value))

def need(ok,message):
    if not ok:
        raise RuntimeError(message)

def read_json(path):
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
        bar = "#"*int(30*p/100)
        bar += "-"*(30-len(bar))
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

def command(args,timeout=30,env=None):
    result = subprocess.run(
        list(map(str,args)),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env
    )

    need(
        result.returncode==0,
        "Command failed: "+Path(args[0]).name
        +" "+str(args[1])
    )

    return result.stdout.strip()

def docker(*args,timeout=30,env=None):
    return command(
        ["docker",*args],
        timeout=timeout,env=env
    )

def inspect(cid):
    return json.loads(
        docker("inspect",cid)
    )[0]

def verify_owned(item,nonce,running=None):
    data = inspect(item["id"])

    need(
        data["Id"]==item["id"]
        and data["Name"]=="/"+item["name"]
        and data["Image"]==item["image"]
        and data["Config"]["Labels"].get(
            "btwn.u9.nonce"
        )==nonce,
        "Owned container identity mismatch"
    )

    if running is not None:
        need(
            data["State"]["Running"]==running,
            "Owned container running state mismatch"
        )

    return data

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
        and dist==read_json(
            U9A/"DIST_SHA256.json"
        ),
        "Frozen artifact mismatch"
    )

    fingerprint = hashlib.sha256(
        json.dumps(
            dist,sort_keys=True,
            separators=(",",":")
        ).encode()
    ).hexdigest()

    need(
        fingerprint==FINGERPRINT,
        "Build fingerprint mismatch"
    )

    need(
        command([
            "git","rev-parse","HEAD"
        ])==CHECKPOINT,
        "Checkpoint mismatch"
    )

    need(
        not command([
            "git","status","--porcelain",
            "--untracked-files=no"
        ]),
        "Tracked source changed"
    )

    return expected

def env_map(data):
    result = {}

    for entry in data["Config"].get("Env",[]):
        key,value = entry.split("=",1)
        result[key] = value

    return result

def no_published_ports(data):
    need(
        not (
            data["HostConfig"].get("PortBindings") or {}
        )
        and not any(
            (
                data["NetworkSettings"].get("Ports") or {}
            ).values()
        ),
        "Unexpected published port"
    )

opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({})
)

def request(url,method="GET",body=None):
    headers = {}

    if body is not None:
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(
        url,data=body,method=method,headers=headers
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

def health(url):
    status,body,headers = request(url)

    need(status==200,"Health response failed: "+str(status))

    data = json.loads(body)

    need(
        data.get("phase")=="B4.8B-supervised"
        and data.get("release_ready") is False,
        "Unexpected backend health identity"
    )

    return data

def verify_route():
    config = json.loads(
        command([
            ts,"serve","status","--json"
        ])
    )

    handlers = (
        config.get("Web",{})
        .get(listener,{})
        .get("Handlers",{})
    )

    need(
        handlers=={
            "/health":{
                "Proxy":"http://127.0.0.1:7140/health"
            }
        },
        "Health-only HTTPS route changed"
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

try:
    progress(3,"Verifying prior gates and frozen source")

    prior = (
        PREFLIGHT/"FINAL_REPORT.txt"
    ).read_text(encoding="utf-8-sig")

    for marker in (
        "U9B3A_STATUS: PASS",
        "FROZEN_APPID_MATCH: PASS",
        "WECHAT_CONFIG_GIT_IGNORED: PASS",
        "EXIT_CODE: 0"
    ):
        need(marker in prior,"U9B3A gate missing")

    expected_source = verify_source()

    record("U9B3A_GATE","PASS")
    record("SOURCE_MANIFEST_BEFORE","139/139 PASS")
    record("FROZEN_ARTIFACT_BEFORE","56/56 PASS")

    progress(12,"Verifying local Docker and owned stack")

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

    ownership = read_json(STACK/"OWNERSHIP.json")

    need(
        ownership["build_fingerprint"]==FINGERPRINT,
        "Ownership fingerprint mismatch"
    )

    nonce = ownership["nonce"]

    db_item = ownership["containers"]["db"]
    old_item = ownership["containers"]["api"]
    proxy_item = ownership["containers"]["proxy"]

    db_info = verify_owned(db_item,nonce,True)
    old_info = verify_owned(old_item,nonce,True)
    proxy_info = verify_owned(proxy_item,nonce,True)

    old_id = old_item["id"]
    proxy_id = proxy_item["id"]

    need(
        old_info["Image"]==IMAGE,
        "Unexpected backend image"
    )

    no_published_ports(db_info)
    no_published_ports(old_info)

    db_net = ownership["networks"]["dbnet"]["name"]
    proxy_net = ownership["networks"]["proxynet"]["name"]

    for role in ("dbnet","proxynet"):
        item = ownership["networks"][role]

        data = json.loads(
            docker("network","inspect",item["id"])
        )[0]

        need(
            data["Name"]==item["name"]
            and data["Labels"].get(
                "btwn.u9.nonce"
            )==nonce
            and data["Internal"]==(role=="dbnet"),
            "Network ownership mismatch"
        )

    need(
        set(db_info["NetworkSettings"]["Networks"])
        =={db_net},
        "Database network isolation mismatch"
    )

    need(
        set(old_info["NetworkSettings"]["Networks"])
        =={db_net,proxy_net},
        "Backend network isolation mismatch"
    )

    need(
        set(proxy_info["NetworkSettings"]["Networks"])
        =={proxy_net},
        "Proxy network isolation mismatch"
    )

    need(
        docker("port",proxy_id,"8080/tcp")
        =="127.0.0.1:7140",
        "Unexpected local proxy binding"
    )

    record("OWNED_STACK_IDENTITY","PASS")

    gate = read_json(
        HTTPS/"HTTPS_HEALTH_GATE.json"
    )

    listener = gate["listener"]

    ts = shutil.which("tailscale") or (
        r"C:\Program Files\Tailscale\tailscale.exe"
    )

    status = json.loads(
        command([ts,"status","--json"])
    )

    need(
        status.get("BackendState")=="Running"
        and status.get("Self",{}).get("Online") is True
        and (
            status["Self"]["DNSName"].rstrip(".")
            +":8443"
        ).lower()==listener.lower(),
        "Tailscale connection or identity mismatch"
    )

    route_before = verify_route()

    local = "http://127.0.0.1:7140"
    remote = "https://"+listener

    local_before = health(local+"/health")

    need(
        health(remote+"/health")==local_before,
        "Existing HTTPS health mismatch"
    )

    record("HEALTH_ONLY_HTTPS_BEFORE","PASS")

    progress(25,"Reading local credentials without logging")

    env_path = ROOT/"backend/.env"

    need(
        env_path.is_file()
        and not env_path.is_symlink()
        and not (
            getattr(
                env_path.lstat(),
                "st_file_attributes",0
            ) & 0x400
        ),
        "Unsafe credential file"
    )

    need(
        not command([
            "git","ls-files","--","backend/.env"
        ]),
        "Credential file tracked"
    )

    need(
        command([
            "git","check-ignore","--","backend/.env"
        ])=="backend/.env",
        "Credential file not ignored"
    )

    wanted = {
        "COUPLEJUDGE_WECHAT_APP_ID",
        "COUPLEJUDGE_WECHAT_APP_SECRET"
    }

    credentials = {}

    for line in env_path.read_text(
        encoding="utf-8-sig"
    ).splitlines():

        match = re.match(
            r"^\s*(?:export\s+)?"
            r"([A-Za-z_][A-Za-z0-9_]*)"
            r"\s*=\s*(.*?)\s*$",
            line
        )

        if not match:
            continue

        key,value = match.groups()

        if key not in wanted:
            continue

        need(
            key not in credentials,
            "Duplicate credential variable"
        )

        if (
            len(value)>=2
            and value[0] in ("'",'"')
            and value[-1]==value[0]
        ):
            value = value[1:-1]

        need(
            value and not any(
                c.isspace() for c in value
            ),
            "Invalid credential format"
        )

        credentials[key] = value

    need(
        set(credentials)==wanted,
        "Required credentials missing"
    )

    frozen = read_json(
        U9A/"frozen_weapp/project.config.json"
    )

    need(
        credentials["COUPLEJUDGE_WECHAT_APP_ID"]
        ==frozen["appid"],
        "Frozen AppID mismatch"
    )

    record("WECHAT_APPID_MATCH","PASS")

    progress(35,"Verifying isolated test database DSN")

    old_env = env_map(old_info)
    db_env = env_map(db_info)

    need(
        not any(old_env.get(k) for k in wanted),
        "Old backend unexpectedly has credentials"
    )

    dsn = old_env.get(
        "COUPLEJUDGE_DATABASE_URL",""
    )

    url = urlsplit(dsn)

    need(
        url.scheme=="mysql+pymysql"
        and url.hostname=="cj-test-db"
        and url.port==3306
        and url.path=="/btwn_b4_synthetic"
        and url.username=="btwn_b4_test"
        and url.password==db_env.get("MYSQL_PASSWORD")
        and url.query=="charset=utf8mb4"
        and db_env.get("MYSQL_DATABASE")
            =="btwn_b4_synthetic"
        and db_env.get("MYSQL_USER")
            =="btwn_b4_test",
        "Test database DSN identity mismatch"
    )

    record("OWNED_SYNTHETIC_DATABASE","PASS")

    progress(45,"Creating replacement backend")

    safe_keys = {
        "PATH","SYSTEMROOT","WINDIR","COMSPEC",
        "PATHEXT","SYSTEMDRIVE","OS",
        "USERPROFILE","APPDATA","LOCALAPPDATA",
        "TEMP","TMP","HOME","PROGRAMFILES",
        "PROGRAMFILES(X86)","PROGRAMDATA",
        "PROCESSOR_ARCHITECTURE",
        "NUMBER_OF_PROCESSORS"
    }

    child_env = {
        k:v for k,v in os.environ.items()
        if k.upper() in safe_keys
    }

    child_env.update(credentials)
    child_env["COUPLEJUDGE_DATABASE_URL"] = dsn

    new_name = (
        "btwn-u9-auth-"+uuid4().hex[:12]
    )

    new_id = docker(
        "create",
        "--pull=never",
        "--name",new_name,
        "--label","btwn.u9.nonce="+nonce,
        "--label","btwn.u9.auth-run="+STAMP,
        "--network",db_net,
        "--memory","768m",
        "--pids-limit","128",
        "--env","COUPLEJUDGE_DATABASE_URL",
        "--env","COUPLEJUDGE_WECHAT_APP_ID",
        "--env","COUPLEJUDGE_WECHAT_APP_SECRET",
        IMAGE,
        env=child_env
    )

    new_item = {
        "id":new_id,
        "name":new_name,
        "image":IMAGE
    }

    save_json(
        "REPLACEMENT_CONTAINER.json",
        new_item
    )

    new_info = verify_owned(
        new_item,nonce,False
    )

    need(
        new_info["Config"]["Labels"].get(
            "btwn.u9.auth-run"
        )==STAMP,
        "Replacement ownership mismatch"
    )

    new_env = env_map(new_info)

    need(
        all(
            new_env.get(k)==credentials[k]
            for k in wanted
        )
        and new_env.get(
            "COUPLEJUDGE_DATABASE_URL"
        )==dsn,
        "Credential injection mismatch"
    )

    no_published_ports(new_info)

    child_env.clear()
    credentials.clear()
    new_env.clear()
    old_env.clear()
    db_env.clear()

    record("SERVER_ONLY_CREDENTIAL_INJECTION","PASS")

    progress(55,"Starting replacement supervised backend")

    docker("start",new_id)

    verify_owned(new_item,nonce,True)

    probe = (
        'import json,urllib.request;'
        'r=urllib.request.urlopen('
        '"http://127.0.0.1:8000/health",timeout=3);'
        'print(json.dumps(json.load(r)))'
    )

    deadline = time.monotonic()+45

    while True:
        try:
            payload = json.loads(
                docker(
                    "exec",new_id,
                    "python","-B","-c",probe,
                    timeout=8
                )
            )

            need(
                payload.get("phase")
                =="B4.8B-supervised"
                and payload.get("release_ready") is False,
                "Replacement backend identity mismatch"
            )

            break

        except RuntimeError:
            need(
                time.monotonic()<deadline,
                "Replacement backend startup timeout"
            )
            time.sleep(1)

    record("REPLACEMENT_BACKEND_HEALTH","PASS")

    hash_code = (
        'import pathlib,hashlib,json;'
        'r=pathlib.Path("/app/app");'
        'print(json.dumps({'
        'p.relative_to(r).as_posix():'
        'hashlib.sha256(p.read_bytes()).hexdigest() '
        'for p in r.rglob("*") if p.is_file()}))'
    )

    app_actual = json.loads(
        docker(
            "exec",new_id,
            "python","-B","-c",hash_code
        )
    )

    app_expected = {
        k.removeprefix("backend/app/"):v
        for k,v in expected_source.items()
        if k.startswith("backend/app/")
    }

    need(
        len(app_actual)==73
        and app_actual==app_expected,
        "Replacement source mismatch"
    )

    record("REPLACEMENT_BACKEND_SOURCE","73/73 PASS")

    progress(68,"Switching owned proxy upstream")

    need(
        verify_route()==route_before,
        "Serve configuration changed"
    )

    verify_owned(old_item,nonce,True)
    verify_owned(new_item,nonce,True)
    verify_owned(proxy_item,nonce,True)

    docker(
        "network","disconnect",
        proxy_net,old_id
    )

    old_disconnected = True

    docker(
        "network","connect",
        "--alias","couplejudge-backend",
        proxy_net,new_id
    )

    new_connected = True

    bindings = json.loads(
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

    progress(78,"Checking local and HTTPS health")

    deadline = time.monotonic()+30

    while True:
        try:
            need(
                health(local+"/health")
                ==health(remote+"/health"),
                "Local and HTTPS health differ"
            )
            break

        except (
            RuntimeError,
            urllib.error.URLError,
            TimeoutError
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

            time.sleep(1)

    record("LOCAL_AND_HTTPS_HEALTH","PASS")

    progress(85,"Checking login validation and closed routes")

    status,body,headers = request(
        local+"/api/v1/auth/wechat/login",
        method="POST",
        body=b"{}"
    )

    need(
        status==422,
        "Local empty login payload not rejected"
    )

    need(
        headers.get_all("Cache-Control")
        ==["private, no-store, max-age=0"],
        "Login cache policy mismatch"
    )

    record("LOCAL_INVALID_LOGIN_REJECTED","PASS")

    for path in (
        "/api/v1/couples/me",
        "/api/v1/decisions"
    ):
        status,_,_ = request(local+path)

        need(
            status==401,
            "Unauthenticated local request not rejected"
        )

    record("LOCAL_AUTHORIZATION_DENIAL","2/2 PASS")

    for path in (
        "/api/v1/auth/wechat/login",
        "/api/v1/couples/me",
        "/api/v1/decisions",
        "/docs",
        "/openapi.json",
        "/"
    ):
        status,_,_ = request(remote+path)

        need(
            status==404,
            "Unexpected exposed HTTPS route"
        )

    record("HTTPS_UNOPENED_ROUTE_DENIAL","6/6 PASS")

    progress(90,"Retaining old backend for rollback")

    verify_owned(old_item,nonce,True)

    docker("stop",old_id)

    old_stopped = True

    verify_owned(old_item,nonce,False)

    new_info = verify_owned(new_item,nonce,True)

    no_published_ports(new_info)

    need(
        set(new_info["NetworkSettings"]["Networks"])
        =={db_net,proxy_net},
        "Replacement network segmentation mismatch"
    )

    verify_owned(db_item,nonce,True)
    verify_owned(proxy_item,nonce,True)

    need(
        verify_route()==route_before,
        "Serve configuration changed"
    )

    need(
        health(local+"/health")
        ==health(remote+"/health"),
        "Final health mismatch"
    )

    verify_source()

    record("NETWORK_SEGMENTATION","PASS")
    record("OLD_BACKEND_RETAINED_STOPPED","PASS")
    record("SOURCE_MANIFEST_AFTER","139/139 PASS")
    record("FROZEN_ARTIFACT_AFTER","56/56 PASS")
    record("CHECKPOINT_UNCHANGED","PASS")

    updated = copy.deepcopy(ownership)

    updated["containers"]["api"] = new_item
    updated["rollback_backend"] = old_item

    save_json("OWNERSHIP.json",updated)

    save_json(
        "WECHAT_CONFIG_GATE.json",
        {
            "status":"PASS",
            "build_fingerprint":FINGERPRINT,
            "server_credentials_configured":True,
            "real_wechat_login_verified":False,
            "tailnet_access_review_completed":False,
            "business_routes_opened":False
        }
    )

    exit_code = 0

except Exception as error:
    record("FAILED_STAGE",state["message"])
    record("ERROR_TYPE",type(error).__name__)

    if isinstance(error,RuntimeError):
        record("ERROR",str(error))

finally:
    if exit_code!=0 and new_id is not None:
        progress(
            state["percent"],
            "Restoring original owned backend"
        )

        try:
            data = verify_owned(
                new_item,nonce
            )

            need(
                data["Config"]["Labels"].get(
                    "btwn.u9.auth-run"
                )==STAMP,
                "Replacement rollback identity mismatch"
            )

            if new_connected:
                docker(
                    "network","disconnect",
                    proxy_net,new_id
                )

            if old_stopped:
                verify_owned(old_item,nonce,False)
                docker("start",old_id)

            if old_disconnected:
                verify_owned(old_item,nonce,True)

                docker(
                    "network","connect",
                    "--alias","couplejudge-backend",
                    proxy_net,old_id
                )

                verify_owned(proxy_item,nonce)
                docker("restart",proxy_id)

                need(
                    docker(
                        "port",proxy_id,"8080/tcp"
                    )=="127.0.0.1:7140",
                    "Rollback proxy port mismatch"
                )

            verify_owned(new_item,nonce)
            docker("rm","-f",new_id)

            verify_owned(old_item,nonce,True)

            need(
                health(local+"/health")
                ==health(remote+"/health"),
                "Rollback health mismatch"
            )

            record("OWNED_BACKEND_ROLLBACK","PASS")

        except Exception as rollback_error:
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
            )

    stop.set()
    thread.join(timeout=6)

    record("SECRET_VALUES_PRINTED","NO")
    record("SECRET_VALUES_WRITTEN_TO_EVIDENCE","NO")
    record("PRODUCTION_DATABASE_ACCESSED","NO")
    record("DATABASE_MIGRATIONS_REPEATED","NO")
    record("TAILSCALE_CONFIG_MODIFIED","NO")
    record("BUSINESS_ROUTES_OPENED","NO")
    record("REAL_WECHAT_LOGIN","PENDING")
    record("TAILNET_ACCESS_REVIEW","PENDING")
    record("RELEASE_GATE","V1_NO_GO")

    record(
        "U9B3B_STATUS",
        "PASS" if exit_code==0 else "FAIL"
    )

    record("ELAPSED_SECONDS",round(time.monotonic()-START,2))
    record("EXIT_CODE",exit_code)
    record("EVIDENCE_PATH",str(RUN))

    report = "\n".join(
        ["===== BTWN U9B3B R2 FINAL REPORT ====="]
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
