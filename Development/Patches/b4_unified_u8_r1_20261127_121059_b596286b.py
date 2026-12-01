import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import threading

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd().resolve()

STAGE = ROOT / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"

BASE = ROOT / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

U5C = ROOT / "Testing/Runs/B4_UNIFIED_U5C_R1_20261127_112603_133d302e"

U7C = ROOT / "Testing/Runs/B4_UNIFIED_U7C_R2_20261127_120927_68a19982"

BUILD = U5C / "frontend"

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U8_R1_" + STAMP)

RUN.mkdir(parents=True, exist_ok=False)

START = time.monotonic()

results = []
exit_code = 1
state = {"percent": 0, "message": "Initializing"}
stop = threading.Event()
lock = threading.Lock()

def record(key, value):
    results.append((key, value))

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def display():
    with lock:
        p = state["percent"]
        filled = int(30 * p / 100)

        bar = "#" * filled + "-" * (30 - filled)
        elapsed = int(time.monotonic() - START)

        line = (
            f"[{bar}] {p:5.1f}% | "
            f"{state['message']} | {elapsed}s"
        )

        print("\r" + line.ljust(130), end="", flush=True)

def progress(percent, message):
    with lock:
        state["percent"] = percent
        state["message"] = message

    display()

def heartbeat():
    while not stop.wait(5):
        display()

thread = threading.Thread(target=heartbeat, daemon=True)
thread.start()

def git(*args):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args],
        stderr=subprocess.PIPE,
        timeout=30
    ).decode("utf-8").strip()

def manifest(folder):
    output = {}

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

            output[
                p.relative_to(folder).as_posix()
            ] = sha(p)

    return output

def verify_source():
    expected = read_json(
        BASE / "SOURCE_INTEGRATED_SHA256.json"
    )

    need(
        len(expected) == 139
        and manifest(STAGE) == expected,
        "Candidate manifest mismatch"
    )

    need(
        git("rev-parse", "HEAD") == CHECKPOINT,
        "Checkpoint mismatch"
    )

    need(
        git(
            "status",
            "--porcelain",
            "--untracked-files=no"
        ) == "",
        "Tracked source changed"
    )

    return expected

def verify_build(expected):
    frontend = {
        k.removeprefix("frontend/"): v
        for k, v in expected.items()
        if k.startswith("frontend/")
    }

    need(
        len(frontend) == 47,
        "Unexpected frontend source count"
    )

    for name, digest in frontend.items():
        path = BUILD / name

        need(
            path.is_file() and sha(path) == digest,
            "Build input mismatch: " + name
        )

    frozen = read_json(
        U5C / "BUILD_SOURCE_SHA256.json"
    )

    need(
        isinstance(frozen, dict)
        and len(frozen) == 50,
        "Unexpected U5C build manifest format"
    )

    for name, digest in frozen.items():
        path = (BUILD / name).resolve()

        need(
            path.is_relative_to(BUILD.resolve())
            and path.is_file(),
            "Invalid frozen input path"
        )

        need(
            sha(path) == digest,
            "Frozen input hash mismatch: " + name
        )

    need(
        not (BUILD / "dist").exists(),
        "Unexpected existing build output"
    )

    need(
        not (BUILD / "project.private.config.json").exists(),
        "Unexpected private project configuration"
    )

    return frozen

def controlled_env():
    allowed = {
        "PATH", "SYSTEMROOT", "WINDIR", "COMSPEC",
        "PATHEXT", "SYSTEMDRIVE", "OS",
        "PROCESSOR_ARCHITECTURE",
        "NUMBER_OF_PROCESSORS"
    }

    env = {
        k: v for k, v in os.environ.items()
        if k.upper() in allowed
    }

    tmp = RUN / "tmp"
    tmp.mkdir()

    for key in (
        "HOME", "USERPROFILE", "APPDATA",
        "LOCALAPPDATA", "TMP", "TEMP"
    ):
        env[key] = str(tmp)

    env["CI"] = "true"
    env["NODE_ENV"] = "production"
    env["TARO_ENV"] = "weapp"

    return env

build_before = None

try:
    progress(2, "Verifying candidate source")

    expected = verify_source()

    record("SOURCE_MANIFEST_BEFORE", "139/139 PASS")

    progress(8, "Verifying U5C and U7C gates")

    for folder, markers in (
        (
            U5C,
            (
                "U5C_STATUS: PASS",
                "DEPENDENCY_MANIFEST: PASS",
                "EXIT_CODE: 0"
            )
        ),
        (
            U7C,
            (
                "U7C_STATUS: PASS",
                "FULL_30_ROUTE_REGRESSION: PASS",
                "REGRESSION_GROUPS: 7/7",
                "EXIT_CODE: 0"
            )
        )
    ):
        text = (
            folder / "FINAL_REPORT.txt"
        ).read_text(encoding="utf-8-sig")

        need(
            all(marker in text for marker in markers),
            "Previous gate missing"
        )

    record("U5C_GATE", "PASS")
    record("U7C_GATE", "PASS")

    progress(15, "Verifying frozen frontend inputs")

    build_before = verify_build(expected)

    record("FRONTEND_SOURCE_INPUTS", "47/47 PASS")
    record("FROZEN_BUILD_INPUTS", "50/50 PASS")

    progress(22, "Checking Node and TypeScript")

    node = shutil.which("node")
    need(node is not None, "Node missing")

    node = str(Path(node).resolve())

    ts = BUILD / "node_modules/typescript"
    tsc = ts / "bin/tsc"
    config = BUILD / "tsconfig.json"

    need(tsc.is_file(), "Local TypeScript CLI missing")
    need(config.is_file(), "tsconfig.json missing")

    version = read_json(ts / "package.json")["version"]

    need(
        version == "5.9.3",
        "TypeScript version mismatch"
    )

    record("TYPESCRIPT_VERSION", version)

    env = controlled_env()

    node_version = subprocess.check_output(
        [node, "--version"],
        env=env,
        timeout=15,
        text=True
    ).strip()

    record("NODE_VERSION", node_version)

    cli_version = subprocess.check_output(
        [node, str(tsc), "--version"],
        cwd=BUILD,
        env=env,
        timeout=15,
        text=True
    ).strip()

    need(
        cli_version == "Version 5.9.3",
        "TypeScript executable mismatch"
    )

    record("TYPESCRIPT_CLI", "PASS")
    record("TSCONFIG_SHA256", sha(config))

    progress(30, "Resolving effective TypeScript configuration")

    resolved = subprocess.run(
        [
            node, str(tsc),
            "--showConfig",
            "--project", str(config)
        ],
        cwd=BUILD,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60
    )

    (RUN / "TSC_EFFECTIVE_CONFIG.log").write_text(
        resolved.stdout + resolved.stderr,
        encoding="utf-8"
    )

    need(
        resolved.returncode == 0,
        "TypeScript effective configuration failed"
    )

    effective = json.loads(resolved.stdout)

    record(
        "PROJECT_INPUT_FILES",
        len(effective.get("files", []))
    )

    record("EFFECTIVE_CONFIG", "PASS")

    progress(40, "Running full TypeScript project check")

    command = [
        node, str(tsc),
        "--project", str(config),
        "--noEmit",
        "--pretty", "false"
    ]

    # If incremental compilation is enabled, keep its
    # generated metadata inside the evidence directory.
    options = effective.get("compilerOptions", {})

    if options.get("incremental") or options.get("composite"):
        command += [
            "--tsBuildInfoFile",
            str(RUN / "typecheck.tsbuildinfo")
        ]

    (RUN / "TYPECHECK_COMMAND.json").write_text(
        json.dumps(command, indent=2),
        encoding="utf-8"
    )

    log = RUN / "TYPESCRIPT_CHECK.log"

    with log.open("wb") as output:
        process = subprocess.Popen(
            command,
            cwd=BUILD,
            env=env,
            stdout=output,
            stderr=subprocess.STDOUT
        )

        started = time.monotonic()

        try:
            while process.poll() is None:
                if time.monotonic() - started > 300:
                    raise RuntimeError(
                        "TypeScript check timed out"
                    )

                time.sleep(1)

        finally:
            if process.poll() is None:
                process.kill()
                process.wait()

        tsc_exit = process.returncode

    progress(80, "Analyzing TypeScript diagnostics")

    text = log.read_text(
        encoding="utf-8",
        errors="replace"
    )

    diagnostics = [
        line.strip()
        for line in text.splitlines()
        if re.search(r"\berror TS\d+:", line)
    ]

    record("TYPESCRIPT_EXIT_CODE", tsc_exit)
    record("TYPESCRIPT_ERRORS", len(diagnostics))

    codes = {}

    for line in diagnostics:
        code = re.search(r"\berror (TS\d+):", line).group(1)
        codes[code] = codes.get(code, 0) + 1

    (RUN / "TYPECHECK_RESULT.json").write_text(
        json.dumps({
            "exit_code": tsc_exit,
            "error_count": len(diagnostics),
            "error_codes": codes,
            "diagnostics": diagnostics
        }, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    for code, count in sorted(codes.items()):
        record("DIAGNOSTIC_" + code, count)

    for index, line in enumerate(diagnostics[:20], 1):
        record(f"ERROR_{index:02d}", line)

    need(
        tsc_exit == 0 and len(diagnostics) == 0,
        "TypeScript project check failed"
    )

    record("FULL_TYPESCRIPT_PROJECT_CHECK", "PASS")

    progress(92, "Verifying build inputs after typecheck")

    need(
        verify_build(expected) == build_before,
        "Frozen frontend input changed"
    )

    record("FROZEN_BUILD_INPUTS_AFTER", "50/50 PASS")

    exit_code = 0

except Exception as error:
    record("ERROR_TYPE", type(error).__name__)
    record("FAILED_STAGE", state["message"])
    record("ERROR", str(error))

finally:
    try:
        progress(
            98 if exit_code == 0 else state["percent"],
            "Final integrity verification"
        )

        expected = verify_source()

        record("SOURCE_MANIFEST_AFTER", "139/139 PASS")
        record("CHECKPOINT_UNCHANGED", "PASS")

        if build_before is not None:
            need(
                verify_build(expected) == build_before,
                "Frozen build inputs changed"
            )

            record("BUILD_INPUTS_UNCHANGED", "PASS")

    except Exception as error:
        record("FINAL_INTEGRITY", "FAIL")
        record("FINAL_ERROR", str(error))
        exit_code = 1

    stop.set()
    thread.join(timeout=6)

    record("DEPENDENCY_FULL_REHASH", "NOT_PERFORMED")
    record("TSCONFIG_MODIFIED", "NO")
    record("FULL_TARO_BUILD_EXECUTED", "NO")
    record("DATABASE_ACCESSED", "NO")
    record("RELEASE_GATE", "V1_NO_GO")

    record(
        "U8_STATUS",
        "PASS" if exit_code == 0 else "FAIL"
    )

    record("EXIT_CODE", exit_code)
    record("EVIDENCE_PATH", str(RUN))

    report = "\n".join(
        ["===== BTWN U8 FINAL REPORT ====="]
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
