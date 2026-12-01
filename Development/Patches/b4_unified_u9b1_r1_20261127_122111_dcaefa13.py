import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time

from pathlib import Path
from datetime import datetime
from urllib.parse import urlsplit
from uuid import uuid4

ROOT = Path.cwd().resolve()

STAGE = ROOT / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"

BASE = ROOT / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

U5C = ROOT / "Testing/Runs/B4_UNIFIED_U5C_R1_20261127_112603_133d302e"

U9A = ROOT / "Testing/Runs/B4_UNIFIED_U9A_R1_20261127_121749_886e3984"

FROZEN = U9A / "frozen_weapp"

HISTORICAL = ROOT / "Development/Stage/B4_9B5_UNLINK_UI_R1_20261125_225009_f9078e24"

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

FINGERPRINT = "0868263fdb577cd8151009676ce85cf0cddad10817d9c8b4e98c017fac55a609"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U9B1_R1_" + STAMP)

RUN.mkdir(parents=True, exist_ok=False)

START = time.monotonic()
results = []
state = {"percent": 0, "message": "Initializing"}
stop = threading.Event()
lock = threading.Lock()

exit_code = 1
before_containers = None
image_reuse = False
owned = None
nonce = uuid4().hex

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
        percent = state["percent"]
        filled = int(30 * percent / 100)

        bar = "#" * filled + "-" * (30-filled)

        elapsed = int(time.monotonic() - START)

        print(
            "\r" + (
                f"[{bar}] {percent:5.1f}% | "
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

def command(args, timeout=30, check=True):
    result = subprocess.run(
        list(map(str, args)),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout
    )

    if check:
        need(
            result.returncode == 0,
            "Command failed: " + str(args[0])
        )

    return result

def docker(*args, timeout=30, check=True):
    return command(
        ["docker", *args],
        timeout=timeout,
        check=check
    )

def containers():
    output = docker(
        "ps", "-a", "--no-trunc",
        "--format",
        "{{.ID}}|{{.Names}}|{{.State}}"
    ).stdout

    return sorted(
        line for line in output.splitlines()
        if line.strip()
    )

def manifest(folder):
    result = {}

    for parent, dirs, files in os.walk(
        folder, followlinks=False
    ):
        for name in dirs + files:
            p = Path(parent) / name

            need(
                not p.is_symlink()
                and not (
                    getattr(
                        p.lstat(),
                        "st_file_attributes", 0
                    ) & 0x400
                ),
                "Unexpected reparse point"
            )

        for name in files:
            p = Path(parent) / name

            result[
                p.relative_to(folder).as_posix()
            ] = sha(p)

    return result

def verify_source():
    expected = read_json(
        BASE / "SOURCE_INTEGRATED_SHA256.json"
    )

    need(
        len(expected) == 139
        and manifest(STAGE) == expected,
        "Candidate source mismatch"
    )

    head = command([
        "git", "-C", ROOT,
        "rev-parse", "HEAD"
    ]).stdout.strip()

    need(
        head == CHECKPOINT,
        "Checkpoint mismatch"
    )

    status = command([
        "git", "-C", ROOT,
        "status", "--porcelain",
        "--untracked-files=no"
    ]).stdout.strip()

    need(not status, "Tracked source changed")

    return expected

def verify_frozen():
    expected = read_json(
        U9A / "DIST_SHA256.json"
    )

    actual = manifest(FROZEN)

    need(
        len(actual) == 56
        and actual == expected,
        "Frozen artifact mismatch"
    )

    canonical = json.dumps(
        actual,
        sort_keys=True,
        separators=(",", ":")
    ).encode("utf-8")

    need(
        hashlib.sha256(canonical).hexdigest()
        == FINGERPRINT,
        "Build fingerprint mismatch"
    )

try:
    progress(2, "Verifying U9A gate")

    prior = (
        U9A / "FINAL_REPORT.txt"
    ).read_text(encoding="utf-8-sig")

    need(
        "U9A_STATUS: PASS" in prior
        and "EXIT_CODE: 0" in prior
        and FINGERPRINT in prior,
        "U9A gate missing"
    )

    record("U9A_GATE", "PASS")

    progress(8, "Verifying candidate and frozen artifact")

    expected = verify_source()
    verify_frozen()

    record("SOURCE_MANIFEST_BEFORE", "139/139 PASS")
    record("FROZEN_ARTIFACT_BEFORE", "56/56 PASS")
    record("BUILD_FINGERPRINT", FINGERPRINT)

    progress(15, "Checking endpoint and deployment configuration")

    env_values = {}

    for line in (
        U5C / "frontend/.env.production"
    ).read_text(
        encoding="utf-8-sig"
    ).splitlines():

        if not line.strip() or line.startswith("#"):
            continue

        key, separator, value = line.partition("=")

        if separator:
            env_values[key.strip()] = (
                value.strip().strip('"').strip("'")
            )

    endpoint = urlsplit(
        env_values["TARO_APP_API_BASE_URL"]
    )

    need(
        endpoint.scheme == "https"
        and endpoint.hostname is not None
        and endpoint.username is None
        and endpoint.password is None
        and not endpoint.query
        and not endpoint.fragment,
        "Invalid frozen endpoint"
    )

    need(
        endpoint.hostname.endswith(".ts.net")
        and endpoint.port == 8443,
        "Unexpected historical HTTPS target"
    )

    record("FROZEN_HTTPS_TARGET_FORMAT", "PASS")
    record("FROZEN_HTTPS_PORT", endpoint.port)

    appid = env_values["TARO_APP_ID"]

    project = read_json(
        FROZEN / "project.config.json"
    )

    need(
        project.get("appid") == appid
        and project["setting"]["urlCheck"] is True,
        "Frozen project configuration mismatch"
    )

    record("FROZEN_APPID_MATCH", "PASS")
    record("URL_CHECK", "ENABLED")

    deployment = HISTORICAL / "deployment"

    deployment_expected = read_json(
        HISTORICAL / "deployment_manifest.json"
    )

    need(
        manifest(deployment) == deployment_expected,
        "Historical deployment manifest mismatch"
    )

    nginx = deployment / "nginx.conf"

    need(nginx.is_file(), "Nginx configuration missing")

    record(
        "DEPLOYMENT_FILES",
        len(deployment_expected)
    )

    record("DEPLOYMENT_MANIFEST", "PASS")
    record("NGINX_CONFIG_SHA256", sha(nginx))

    progress(25, "Inspecting Docker inventory")

    before_containers = containers()

    record(
        "PREEXISTING_CONTAINER_COUNT",
        len(before_containers)
    )

    need(
        docker(
            "info", "--format", "{{.OSType}}"
        ).stdout.strip() == "linux",
        "Docker Linux engine unavailable"
    )

    record("DOCKER_LINUX_ENGINE", "PASS")

    images = {
        "MYSQL": "sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b",
        "NGINX": "sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3"
    }

    for name, image in images.items():
        check = docker(
            "image", "inspect",
            image,
            "--format", "{{.Id}}",
            check=False
        )

        available = (
            check.returncode == 0
            and check.stdout.strip() == image
        )

        record(
            name + "_PINNED_IMAGE",
            "AVAILABLE" if available else "MISSING"
        )

    historical_names = [
        "btwn-b6d-auth-a95760f3badd",
        "btwn-b6d-api-a95760f3badd",
        "btwn-b6d-proxy-a95760f3badd",
        "btwn-b6d-db-a95760f3badd"
    ]

    historical_inventory = {}

    for name in historical_names:
        check = docker(
            "inspect", "--type", "container",
            "--format",
            "{{.Image}}|{{.State.Status}}",
            name,
            check=False
        )

        if check.returncode != 0:
            historical_inventory[name] = {
                "exists": False
            }

            continue

        image, status = (
            check.stdout.strip().split("|", 1)
        )

        historical_inventory[name] = {
            "exists": True,
            "image": image,
            "state": status
        }

        record(
            "HISTORICAL_" +
            name.split("-")[2].upper(),
            status.upper()
        )

    save_json(
        "HISTORICAL_CONTAINER_INVENTORY.json",
        historical_inventory
    )

    auth = historical_inventory[
        historical_names[0]
    ]

    progress(40, "Checking historical backend image identity")

    if auth.get("exists"):
        image = auth["image"]

        check = docker(
            "image", "inspect",
            "--format", "{{.Id}}",
            image, check=False
        )

        if check.returncode == 0:
            need(
                check.stdout.strip() == image,
                "Historical image identity mismatch"
            )

            record("HISTORICAL_BACKEND_IMAGE", image)

            # Create, but DO NOT start, a new owned
            # container to inspect its application bytes.

            name = "btwn-u9b1-inspect-" + nonce[:12]

            created = docker(
                "create",
                "--pull=never",
                "--network", "none",
                "--name", name,
                "--label", "btwn.u9b1.nonce=" + nonce,
                "--entrypoint", "python",
                image,
                "-B", "--version",
                timeout=60
            ).stdout.strip()

            need(
                re.fullmatch(r"[0-9a-f]{64}", created)
                is not None,
                "Invalid owned container identity"
            )

            owned = created

            identity = docker(
                "inspect",
                "--format",
                '{{.Id}}|{{.Image}}|{{index .Config.Labels "btwn.u9b1.nonce"}}|{{.State.Status}}',
                owned
            ).stdout.strip()

            need(
                identity ==
                f"{owned}|{image}|{nonce}|created",
                "Inspection container ownership mismatch"
            )

            output = RUN / "image_app"

            output.mkdir()

            docker(
                "cp",
                owned + ":/app/app/.",
                output,
                timeout=120
            )

            actual = manifest(output)

            wanted = {
                k.removeprefix("backend/app/"): v
                for k, v in expected.items()
                if k.startswith("backend/app/")
            }

            changed = sorted(
                k for k in set(actual) & set(wanted)
                if actual[k] != wanted[k]
            )

            missing = sorted(
                set(wanted) - set(actual)
            )

            extra = sorted(
                set(actual) - set(wanted)
            )

            image_reuse = (
                actual == wanted
            )

            record(
                "IMAGE_APP_EXPECTED_FILES",
                len(wanted)
            )

            record(
                "IMAGE_APP_ACTUAL_FILES",
                len(actual)
            )

            record(
                "IMAGE_APP_CHANGED_FILES",
                len(changed)
            )

            record(
                "IMAGE_APP_MISSING_FILES",
                len(missing)
            )

            record(
                "IMAGE_APP_EXTRA_FILES",
                len(extra)
            )

            record(
                "IMAGE_APP_SOURCE_IDENTITY",
                "PASS" if image_reuse else "MISMATCH"
            )

            save_json(
                "IMAGE_SOURCE_COMPARISON.json",
                {
                    "expected_count": len(wanted),
                    "actual_count": len(actual),
                    "changed": changed,
                    "missing": missing,
                    "extra": extra,
                    "exact_match": image_reuse
                }
            )

            for file in (changed + missing + extra)[:20]:
                record("IMAGE_DIFFERENCE", file)

        else:
            record(
                "HISTORICAL_BACKEND_IMAGE",
                "MISSING"
            )

    else:
        record(
            "HISTORICAL_BACKEND_IMAGE",
            "CONTAINER_NOT_FOUND"
        )

    progress(70, "Checking Tailscale status without changes")

    tailscale = shutil.which("tailscale")

    if not tailscale:
        candidate = Path(
            r"C:\Program Files\Tailscale\tailscale.exe"
        )

        if candidate.is_file():
            tailscale = str(candidate)

    if tailscale:
        status = command(
            [tailscale, "status", "--json"],
            timeout=20,
            check=False
        )

        record("TAILSCALE_EXECUTABLE", "FOUND")

        try:
            info = json.loads(status.stdout)

            backend_state = info.get(
                "BackendState", "UNKNOWN"
            )

            dns = (
                info.get("Self") or {}
            ).get("DNSName", "").rstrip(".")

            record(
                "TAILSCALE_BACKEND_STATE",
                backend_state
            )

            record(
                "TAILSCALE_HOST_MATCH",
                "PASS" if dns.lower() ==
                endpoint.hostname.lower()
                else "NOT_CONFIRMED"
            )

        except (ValueError, TypeError):
            record(
                "TAILSCALE_BACKEND_STATE",
                "NOT_AVAILABLE"
            )

        serve = command(
            [tailscale, "serve", "status", "--json"],
            timeout=20,
            check=False
        )

        try:
            configuration = json.loads(
                serve.stdout
            )

            tcp = configuration.get("TCP") or {}

            record(
                "TAILSCALE_SERVE_443_PRESENT",
                "YES" if "443" in tcp else "NO"
            )

            record(
                "TAILSCALE_SERVE_8443_PRESENT",
                "YES" if "8443" in tcp else "NO"
            )

            web = configuration.get("Web") or {}

            target = (
                endpoint.hostname + ":8443"
            ).lower()

            matched = [
                entry for key, entry in web.items()
                if key.lower() == target
            ]

            handlers = (
                matched[0].get("Handlers") or {}
            ) if matched else {}

            record(
                "HTTPS_8443_ROOT_ROUTE_PRESENT",
                "YES" if "/" in handlers else "NO"
            )

            record(
                "HTTPS_8443_FUNNEL_ENABLED",
                "YES" if any(
                    bool(value)
                    for key, value in (
                        configuration.get(
                            "AllowFunnel"
                        ) or {}
                    ).items()
                    if key.lower() == target
                ) else "NO"
            )

        except (ValueError, TypeError, AttributeError):
            record(
                "TAILSCALE_SERVE_STATUS",
                "NOT_AVAILABLE"
            )

    else:
        record(
            "TAILSCALE_EXECUTABLE",
            "NOT_FOUND"
        )

    progress(85, "Preparing next-stage decision")

    record(
        "BACKEND_IMAGE_REUSE_CANDIDATE",
        "YES" if image_reuse else "NO"
    )

    record(
        "NEXT_BACKEND_ACTION",
        "VERIFY_RUNTIME_AND_DEPLOYMENT"
        if image_reuse
        else "BUILD_NEW_CANDIDATE_IMAGE"
    )

    exit_code = 0

except Exception as error:
    record("ERROR_TYPE", type(error).__name__)
    record("FAILED_STAGE", state["message"])
    record("ERROR", str(error))

finally:
    if owned is not None:
        try:
            progress(
                state["percent"],
                "Cleaning owned inspection container"
            )

            identity = docker(
                "inspect",
                "--format",
                '{{.Id}}|{{index .Config.Labels "btwn.u9b1.nonce"}}|{{.State.Status}}',
                owned
            ).stdout.strip()

            need(
                identity == f"{owned}|{nonce}|created",
                "Inspection container cleanup identity mismatch"
            )

            docker("rm", owned)

            record(
                "OWNED_INSPECTION_CONTAINER_REMOVED",
                "PASS"
            )

        except Exception as error:
            record(
                "INSPECTION_CONTAINER_CLEANUP",
                "FAIL"
            )

            exit_code = 1

    try:
        progress(
            95 if exit_code == 0 else state["percent"],
            "Final integrity checks"
        )

        verify_source()
        verify_frozen()

        record("SOURCE_MANIFEST_AFTER", "139/139 PASS")
        record("FROZEN_ARTIFACT_AFTER", "56/56 PASS")
        record("CHECKPOINT_UNCHANGED", "PASS")

        if before_containers is not None:
            need(
                containers() == before_containers,
                "Container inventory changed"
            )

            record(
                "PREEXISTING_CONTAINERS_UNCHANGED",
                "PASS"
            )

    except Exception as error:
        record("FINAL_INTEGRITY", "FAIL")
        record("FINAL_ERROR", str(error))
        exit_code = 1

    stop.set()
    thread.join(timeout=6)

    record("EXISTING_CONTAINERS_STARTED", "NO")
    record("INSPECTION_CONTAINER_STARTED", "NO")
    record("DATABASE_ACCESSED", "NO")
    record("CREDENTIAL_VALUES_READ_BY_RUNNER", "NO")
    record("TAILSCALE_CONFIG_MODIFIED", "NO")
    record("LIVE_HTTPS_CONNECTION", "PENDING_U9B2")
    record("RELEASE_GATE", "V1_NO_GO")

    record(
        "U9B1_STATUS",
        "PASS" if exit_code == 0 else "FAIL"
    )

    record("EXIT_CODE", exit_code)
    record("EVIDENCE_PATH", str(RUN))

    report = "\n".join(
        ["===== BTWN U9B1 FINAL REPORT ====="]
        + [f"{k}: {v}" for k, v in results]
        + ["===== END FINAL REPORT ====="]
    )

    (RUN / "FINAL_REPORT.txt").write_text(
        report, encoding="utf-8"
    )

    progress(
        100 if exit_code == 0 else state["percent"],
        "Completed" if exit_code == 0 else "Failed"
    )

    print("\n\n" + report, flush=True)

raise SystemExit(exit_code)
