import hashlib
import json
import re
import shutil
import subprocess
import time
import urllib.request

from pathlib import Path
from datetime import datetime
from urllib.parse import urlsplit
from uuid import uuid4

ROOT = Path.cwd().resolve()

STACK = ROOT / "Testing/Runs/B4_UNIFIED_U9B2A_R2_20261127_131810_8c96d51c"

HTTPS = ROOT / "Testing/Runs/B4_UNIFIED_U9B2B_R2_20261127_134042_71ea1684"

BUILD = ROOT / "Testing/Runs/B4_UNIFIED_U9A_R1_20261127_121749_886e3984/frozen_weapp"

FINGERPRINT = "0868263fdb577cd8151009676ce85cf0cddad10817d9c8b4e98c017fac55a609"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U9B3A_R1_" + STAMP)

RUN.mkdir(parents=True,exist_ok=False)

START = time.monotonic()
results = []
exit_code = 1
phase = "Initializing"

def record(key,value):
    results.append((key,value))

def need(ok,message):
    if not ok:
        raise RuntimeError(message)

def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def progress(percent,message):
    global phase

    phase = message
    filled = int(30*percent/100)
    bar = "#"*filled+"-"*(30-filled)

    print(
        f"\r[{bar}] {percent:5.1f}% | "
        f"{message} | "
        f"{int(time.monotonic()-START)}s",
        end="",flush=True
    )

def command(*args,timeout=15):
    process = subprocess.run(
        list(map(str,args)),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout
    )

    need(
        process.returncode==0,
        "Command failed: "+Path(args[0]).name
        +" "+str(args[1])
    )

    return process.stdout.strip()

try:
    progress(5,"Verifying HTTPS acceptance gate")

    report = (
        HTTPS/"FINAL_REPORT.txt"
    ).read_text(encoding="utf-8-sig")

    for marker in (
        "U9B2B_STATUS: PASS",
        "TLS_CERTIFICATE_VERIFICATION: PASS",
        "PUBLIC_FUNNEL_8443: DISABLED",
        "EXIT_CODE: 0"
    ):
        need(marker in report,"HTTPS gate missing")

    gate = read_json(HTTPS/"HTTPS_HEALTH_GATE.json")

    need(
        gate["status"]=="PASS"
        and gate["build_fingerprint"]==FINGERPRINT
        and gate["proxy"]=="http://127.0.0.1:7140/health",
        "HTTPS gate mismatch"
    )

    record("U9B2B_GATE","PASS")

    progress(15,"Verifying owned test containers")

    ownership = read_json(STACK/"OWNERSHIP.json")

    need(
        ownership["build_fingerprint"]==FINGERPRINT,
        "Ownership fingerprint mismatch"
    )

    for role in ("db","api","proxy"):
        item = ownership["containers"][role]

        template = (
            '{{.Id}}|{{.Image}}|{{.State.Running}}|'
            '{{index .Config.Labels "btwn.u9.nonce"}}'
        )

        actual = command(
            "docker","inspect","--format",
            template,item["id"]
        )

        expected = "|".join([
            item["id"],
            item["image"],
            "true",
            ownership["nonce"]
        ])

        need(
            actual==expected,
            "Container identity mismatch: "+role
        )

    record("OWNED_TEST_CONTAINERS","3/3 PASS")

    progress(30,"Checking ignored WeChat configuration")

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
        "Local credential file missing or unsafe"
    )

    tracked = command(
        "git","ls-files","--","backend/.env"
    )

    need(not tracked,"Credential file is tracked by Git")

    ignored = command(
        "git","check-ignore","--","backend/.env"
    )

    need(
        ignored=="backend/.env",
        "Credential file is not Git ignored"
    )

    record("WECHAT_CONFIG_EXISTS","YES")
    record("WECHAT_CONFIG_TRACKED","NO")
    record("WECHAT_CONFIG_GIT_IGNORED","PASS")

    progress(45,"Checking credential presence and frozen AppID")

    wanted = {
        "COUPLEJUDGE_WECHAT_APP_ID",
        "COUPLEJUDGE_WECHAT_APP_SECRET"
    }

    values = {}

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
            key not in values,
            "Duplicate required configuration variable"
        )

        if (
            len(value)>=2
            and value[0] in ("'",'"')
            and value[-1]==value[0]
        ):
            value = value[1:-1]

        need(
            bool(value) and not any(
                c.isspace() for c in value
            ),
            "Required configuration is empty or ambiguous"
        )

        values[key] = value

    need(
        set(values)==wanted,
        "Required WeChat configuration missing"
    )

    frozen_config = read_json(
        BUILD/"project.config.json"
    )

    frozen_appid = frozen_config.get("appid")

    need(
        bool(frozen_appid)
        and frozen_appid==
            values["COUPLEJUDGE_WECHAT_APP_ID"],
        "Frozen AppID differs from backend configuration"
    )

    need(
        frozen_config.get("setting",{})
        .get("urlCheck") is True,
        "URL security checking disabled"
    )

    record("WECHAT_APP_ID_PRESENT","YES")
    record("WECHAT_APP_SECRET_PRESENT","YES")
    record("FROZEN_APPID_MATCH","PASS")
    record("URL_CHECK","ENABLED")

    # No credentials are written to the report.
    values.clear()

    progress(60,"Checking current Tailscale access state")

    ts = shutil.which("tailscale") or (
        r"C:\Program Files\Tailscale\tailscale.exe"
    )

    status = json.loads(
        command(ts,"status","--json")
    )

    need(
        status.get("BackendState")=="Running"
        and status.get("Self",{}).get("Online") is True,
        "Tailscale not connected"
    )

    own_host = (
        status["Self"].get("DNSName","")
        .rstrip(".").lower()
    )

    need(
        own_host+":8443"==gate["listener"].lower(),
        "Tailscale hostname mismatch"
    )

    peers = list((status.get("Peer") or {}).values())

    record("TAILSCALE_STATE","Running")
    record("TAILNET_VISIBLE_PEERS",len(peers))

    record(
        "TAILNET_VISIBLE_ONLINE_PEERS",
        sum(p.get("Online") is True for p in peers)
    )

    record(
        "TAILNET_ACCESS_POLICY",
        "MANUAL_REVIEW_REQUIRED"
    )

    progress(75,"Checking health-only private HTTPS routing")

    config = json.loads(
        command(ts,"serve","status","--json")
    )

    listener = gate["listener"]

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
        "Health-only route configuration changed"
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

    record("HEALTH_ONLY_ROUTING","PASS")
    record("PUBLIC_FUNNEL_8443","DISABLED")

    progress(90,"Confirming HTTPS health response")

    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({})
    )

    with opener.open(
        "https://"+listener+"/health",
        timeout=8
    ) as response:

        need(
            response.status==200,
            "HTTPS health failed"
        )

        body = json.loads(
            response.read(65536)
        )

        need(
            body.get("phase")=="B4.8B-supervised"
            and body.get("release_ready") is False,
            "Unexpected health response"
        )

    record("HTTPS_HEALTH","PASS")

    exit_code = 0

except Exception as error:
    record("FAILED_STAGE",phase)
    record("ERROR_TYPE",type(error).__name__)

    if isinstance(error,RuntimeError):
        record("ERROR",str(error))

finally:
    record("SECRET_VALUES_PRINTED","NO")
    record("CREDENTIALS_INJECTED","NO")
    record("CONTAINERS_MODIFIED","NO")
    record("TAILSCALE_CONFIG_MODIFIED","NO")
    record("BUSINESS_ROUTES_OPENED","NO")
    record("REAL_WECHAT_LOGIN","PENDING")
    record("RELEASE_GATE","V1_NO_GO")

    record(
        "U9B3A_STATUS",
        "PASS" if exit_code==0 else "FAIL"
    )

    record("ELAPSED_SECONDS",round(time.monotonic()-START,2))
    record("EXIT_CODE",exit_code)
    record("EVIDENCE_PATH",str(RUN))

    report = "\n".join(
        ["===== BTWN U9B3A FINAL REPORT ====="]
        + [f"{key}: {value}" for key,value in results]
        + ["===== END FINAL REPORT ====="]
    )

    (RUN/"FINAL_REPORT.txt").write_text(
        report,encoding="utf-8"
    )

    if exit_code==0:
        progress(100,"Completed")

    print("\n\n"+report,flush=True)

raise SystemExit(exit_code)
