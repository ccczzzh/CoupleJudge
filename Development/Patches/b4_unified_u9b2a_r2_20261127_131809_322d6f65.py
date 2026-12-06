import hashlib
import json
import os
import re
import secrets
import subprocess
import threading
import time
import urllib.request
import urllib.error

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd().resolve()

STAGE = ROOT / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"

BASE = ROOT / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

U9A = ROOT / "Testing/Runs/B4_UNIFIED_U9A_R1_20261127_121749_886e3984"

U9B1 = ROOT / "Testing/Runs/B4_UNIFIED_U9B1_R1_20261127_122111_c8f087d0"

DEPLOYMENT = ROOT / "Development/Stage/B4_9B5_UNLINK_UI_R1_20261125_225009_f9078e24/deployment"

FINGERPRINT = "0868263fdb577cd8151009676ce85cf0cddad10817d9c8b4e98c017fac55a609"

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

MYSQL = "sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b"

NGINX = "sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3"

BACKEND = "sha256:902451100580c2614a487eaeac218ef0f84fec4f03b6f8dfef5ef325c0825dc0"

NONCE = uuid4().hex
PREFIX = "btwn-u9-" + NONCE[:12]
LABEL = "btwn.u9.nonce"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U9B2A_R2_" + STAMP)

RUN.mkdir(parents=True, exist_ok=False)

START = time.monotonic()
results = []
exit_code = 1
owned = {}
networks = {}
before = None

state = {"percent": 0, "message": "Initializing"}
lock = threading.Lock()
stop = threading.Event()

def record(key, value):
    results.append((key, value))

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def save_json(name, value):
    (RUN / name).write_text(
        json.dumps(value, indent=2),
        encoding="utf-8"
    )

def display():
    with lock:
        p = state["percent"]
        filled = int(30*p/100)
        bar = "#"*filled + "-"*(30-filled)
        elapsed = int(time.monotonic()-START)

        print(
            "\r" + (
                f"[{bar}] {p:5.1f}% | "
                f"{state['message']} | {elapsed}s"
            ).ljust(115),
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

def command(args, timeout=45, env=None):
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
        result.returncode == 0,
        "Command failed: " + str(args[0])
        + " " + str(args[1])
    )

    return result.stdout.strip()

def docker(*args, timeout=45, env=None):
    return command(
        ["docker",*args],
        timeout=timeout,
        env=env
    )

def manifest(folder):
    result = {}

    for parent, dirs, files in os.walk(
        folder, followlinks=False
    ):
        for name in dirs + files:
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

def verify_inputs():
    expected = read_json(
        BASE/"SOURCE_INTEGRATED_SHA256.json"
    )

    need(
        len(expected)==139
        and manifest(STAGE)==expected,
        "Candidate source mismatch"
    )

    actual = manifest(U9A/"frozen_weapp")

    need(
        len(actual)==56
        and actual==read_json(U9A/"DIST_SHA256.json"),
        "Frozen artifact mismatch"
    )

    canonical = json.dumps(
        actual,
        sort_keys=True,
        separators=(",",":")
    ).encode()

    need(
        hashlib.sha256(canonical).hexdigest()
        ==FINGERPRINT,
        "Build fingerprint mismatch"
    )

    need(
        command([
            "git","-C",ROOT,"rev-parse","HEAD"
        ])==CHECKPOINT,
        "Checkpoint mismatch"
    )

    need(
        not command([
            "git","-C",ROOT,"status","--porcelain",
            "--untracked-files=no"
        ]),
        "Tracked source changed"
    )

    return expected

def container_inventory():
    text = docker(
        "ps","-a","--no-trunc",
        "--format","{{.ID}}|{{.Names}}|{{.State}}"
    )

    return sorted(text.splitlines())

def container_info(role):
    item = owned[role]

    data = json.loads(
        docker("inspect",item["id"])
    )[0]

    need(
        data["Id"]==item["id"]
        and data["Name"]=="/"+item["name"]
        and data["Image"]==item["image"]
        and data["Config"]["Labels"].get(LABEL)==NONCE,
        "Container ownership mismatch"
    )

    return data

def network_info(role):
    item = networks[role]

    data = json.loads(
        docker("network","inspect",item["id"])
    )[0]

    need(
        data["Id"]==item["id"]
        and data["Name"]==item["name"]
        and data["Labels"].get(LABEL)==NONCE,
        "Network ownership mismatch"
    )

    return data

def ownership():
    save_json(
        "OWNERSHIP.json",
        {
            "nonce":NONCE,
            "label":LABEL,
            "containers":owned,
            "networks":networks,
            "build_fingerprint":FINGERPRINT
        }
    )

def create_network(role, internal=False):
    name = PREFIX+"-"+role

    args = [
        "network","create",
        "--driver","bridge",
        "--label",LABEL+"="+NONCE
    ]

    if internal:
        args.append("--internal")

    ident = docker(*args,name)

    networks[role] = {
        "id":ident,
        "name":name
    }

    ownership()

    need(
        network_info(role)["Internal"]==internal,
        "Network isolation mismatch"
    )

    return name

def create_container(role,image,args,tail=(),env=None):
    name = PREFIX+"-"+role

    ident = docker(
        "create",
        "--pull=never",
        "--name",name,
        "--label",LABEL+"="+NONCE,
        *args,image,*tail,
        env=env,
        timeout=90
    )

    need(
        re.fullmatch(r"[0-9a-f]{64}",ident),
        "Invalid container ID"
    )

    owned[role] = {
        "id":ident,
        "name":name,
        "image":image
    }

    ownership()
    container_info(role)
    return ident

def start_container(role):
    container_info(role)

    docker("start",owned[role]["id"])

    need(
        container_info(role)["State"]["Running"],
        "Container did not start"
    )

def remove_container(role):
    container_info(role)
    docker("rm","-f",owned[role]["id"])
    del owned[role]
    ownership()

def no_publish(role):
    info = container_info(role)

    need(
        not any(
            (info["NetworkSettings"].get("Ports") or {})
            .values()
        )
        and not (
            info["HostConfig"].get("PortBindings") or {}
        ),
        "Unexpected published port"
    )

def safe_env():
    allowed = {
        "PATH","SYSTEMROOT","WINDIR","COMSPEC",
        "PATHEXT","SYSTEMDRIVE","OS",
        "USERPROFILE","APPDATA","LOCALAPPDATA",
        "TEMP","TMP","HOME","PROGRAMFILES",
        "PROGRAMFILES(X86)","PROGRAMDATA",
        "PROCESSOR_ARCHITECTURE",
        "NUMBER_OF_PROCESSORS"
    }

    return {
        k:v for k,v in os.environ.items()
        if k.upper() in allowed
    }

try:
    progress(2,"Verifying previous gates and frozen build")

    prior = (
        U9B1/"FINAL_REPORT.txt"
    ).read_text(encoding="utf-8-sig")

    for marker in (
        "U9B1_STATUS: PASS",
        "IMAGE_APP_SOURCE_IDENTITY: PASS",
        "BACKEND_IMAGE_REUSE_CANDIDATE: YES",
        "EXIT_CODE: 0"
    ):
        need(marker in prior,"U9B1 gate missing")

    expected = verify_inputs()

    record("U9B1_GATE","PASS")
    record("SOURCE_MANIFEST_BEFORE","139/139 PASS")
    record("FROZEN_ARTIFACT_BEFORE","56/56 PASS")

    progress(8,"Checking Docker engine and image identity")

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
        "Docker engine is not local Windows named-pipe"
    )

    need(
        docker(
            "info","--format","{{.OSType}}"
        )=="linux",
        "Docker Linux engine unavailable"
    )

    before = container_inventory()

    for image in (MYSQL,NGINX,BACKEND):
        need(
            docker(
                "image","inspect",image,
                "--format","{{.Id}}"
            )==image,
            "Pinned image unavailable"
        )

    image_info = json.loads(
        docker("image","inspect",BACKEND)
    )[0]

    need(
        image_info["Config"]["User"]=="appuser"
        and image_info["Config"]["Cmd"]==[
            "python","-m","app.supervised_entry",
            "--port","8000"
        ],
        "Backend runtime entrypoint mismatch"
    )

    record("PINNED_IMAGES","3/3 PASS")
    record("BACKEND_RUNTIME_ENTRYPOINT","PASS")

    nginx_config = DEPLOYMENT/"nginx.conf"

    need(
        sha(nginx_config)==
        "f17dae99ba7b69eca49a98a0a229cb0ffc8708efb6f4ce9700ab2a3578592d40",
        "Nginx config hash mismatch"
    )

    record("NGINX_CONFIG_INTEGRITY","PASS")

    progress(15,"Creating isolated database and proxy networks")

    db_net = create_network("dbnet",internal=True)
    proxy_net = create_network("proxynet")

    record("INTERNAL_DATABASE_NETWORK","PASS")
    record("SEPARATE_PROXY_NETWORK","PASS")

    progress(25,"Starting new synthetic MySQL database")

    db_name = "btwn_b4_synthetic"
    db_user = "btwn_b4_test"
    db_password = secrets.token_hex(24)

    db_env = safe_env()

    db_env.update({
        "MYSQL_ROOT_PASSWORD":secrets.token_hex(24),
        "MYSQL_DATABASE":db_name,
        "MYSQL_USER":db_user,
        "MYSQL_PASSWORD":db_password
    })

    db = create_container(
        "db",MYSQL,
        [
            "--network",db_net,
            "--network-alias","cj-test-db",
            "--tmpfs","/var/lib/mysql:rw,size=1024m",
            "--memory","1536m",
            "--cpus","2",
            "--pids-limit","256",
            "-e","MYSQL_ROOT_PASSWORD",
            "-e","MYSQL_DATABASE",
            "-e","MYSQL_USER",
            "-e","MYSQL_PASSWORD"
        ],
        [
            "--character-set-server=utf8mb4",
            "--collation-server=utf8mb4_0900_bin",
            "--skip-log-bin"
        ],
        env=db_env
    )

    start_container("db")
    no_publish("db")

    record("DATABASE_PUBLISHED_PORTS",0)

    dsn = (
        "mysql+pymysql://"+db_user+":"+db_password
        +"@cj-test-db:3306/"+db_name
        +"?charset=utf8mb4"
    )

    api_env = safe_env()
    api_env["COUPLEJUDGE_DATABASE_URL"] = dsn

    progress(35,"Migrating empty synthetic database")

    migration_code = r"""
import os
import time
import json
import importlib.util
from pathlib import Path
import traceback

migration_phase = "IMPORT_DEPENDENCIES"

try:
    import sqlalchemy as sa
    from sqlalchemy.engine import make_url
    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    url = make_url(
        os.environ["COUPLEJUDGE_DATABASE_URL"]
    )

    assert url.host == "127.0.0.1"
    assert url.port == 3306
    assert url.database == "btwn_b4_synthetic"
    assert url.username == "btwn_b4_test"

    engine = sa.create_engine(
        url,
        isolation_level="READ COMMITTED",
        hide_parameters=True,
        connect_args={
            "connect_timeout":3,
            "read_timeout":20,
            "write_timeout":20
        }
    )

    migration_phase = "WAIT_FOR_MYSQL"

    deadline = time.monotonic()+90

    while True:
        try:
            with engine.connect() as c:
                assert c.exec_driver_sql(
                    "SELECT DATABASE()"
                ).scalar()==url.database
            break

        except sa.exc.OperationalError:
            if time.monotonic()>=deadline:
                raise
            time.sleep(1)

    migration_phase = "LOAD_MIGRATION_CHAIN"

    versions = []

    for path in sorted(
        Path("/candidate/migrations/versions").glob("*.py")
    ):
        spec = importlib.util.spec_from_file_location(
            "migration_"+path.stem,path
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        versions.append(module)

    assert len(versions)==9
    assert versions[0].down_revision is None
    assert versions[-1].revision=="0009_g01_unlink_lifecycle"

    assert all(
        b.down_revision==a.revision
        for a,b in zip(versions,versions[1:])
    )

    with engine.begin() as c:
        assert not sa.inspect(c).get_table_names()

        c.info["b4_3b2_synthetic"] = True

        for migration in versions:
            migration_phase = (
                "UPGRADE_" + str(migration.revision)
            )

            with Operations.context(
                MigrationContext.configure(c)
            ):
                migration.upgrade()

    migration_phase = "VERIFY_DATABASE_SCHEMA"

    with engine.connect() as c:
        tables = sa.inspect(c).get_table_names()

        assert len(tables)==15

        for table in tables:
            quoted = engine.dialect.identifier_preparer.quote(
                table
            )

            assert c.exec_driver_sql(
                "SELECT COUNT(*) FROM "+quoted
            ).scalar()==0

        triggers = {
            row[0] for row in c.exec_driver_sql(
                "SELECT TRIGGER_NAME "
                "FROM information_schema.TRIGGERS "
                "WHERE TRIGGER_SCHEMA=DATABASE()"
            )
        }

        assert triggers=={
            "g01_couples_guard_insert",
            "g01_couples_guard_update",
            "g01_lifecycle_events_immutable_update",
            "g01_lifecycle_events_immutable_delete"
        }

    engine.dispose()

    print(json.dumps({
        "status":"PASS",
        "migrations":9,
        "tables":15,
        "empty_tables":15,
        "triggers":4
    }))

except Exception as error:
    details = {
        "status":"FAIL",
        "error_type":type(error).__name__,
        "phase":migration_phase,
        "trace":[
            {
                "file":Path(frame.filename).name,
                "line":frame.lineno,
                "function":frame.name
            }
            for frame in traceback.extract_tb(
                error.__traceback__
            )
        ]
    }

    # Report only known safe guard messages.
    if str(error) in (
        "STOP: synthetic localhost MySQL only",
        "STOP: unsupported MySQL version or settings"
    ):
        details["guard"] = str(error)

    print(json.dumps(details),flush=True)
    raise SystemExit(2)
"""

    # Migration helper shares the owned DB network
    # namespace. No database port is published.
    migration_env = dict(api_env)

    need(
        dsn.count("@cj-test-db:3306/") == 1,
        "Unexpected migration DSN format"
    )

    migration_env["COUPLEJUDGE_DATABASE_URL"] = (
        dsn.replace(
            "@cj-test-db:3306/",
            "@127.0.0.1:3306/",
            1
        )
    )

    container_info("db")
    no_publish("db")

    helper = create_container(
        "migration",BACKEND,
        [
            "--network","container:"+db,
            "--mount",
            f"type=bind,source={STAGE/'backend'},target=/candidate,readonly",
            "--env","COUPLEJUDGE_DATABASE_URL",
            "--entrypoint","python"
        ],
        ["-B","-c",migration_code],
        env=migration_env
    )

    helper_info = container_info("migration")

    need(
        helper_info["HostConfig"]["NetworkMode"]
        == "container:"+db,
        "Migration network namespace mismatch"
    )

    no_publish("migration")

    record("MIGRATION_SHARED_DB_NAMESPACE","PASS")
    record("MIGRATION_LOCALHOST_GUARD","RETAINED")
    record("MIGRATION_DATABASE_PORT_PUBLISHED","NO")

    migration_process = subprocess.run(
        ["docker","start","-a",helper],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180
    )

    record(
        "MIGRATION_HELPER_EXIT",
        migration_process.returncode
    )

    helper_state = container_info("migration")["State"]

    record(
        "MIGRATION_CONTAINER_EXIT",
        helper_state["ExitCode"]
    )

    migration_result = None

    for line in reversed(
        migration_process.stdout.splitlines()
    ):
        try:
            item = json.loads(line)

            if (
                isinstance(item,dict)
                and item.get("status") in ("PASS","FAIL")
            ):
                migration_result = item
                break

        except ValueError:
            continue

    if migration_result is None:
        migration_result = {
            "status":"FAIL",
            "phase":"NO_STRUCTURED_HELPER_OUTPUT",
            "error_type":"MissingMigrationResult"
        }

    # Do not archive arbitrary raw output or credentials.
    save_json(
        "MIGRATION_DIAGNOSTIC.json",
        migration_result
    )

    if migration_result.get("status") != "PASS":
        record(
            "MIGRATION_FAILED_PHASE",
            migration_result.get("phase","UNKNOWN")
        )

        record(
            "MIGRATION_ERROR_TYPE",
            migration_result.get("error_type","UNKNOWN")
        )

        if migration_result.get("guard"):
            record(
                "MIGRATION_GUARD",
                migration_result["guard"]
            )

        for frame in migration_result.get("trace",[])[-5:]:
            record(
                "MIGRATION_TRACE",
                f"{frame['file']}:{frame['line']} "
                f"{frame['function']}"
            )

    need(
        migration_process.returncode == 0,
        "Migration helper failed; diagnostic preserved"
    )

    need(
        container_info("migration")["State"]["ExitCode"]==0
        and migration_result=={
            "status":"PASS",
            "migrations":9,
            "tables":15,
            "empty_tables":15,
            "triggers":4
        },
        "Synthetic migration gate failed"
    )

    save_json(
        "MIGRATION_RESULT.json",
        migration_result
    )

    remove_container("migration")

    record("DATABASE_MIGRATIONS","9/9 PASS")
    record("EMPTY_DATABASE_TABLES","15/15 PASS")
    record("DATABASE_GUARD_TRIGGERS","4/4 PASS")

    progress(55,"Starting isolated supervised backend")

    api = create_container(
        "api",BACKEND,
        [
            "--network",db_net,
            "--env","COUPLEJUDGE_DATABASE_URL",
            "--memory","768m",
            "--pids-limit","128"
        ],
        env=api_env
    )

    docker(
        "network","connect",
        "--alias","couplejudge-backend",
        proxy_net,api
    )

    start_container("api")
    no_publish("api")

    record("BACKEND_PUBLISHED_PORTS",0)

    progress(65,"Starting loopback-only Nginx proxy")

    px = create_container(
        "proxy",NGINX,
        [
            "--network",proxy_net,
            "--publish","127.0.0.1::8080",
            "--mount",
            f"type=bind,source={nginx_config},target=/etc/nginx/nginx.conf,readonly",
            "--entrypoint","nginx"
        ],
        ["-g","daemon off;"]
    )

    start_container("proxy")

    address = docker("port",px,"8080/tcp")

    match = re.fullmatch(
        r"127\.0\.0\.1:(\d+)",address
    )

    need(match is not None,"Proxy is not loopback-only")

    port = int(match.group(1))
    local_url = f"http://127.0.0.1:{port}"

    record("LOCAL_PROXY_PORT",port)
    record("PROXY_LOOPBACK_ONLY","PASS")

    progress(75,"Checking real supervised runtime and HTTP policy")

    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({})
    )

    def request(path):
        req = urllib.request.Request(
            local_url+path,
            method="GET"
        )

        try:
            response = opener.open(req,timeout=5)
        except urllib.error.HTTPError as error:
            response = error

        with response:
            status = response.getcode()
            body = response.read(65536)

            for key,value in {
                "Cache-Control":"private, no-store, max-age=0",
                "Pragma":"no-cache",
                "Expires":"0",
                "Surrogate-Control":"no-store",
                "X-Accel-Buffering":"no"
            }.items():
                need(
                    response.headers.get_all(key)==[value],
                    "Proxy header mismatch: "+key
                )

            return status,body

    deadline = time.monotonic()+60

    while True:
        try:
            status,body = request("/health")

            if status==200:
                break

        except urllib.error.URLError:
            pass

        need(
            time.monotonic()<deadline,
            "Local backend health timeout"
        )

        time.sleep(1)

    health = json.loads(body)

    need(
        health.get("phase")=="B4.8B-supervised"
        and health.get("release_ready") is False,
        "Unexpected backend health identity"
    )

    record("SUPERVISED_BACKEND_HEALTH","PASS")

    for path,expected_status in (
        ("/api/v1/couples/me",401),
        ("/api/v1/decisions",401),
        ("/api/v1/unknown",404),
        ("/docs",404),
        ("/openapi.json",404)
    ):
        status,body = request(path)

        need(
            status==expected_status,
            "HTTP denial contract mismatch: "+path
        )

    record("LOCAL_HTTP_DENIAL_CONTRACT","5/5 PASS")
    record("LOCAL_HTTP_NO_STORE","PASS")

    config = docker("exec",px,"nginx","-T")

    for directive in (
        "proxy_cache off;",
        "proxy_buffering off;",
        "proxy_request_buffering off;",
        "proxy_next_upstream off;",
        "proxy_max_temp_file_size 0;"
    ):
        need(
            directive in config,
            "Missing Nginx directive: "+directive
        )

    record("NGINX_EFFECTIVE_SECURITY_POLICY","PASS")

    progress(85,"Verifying running image source and network isolation")

    hash_code = (
        'import pathlib,hashlib,json;'
        'r=pathlib.Path("/app/app");'
        'print(json.dumps({'
        'p.relative_to(r).as_posix():'
        'hashlib.sha256(p.read_bytes()).hexdigest() '
        'for p in r.rglob("*") if p.is_file()}))'
    )

    actual = json.loads(
        docker(
            "exec",api,"python","-B","-c",hash_code
        )
    )

    wanted = {
        k.removeprefix("backend/app/"):v
        for k,v in expected.items()
        if k.startswith("backend/app/")
    }

    need(
        len(actual)==73 and actual==wanted,
        "Running backend application source mismatch"
    )

    record("RUNNING_BACKEND_SOURCE","73/73 PASS")

    expected_networks = {
        "db":{db_net},
        "api":{db_net,proxy_net},
        "proxy":{proxy_net}
    }

    for role,names in expected_networks.items():
        actual_networks = set(
            container_info(role)["NetworkSettings"]["Networks"]
        )

        need(
            actual_networks==names,
            "Container network isolation mismatch"
        )

    need(
        network_info("dbnet")["Internal"] is True,
        "Database network no longer internal"
    )

    no_publish("db")
    no_publish("api")

    record("NETWORK_SEGMENTATION","PASS")

    save_json(
        "LOCAL_STACK_GATE.json",
        {
            "status":"PASS",
            "local_proxy_url":local_url,
            "build_fingerprint":FINGERPRINT,
            "backend_image":BACKEND,
            "wechat_credentials_injected":False,
            "tailscale_modified":False
        }
    )

    exit_code = 0

except Exception as error:
    record("ERROR_TYPE",type(error).__name__)
    record("FAILED_STAGE",state["message"])

    if isinstance(error,RuntimeError):
        record("ERROR",str(error))

finally:
    try:
        progress(
            95 if exit_code==0 else state["percent"],
            "Final integrity checks"
        )

        verify_inputs()

        record("SOURCE_MANIFEST_AFTER","139/139 PASS")
        record("FROZEN_ARTIFACT_AFTER","56/56 PASS")
        record("CHECKPOINT_UNCHANGED","PASS")

        if before is not None:
            owned_ids = {
                item["id"] for item in owned.values()
            }

            current = [
                line for line in container_inventory()
                if line.split("|",1)[0] not in owned_ids
            ]

            need(
                current==before,
                "Preexisting container inventory changed"
            )

            record("PREEXISTING_CONTAINERS_UNCHANGED","PASS")

    except Exception as error:
        record("FINAL_INTEGRITY","FAIL")
        exit_code = 1

    if exit_code != 0:
        progress(
            state["percent"],
            "Cleaning only newly owned resources"
        )

        errors = []

        for role in reversed(list(owned)):
            try:
                remove_container(role)
            except Exception:
                errors.append(role)

        for role in reversed(list(networks)):
            try:
                info = network_info(role)

                need(
                    not info.get("Containers"),
                    "Network still occupied"
                )

                docker(
                    "network","rm",
                    networks[role]["id"]
                )

                del networks[role]
                ownership()

            except Exception:
                errors.append(role)

        record(
            "FAILURE_CLEANUP",
            "PASS" if not errors else "INCOMPLETE"
        )

        if errors:
            record("CLEANUP_PENDING",",".join(errors))

    else:
        record("NEW_TEST_CONTAINERS_RETAINED",3)
        record("NEW_TEST_NETWORKS_RETAINED",2)
        record("LOCAL_TEST_STACK","RUNNING")

    stop.set()
    thread.join(timeout=6)

    record("HISTORICAL_CONTAINERS_STARTED","NO")
    record("PRODUCTION_DATABASE_ACCESSED","NO")
    record("WECHAT_CREDENTIALS_INJECTED","NO")
    record("TAILSCALE_CONFIG_MODIFIED","NO")
    record("PUBLIC_FUNNEL_ENABLED_BY_RUNNER","NO")
    record("LIVE_HTTPS_CONNECTION","PENDING_U9B2B")
    record("RELEASE_GATE","V1_NO_GO")

    record(
        "U9B2A_STATUS",
        "PASS" if exit_code==0 else "FAIL"
    )

    record("EXIT_CODE",exit_code)
    record("EVIDENCE_PATH",str(RUN))

    report = "\n".join(
        ["===== BTWN U9B2A R2 FINAL REPORT ====="]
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
