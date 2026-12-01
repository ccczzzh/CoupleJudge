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
from uuid import uuid4
from urllib.parse import urlsplit

ROOT = Path.cwd().resolve()

STAGE = ROOT / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"

BASE = ROOT / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

U5C = ROOT / "Testing/Runs/B4_UNIFIED_U5C_R1_20261127_112603_133d302e"

U8 = ROOT / "Testing/Runs/B4_UNIFIED_U8_R1_20261127_121059_8a5d8d05"

BUILD = U5C / "frontend"
DEPS = BUILD / "node_modules"
DIST = BUILD / "dist"

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U9A_R1_" + STAMP)

RUN.mkdir(parents=True, exist_ok=False)

FROZEN = RUN / "frozen_weapp"

PAGES = [
    "index",
    "decisions",
    "love-bank",
    "profile",
    "couple-link",
    "decision-invite",
    "my-proposal",
    "decision-recommendation",
    "decision-outcome"
]

START = time.monotonic()

results = []
exit_code = 1
stop = threading.Event()
lock = threading.Lock()

state = {
    "percent": 0,
    "message": "Initializing"
}

probe_path = BUILD / ".env.production.local"
probe_created = False
probe_digest = None

build_before = None

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def record(key, value):
    results.append((key, value))

def sha(path):
    h = hashlib.sha256()

    with path.open("rb") as f:
        for block in iter(
            lambda: f.read(1024 * 1024), b""
        ):
            h.update(block)

    return h.hexdigest()

def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def save_json(name, value):
    with (RUN / name).open(
        "x", encoding="utf-8"
    ) as f:
        json.dump(
            value, f,
            indent=2, ensure_ascii=True
        )

def duration(seconds):
    seconds = max(0, int(seconds))
    return (
        f"{seconds // 3600:02d}:"
        f"{seconds % 3600 // 60:02d}:"
        f"{seconds % 60:02d}"
    )

def display():
    with lock:
        p = state["percent"]
        filled = int(30 * p / 100)
        bar = "#" * filled + "-" * (30-filled)

        elapsed = duration(
            time.monotonic() - START
        )

        text = (
            f"[{bar}] {p:5.1f}% | "
            f"{state['message']} | "
            f"Elapsed {elapsed}"
        )

        print(
            "\r" + text.ljust(165),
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

def git(*args):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args],
        stderr=subprocess.PIPE,
        timeout=30
    ).decode("utf-8").strip()

def files_under(folder):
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
            yield Path(parent) / name

def manifest(folder):
    return {
        p.relative_to(folder).as_posix(): sha(p)
        for p in files_under(folder)
    }

def verify_source():
    expected = read_json(
        BASE / "SOURCE_INTEGRATED_SHA256.json"
    )

    need(
        len(expected) == 139
        and manifest(STAGE) == expected,
        "Candidate source mismatch"
    )

    need(
        git("rev-parse", "HEAD") == CHECKPOINT,
        "Checkpoint mismatch"
    )

    need(
        git(
            "status", "--porcelain",
            "--untracked-files=no"
        ) == "",
        "Tracked source changed"
    )

    return expected

def verify_inputs(expected):
    frozen = read_json(
        U5C / "BUILD_SOURCE_SHA256.json"
    )

    need(
        isinstance(frozen, dict)
        and len(frozen) == 50,
        "Invalid U5C frozen input manifest"
    )

    frontend = {
        k.removeprefix("frontend/"): v
        for k, v in expected.items()
        if k.startswith("frontend/")
    }

    need(
        len(frontend) == 47
        and all(
            frozen.get(k) == v
            for k, v in frontend.items()
        ),
        "Frontend manifest mismatch"
    )

    for name, digest in frozen.items():
        p = (BUILD / name).resolve()

        need(
            p.is_relative_to(BUILD.resolve())
            and p.is_file()
            and sha(p) == digest,
            "Frozen build input mismatch: " + name
        )

    need(
        not (
            BUILD / "project.private.config.json"
        ).exists(),
        "Unexpected private configuration"
    )

    return frozen

def check_gate(folder, markers):
    text = (
        folder / "FINAL_REPORT.txt"
    ).read_text(encoding="utf-8-sig")

    need(
        all(marker in text for marker in markers),
        "Previous gate missing"
    )

def dependency_check():
    expected = read_json(
        U5C / "DEPENDENCY_MANIFEST.json"
    )

    if (
        isinstance(expected, dict)
        and isinstance(expected.get("files"), dict)
    ):
        expected = expected["files"]

    need(
        isinstance(expected, dict)
        and len(expected) == 48132
        and all(
            isinstance(v, str)
            and re.fullmatch(
                r"[0-9a-fA-F]{64}", v
            )
            for v in expected.values()
        ),
        "Unexpected dependency manifest format"
    )

    total = len(expected)
    count = 0
    seen = set()

    started = time.monotonic()
    last_update = started

    for p in files_under(DEPS):
        name = p.relative_to(DEPS).as_posix()

        need(
            name in expected,
            "Unexpected dependency: " + name
        )

        need(
            sha(p) == expected[name].lower(),
            "Dependency hash mismatch: " + name
        )

        seen.add(name)
        count += 1

        now = time.monotonic()

        if (
            count == total
            or now - last_update >= 1
        ):
            elapsed = now - started
            ratio = count / total

            eta = (
                elapsed * (total-count) / count
                if count else 0
            )

            progress(
                15 + 35 * ratio,
                f"Dependencies {count}/{total} "
                f"({100*ratio:.1f}%) | "
                f"ETA {duration(eta)}"
            )

            last_update = now

    need(
        seen == set(expected),
        "Dependency files missing"
    )

    record(
        "DEPENDENCY_PREBUILD_INTEGRITY",
        f"{count}/{total} PASS"
    )

def controlled_env():
    allowed = {
        "PATH", "SYSTEMROOT", "WINDIR",
        "COMSPEC", "PATHEXT", "SYSTEMDRIVE",
        "OS", "PROCESSOR_ARCHITECTURE",
        "NUMBER_OF_PROCESSORS"
    }

    env = {
        k: v for k, v in os.environ.items()
        if k.upper() in allowed
    }

    tmp = RUN / "tmp"
    tmp.mkdir()

    for name in (
        "HOME", "USERPROFILE", "APPDATA",
        "LOCALAPPDATA", "TEMP", "TMP"
    ):
        env[name] = str(tmp)

    env.update({
        "CI": "true",
        "NODE_ENV": "production",
        "TARO_ENV": "weapp",
        "npm_config_offline": "true"
    })

    return env

def validate_dist(folder, endpoint, appid, sentinel):
    need(folder.is_dir(), "Build output missing")

    inventory = manifest(folder)

    need(
        "app.js" in inventory
        and "app.json" in inventory,
        "Application entrypoint missing"
    )

    config = read_json(folder / "app.json")

    need(
        config.get("pages") ==
        ["pages/" + p + "/index" for p in PAGES],
        "Compiled page registry mismatch"
    )

    for page in PAGES:
        for ext in ("js", "json", "wxml"):
            name = f"pages/{page}/index.{ext}"
            p = folder / name

            need(
                p.is_file()
                and p.stat().st_size > 0,
                "Compiled page missing: " + name
            )

    icons = set()

    for item in config.get(
        "tabBar", {}
    ).get("list", []):
        for field in (
            "iconPath", "selectedIconPath"
        ):
            if item.get(field):
                name = item[field].lstrip("/")

                need(
                    name in inventory,
                    "Tab icon missing"
                )

                icons.add(name)

    need(bool(icons), "Tab icons not found")

    project = read_json(
        folder / "project.config.json"
    )

    need(
        project.get("appid") == appid,
        "Compiled AppID mismatch"
    )

    need(
        project.get(
            "setting", {}
        ).get("urlCheck") is True,
        "HTTPS URL check not enabled"
    )

    need(
        not (
            folder / "project.private.config.json"
        ).exists(),
        "Unexpected private project file"
    )

    matches = 0

    for p in folder.rglob("*.js"):
        text = p.read_text(
            encoding="utf-8",
            errors="replace"
        )

        if endpoint in text:
            matches += 1

        need(
            sentinel not in text,
            "Conflicting dotenv endpoint compiled"
        )

        need(
            re.search(
                r'process\s*\.\s*env\s*'
                r'(?:\.\s*TARO_APP_API_BASE_URL'
                r'|\[\s*["\']TARO_APP_API_BASE_URL'
                r'["\']\s*\])',
                text
            ) is None,
            "Unresolved API runtime environment"
        )

    need(
        matches > 0,
        "Expected API endpoint absent from JavaScript"
    )

    return inventory, matches, len(icons)

try:
    progress(2, "Verifying candidate source")

    expected = verify_source()

    record(
        "SOURCE_MANIFEST_BEFORE",
        "139/139 PASS"
    )

    check_gate(
        U8,
        (
            "U8_STATUS: PASS",
            "TYPESCRIPT_ERRORS: 0",
            "EXIT_CODE: 0"
        )
    )

    check_gate(
        U5C,
        (
            "U5C_STATUS: PASS",
            "DEPENDENCY_MANIFEST: PASS",
            "EXIT_CODE: 0"
        )
    )

    record("U8_GATE", "PASS")
    record("U5C_GATE", "PASS")

    progress(8, "Verifying frozen build inputs")

    build_before = verify_inputs(expected)

    need(
        not DIST.exists(),
        "Existing dist detected; refusing overwrite"
    )

    for name in (
        ".env",
        ".env.local",
        ".env.production.local"
    ):
        need(
            not (BUILD / name).exists(),
            "Unexpected dotenv override file"
        )

    record("FROZEN_INPUTS_BEFORE", "50/50 PASS")

    progress(15, "Checking dependency integrity")

    dependency_check()

    progress(52, "Preparing production build configuration")

    env_values = {}

    for line in (
        BUILD / ".env.production"
    ).read_text(
        encoding="utf-8-sig"
    ).splitlines():

        if not line.strip() or line.startswith("#"):
            continue

        key, separator, value = line.partition("=")

        need(
            separator == "=",
            "Invalid dotenv input"
        )

        env_values[key.strip()] = (
            value.strip().strip('"').strip("'")
        )

    endpoint = env_values["TARO_APP_API_BASE_URL"]
    appid = env_values["TARO_APP_ID"]

    url = urlsplit(endpoint)

    need(
        url.scheme == "https"
        and bool(url.hostname)
        and url.username is None
        and url.password is None
        and not url.query
        and not url.fragment,
        "Invalid test HTTPS endpoint"
    )

    need(
        re.fullmatch(
            r"wx[0-9a-fA-F]{16}", appid
        ) is not None,
        "Invalid test AppID"
    )

    project = read_json(
        BUILD / "project.config.json"
    )

    need(
        project["appid"] == appid
        and project["setting"]["urlCheck"] is True,
        "Test configuration mismatch"
    )

    node = shutil.which("node")

    need(node is not None, "Node unavailable")

    taro_root = DEPS / "@tarojs/cli"

    package = read_json(
        taro_root / "package.json"
    )

    need(
        package["version"] == "4.3.0",
        "Taro version changed"
    )

    entry = package["bin"]

    if isinstance(entry, dict):
        entry = entry["taro"]

    cli = (taro_root / entry).resolve()

    need(
        cli.is_file()
        and cli.is_relative_to(DEPS.resolve()),
        "Invalid Taro CLI entrypoint"
    )

    record("TARO_VERSION", package["version"])
    record("TEST_HTTPS_FORMAT", "PASS")
    record("TEST_APPID_FORMAT", "PASS")

    env = controlled_env()

    env.update({
        "TARO_APP_API_BASE_URL": endpoint,
        "TARO_APP_ID": appid
    })

    # An intentionally conflicting, non-routable
    # dotenv fixture. The original production dotenv
    # file is not modified.

    sentinel = "https://btwn-u9-conflict.invalid"

    fake_appid = "wx0000000000000000"

    if fake_appid == appid:
        fake_appid = "wx1111111111111111"

    fixture = (
        "TARO_APP_API_BASE_URL=" + sentinel + "\n"
        "TARO_APP_ID=" + fake_appid + "\n"
    )

    with probe_path.open(
        "x", encoding="ascii"
    ) as f:
        probe_created = True
        f.write(fixture)

    probe_digest = sha(probe_path)

    record("DOTENV_CONFLICT_FIXTURE", "CREATED")

    # Observe the real CLI reading the conflict fixture.
    # This does not change the content returned by fs.

    witness = RUN / "dotenv-read-witness.cjs"

    witness.write_text(r"""
const fs = require('fs');
const path = require('path');
const { fileURLToPath } = require('url');

const original = fs.readFileSync;

const expected = path.resolve(
    process.env.BTWN_U9_PROBE_FILE
).toLowerCase();

fs.readFileSync = function(file, ...args) {
    const value = original.call(this, file, ...args);

    let actual = file;

    if (file instanceof URL) {
        actual = fileURLToPath(file);
    }

    if (Buffer.isBuffer(actual)) {
        actual = actual.toString();
    }

    if (
        typeof actual === 'string' &&
        path.resolve(actual).toLowerCase() === expected
    ) {
        fs.appendFileSync(
            process.env.BTWN_U9_PROBE_LOG,
            'DOTENV_FIXTURE_READ\n'
        );
    }

    return value;
};
""", encoding="utf-8")

    witness_log = RUN / "DOTENV_READ_WITNESS.txt"

    env["BTWN_U9_PROBE_FILE"] = str(probe_path)
    env["BTWN_U9_PROBE_LOG"] = str(witness_log)

    command = [
        node,
        "--require", str(witness),
        str(cli),
        "build",
        "--type", "weapp",
        "--env", "production",
        "--mode", "production"
    ]

    save_json(
        "BUILD_COMMAND.json", command
    )

    progress(
        58,
        "Running real Taro production build"
    )

    log = RUN / "TARO_BUILD.log"

    with log.open("wb") as output:
        child = subprocess.Popen(
            command,
            cwd=BUILD,
            env=env,
            stdout=output,
            stderr=subprocess.STDOUT
        )

        started = time.monotonic()

        try:
            while child.poll() is None:
                elapsed = time.monotonic() - started

                if elapsed > 600:
                    raise RuntimeError(
                        "Taro build timeout"
                    )

                time.sleep(1)

        finally:
            if child.poll() is None:
                child.kill()
                child.wait()

        build_exit = child.returncode

    record("TARO_BUILD_EXIT_CODE", build_exit)

    need(
        build_exit == 0,
        "Taro build failed; inspect local TARO_BUILD.log"
    )

    record("FULL_TARO_BUILD", "PASS")

    progress(
        80,
        "Verifying compiled pages and static endpoint"
    )

    inventory, matches, icons = validate_dist(
        DIST, endpoint, appid, sentinel
    )

    record("COMPILED_PAGES", "9/9 PASS")
    record("COMPILED_PAGE_FILES", "27/27 PASS")
    record("TAB_ICON_FILES", icons)
    record("TAB_ICON_FILES_VERIFIED", "PASS")
    record("STATIC_API_ENDPOINT", "PASS")
    record("API_ENDPOINT_MATCHING_JS_FILES", matches)
    record("UNRESOLVED_API_ENVIRONMENT", "NONE")
    record("COMPILED_APPID", "PASS")
    record("COMPILED_URL_CHECK", "ENABLED")

    need(
        witness_log.is_file()
        and "DOTENV_FIXTURE_READ" in
        witness_log.read_text(encoding="utf-8"),
        "Real dotenv fixture read not witnessed"
    )

    record("REAL_TARO_DOTENV_FIXTURE_READ", "PASS")
    record("REAL_TARO_DOTENV_PRECEDENCE", "PASS")
    record("CONFLICTING_API_ENDPOINT_EXCLUDED", "PASS")
    record("CONFLICTING_APPID_EXCLUDED", "PASS")

    progress(
        88,
        "Freezing verified build artifact"
    )

    shutil.copytree(DIST, FROZEN)

    frozen_inventory = manifest(FROZEN)

    need(
        frozen_inventory == inventory,
        "Frozen artifact differs from compiled output"
    )

    save_json(
        "DIST_SHA256.json",
        frozen_inventory
    )

    canonical = json.dumps(
        frozen_inventory,
        sort_keys=True,
        separators=(",", ":")
    ).encode("utf-8")

    fingerprint = hashlib.sha256(
        canonical
    ).hexdigest()

    record("DIST_FILE_COUNT", len(inventory))
    record("FROZEN_ARTIFACT_INTEGRITY", "PASS")
    record("BUILD_FINGERPRINT_SHA256", fingerprint)
    record("FROZEN_ARTIFACT_PATH", str(FROZEN))

    exit_code = 0

except Exception as error:
    record("ERROR_TYPE", type(error).__name__)
    record("FAILED_STAGE", state["message"])
    record("ERROR", str(error))

finally:
    try:
        if probe_created:
            need(
                probe_path.is_file()
                and sha(probe_path) == probe_digest,
                "Temporary fixture changed"
            )

            # Preserve, rather than discard, our own
            # temporary fixture as test evidence.

            shutil.move(
                str(probe_path),
                str(RUN / "dotenv-conflict-fixture.txt")
            )

            record("TEMP_DOTENV_FIXTURE_ARCHIVED", "PASS")

        progress(
            97 if exit_code == 0
            else state["percent"],
            "Final integrity checks"
        )

        expected = verify_source()

        record(
            "SOURCE_MANIFEST_AFTER",
            "139/139 PASS"
        )

        record("CHECKPOINT_UNCHANGED", "PASS")

        if build_before is not None:
            need(
                verify_inputs(expected) == build_before,
                "Frozen build input changed"
            )

            record("FROZEN_INPUTS_AFTER", "50/50 PASS")

    except Exception as error:
        record("FINAL_INTEGRITY", "FAIL")
        record("FINAL_ERROR", str(error))
        exit_code = 1

    stop.set()
    thread.join(timeout=6)

    record("DEPENDENCY_RECOPY", "NO")
    record("DEPENDENCY_POSTBUILD_REHASH", "NOT_PERFORMED")
    record("ACTUAL_BUILD_CONFIG_DISCLOSED", "NO")
    record("DATABASE_ACCESSED_BY_RUNNER", "NO")
    record("LIVE_HTTPS_CONNECTION", "PENDING_U9B")
    record("SIMULATOR_TEST", "PENDING_U10")
    record("PHYSICAL_DEVICE_TEST", "PENDING_U11")
    record("RELEASE_GATE", "V1_NO_GO")

    record(
        "U9A_STATUS",
        "PASS" if exit_code == 0 else "FAIL"
    )

    record("EXIT_CODE", exit_code)
    record("EVIDENCE_PATH", str(RUN))

    report = "\n".join(
        ["===== BTWN U9A FINAL REPORT ====="]
        + [f"{k}: {v}" for k, v in results]
        + ["===== END FINAL REPORT ====="]
    )

    (RUN / "FINAL_REPORT.txt").write_text(
        report, encoding="utf-8"
    )

    progress(
        100 if exit_code == 0
        else state["percent"],
        "Completed" if exit_code == 0 else "Failed"
    )

    print("\n\n" + report, flush=True)

raise SystemExit(exit_code)
