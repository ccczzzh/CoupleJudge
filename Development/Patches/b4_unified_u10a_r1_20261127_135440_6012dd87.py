import hashlib
import json
import os
import shutil
import subprocess
import time
import urllib.request

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd().resolve()

U9A = ROOT / "Testing/Runs/B4_UNIFIED_U9A_R1_20261127_121749_886e3984"

U9 = ROOT / "Testing/Runs/B4_UNIFIED_U9B4_R1_20261127_135310_9059e450"

HTTPS = ROOT / "Testing/Runs/B4_UNIFIED_U9B2B_R2_20261127_134042_71ea1684"

STACK = ROOT / "Testing/Runs/B4_UNIFIED_U9B3B_R2_20261127_134741_f5595212"

STAGE = ROOT / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"

BASE = ROOT / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

FINGERPRINT = "0868263fdb577cd8151009676ce85cf0cddad10817d9c8b4e98c017fac55a609"

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

STAMP = (
    datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + uuid4().hex[:8]
)

RUN = ROOT / "Testing/Runs" / (
    "B4_UNIFIED_U10A_R1_"+STAMP
)

RUN.mkdir(parents=True,exist_ok=False)

PROJECT = RUN/"weapp_project"
DIST = PROJECT/"dist"
FROZEN = U9A/"frozen_weapp"

START = time.monotonic()

results = []
exit_code = 1
phase = "Initializing"

def record(key,value):
    results.append((key,value))

def need(ok,message):
    if not ok:
        raise RuntimeError(message)

def load(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def sha(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def progress(percent,message):
    global phase
    phase = message

    filled = int(30*percent/100)
    bar = "#"*filled+"-"*(30-filled)

    print(
        "\r"+(
            f"[{bar}] {percent:5.1f}% | "
            f"{message} | "
            f"{int(time.monotonic()-START)}s"
        ).ljust(120),
        end="",flush=True
    )

def command(*args):
    process = subprocess.run(
        list(map(str,args)),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15
    )

    need(
        process.returncode==0,
        "Command failed: "+Path(args[0]).name
        +" "+str(args[1])
    )

    return process.stdout.strip()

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

def fingerprint(data):
    return hashlib.sha256(
        json.dumps(
            data,
            sort_keys=True,
            separators=(",",":")
        ).encode()
    ).hexdigest()

def verify_sources():
    expected = load(
        BASE/"SOURCE_INTEGRATED_SHA256.json"
    )

    need(
        len(expected)==139
        and manifest(STAGE)==expected,
        "Candidate source mismatch"
    )

    need(
        command("git","rev-parse","HEAD")
        ==CHECKPOINT,
        "Checkpoint mismatch"
    )

    need(
        not command(
            "git","status","--porcelain",
            "--untracked-files=no"
        ),
        "Tracked source modified"
    )

try:
    progress(5,"Verifying U9 integration gate")

    gate = load(U9/"U9_GATE.json")

    need(
        gate["status"]=="PASS"
        and gate["http_contracts"]==30
        and gate["build_fingerprint"]==FINGERPRINT
        and gate["public_funnel"] is False,
        "U9 gate mismatch"
    )

    previous_report = (
        U9/"FINAL_REPORT.txt"
    ).read_text(encoding="utf-8-sig")

    need(
        "HTTP_CONTRACT_PROBES_PASSED: 88"
        in previous_report
        and "EXIT_CODE: 0" in previous_report,
        "U9 HTTP evidence missing"
    )

    record("U9_GATE","PASS")

    progress(15,"Checking source and frozen artifact")

    verify_sources()

    frozen_manifest = load(
        U9A/"DIST_SHA256.json"
    )

    need(
        len(frozen_manifest)==56
        and manifest(FROZEN)==frozen_manifest,
        "Frozen artifact mismatch"
    )

    need(
        fingerprint(frozen_manifest)==FINGERPRINT,
        "Frozen fingerprint mismatch"
    )

    record("SOURCE_MANIFEST_BEFORE","139/139 PASS")
    record("FROZEN_ARTIFACT_BEFORE","56/56 PASS")
    record("BUILD_FINGERPRINT",FINGERPRINT)

    progress(25,"Checking current owned test services")

    ownership = load(STACK/"OWNERSHIP.json")

    need(
        not any(
            os.environ.get(k)
            for k in ("DOCKER_HOST","DOCKER_CONTEXT")
        ),
        "Ambient Docker override detected"
    )

    context = command("docker","context","show")

    endpoint = command(
        "docker","context","inspect",context,
        "--format","{{.Endpoints.docker.Host}}"
    )

    need(
        endpoint.lower().startswith("npipe:"),
        "Docker engine is not local"
    )

    for role in ("db","api","proxy"):
        item = ownership["containers"][role]

        actual = command(
            "docker","inspect","--format",
            '{{.Id}}|{{.Image}}|{{.State.Running}}|'
            '{{index .Config.Labels "btwn.u9.nonce"}}',
            item["id"]
        )

        expected = "|".join([
            item["id"],
            item["image"],
            "true",
            ownership["nonce"]
        ])

        need(
            actual==expected,
            "Owned container mismatch: "+role
        )

    need(
        command(
            "docker","port",
            ownership["containers"]["proxy"]["id"],
            "8080/tcp"
        )=="127.0.0.1:7140",
        "Fixed proxy port mismatch"
    )

    record("OWNED_TEST_SERVICES","3/3 PASS")

    progress(35,"Checking private HTTPS routing")

    https = load(HTTPS/"HTTPS_HEALTH_GATE.json")
    listener = https["listener"]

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

    config = json.loads(
        command(ts,"serve","status","--json")
    )

    expected_handlers = {
        path:{"Proxy":"http://127.0.0.1:7140"+path}
        for path in (
            ["/health"]+gate["business_mounts"]
        )
    }

    need(
        config.get("Web",{})
        .get(listener,{})
        .get("Handlers",{})==expected_handlers,
        "Private business route mismatch"
    )

    need(
        not any(
            bool(value)
            for key,value in (
                config.get("AllowFunnel") or {}
            ).items()
            if str(key).endswith(":8443")
        ),
        "Public Funnel enabled"
    )

    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({})
    )

    with opener.open(
        "https://"+listener+"/health",
        timeout=8
    ) as response:

        body = json.load(response)

        need(
            response.status==200
            and body.get("phase")=="B4.8B-supervised"
            and body.get("release_ready") is False,
            "HTTPS health mismatch"
        )

    record("PRIVATE_ROUTE_INVENTORY","5/5 PASS")
    record("PUBLIC_FUNNEL","DISABLED")
    record("HTTPS_HEALTH","PASS")

    progress(45,"Creating isolated simulator workspace")

    DIST.mkdir(parents=True,exist_ok=False)

    total = len(frozen_manifest)

    for index,(relative,digest) in enumerate(
        sorted(frozen_manifest.items()),1
    ):
        src = FROZEN/relative
        dst = DIST/relative

        dst.parent.mkdir(
            parents=True,exist_ok=True
        )

        shutil.copy2(src,dst)

        need(
            sha(dst)==digest,
            "Copied file hash mismatch"
        )

        progress(
            45+index/total*30,
            f"Copying verified files: {index}/{total}"
        )

    need(
        manifest(DIST)==frozen_manifest,
        "Copied artifact mismatch"
    )

    record("SIMULATOR_PAYLOAD_COPY","56/56 PASS")

    progress(78,"Preparing WeChat import configuration")

    frozen_config = load(
        DIST/"project.config.json"
    )

    need(
        bool(frozen_config.get("appid"))
        and frozen_config.get("setting",{})
            .get("urlCheck") is True,
        "Frozen project configuration invalid"
    )

    project_config = {
        "appid":frozen_config["appid"],
        "projectname":"btwn-unified-u10-test",
        "compileType":"miniprogram",
        "miniprogramRoot":"dist/",
        "setting":{"urlCheck":True}
    }

    (PROJECT/"project.config.json").write_text(
        json.dumps(project_config,indent=2),
        encoding="utf-8"
    )

    app = load(DIST/"app.json")

    expected_pages = {
        "pages/index/index",
        "pages/decisions/index",
        "pages/love-bank/index",
        "pages/profile/index",
        "pages/couple-link/index",
        "pages/decision-invite/index",
        "pages/my-proposal/index",
        "pages/decision-recommendation/index",
        "pages/decision-outcome/index"
    }

    need(
        set(app.get("pages",[]))==expected_pages,
        "Page registry mismatch"
    )

    for page in expected_pages:
        for suffix in (".js",".json",".wxml"):
            need(
                (DIST/(page+suffix)).is_file(),
                "Compiled page file missing"
            )

    record("PAGE_REGISTRY","9/9 PASS")
    record("COMPILED_PAGE_FILES","27/27 PASS")
    record("IMPORT_APPID_MATCH","PASS")
    record("URL_CHECK","ENABLED")

    progress(92,"Verifying originals and prepared workspace")

    verify_sources()

    need(
        manifest(FROZEN)==frozen_manifest,
        "Frozen original modified"
    )

    need(
        manifest(DIST)==frozen_manifest,
        "Simulator payload modified"
    )

    (RUN/"SIMULATOR_PAYLOAD_SHA256.json").write_text(
        json.dumps(frozen_manifest,indent=2),
        encoding="utf-8"
    )

    (RUN/"IMPORT_GATE.json").write_text(
        json.dumps({
            "status":"PASS",
            "project_path":str(PROJECT),
            "build_fingerprint":FINGERPRINT,
            "payload_files":56,
            "url_check":True,
            "real_login_verified":False
        },indent=2),
        encoding="utf-8"
    )

    record("SOURCE_MANIFEST_AFTER","139/139 PASS")
    record("FROZEN_ARTIFACT_AFTER","56/56 PASS")
    record("SIMULATOR_PAYLOAD_AFTER","56/56 PASS")
    record("CHECKPOINT_UNCHANGED","PASS")

    exit_code = 0

except Exception as error:
    record("FAILED_STAGE",phase)
    record("ERROR_TYPE",type(error).__name__)

    if isinstance(error,RuntimeError):
        record("ERROR",str(error))

finally:
    record("TARO_BUILD_REPEATED","NO")
    record("DEPENDENCIES_INSTALLED","NO")
    record("DATABASE_MODIFIED","NO")
    record("CONTAINERS_MODIFIED","NO")
    record("TAILSCALE_CONFIG_MODIFIED","NO")
    record("REAL_WECHAT_LOGIN","PENDING_U10B")
    record("RELEASE_GATE","V1_NO_GO")

    record(
        "U10A_PREPARATION_STATUS",
        "PASS" if exit_code==0 else "FAIL"
    )

    record("ELAPSED_SECONDS",round(time.monotonic()-START,2))
    record("EXIT_CODE",exit_code)

    if exit_code==0:
        record("IMPORT_PROJECT_PATH",str(PROJECT))

    record("EVIDENCE_PATH",str(RUN))

    report = "\n".join(
        ["===== BTWN U10A FINAL REPORT ====="]
        + [f"{k}: {v}" for k,v in results]
        + ["===== END FINAL REPORT ====="]
    )

    (RUN/"FINAL_REPORT.txt").write_text(
        report,encoding="utf-8"
    )

    if exit_code==0:
        progress(100,"Simulator workspace ready")

    print("\n\n"+report,flush=True)

raise SystemExit(exit_code)
