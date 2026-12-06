import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from datetime import datetime
from uuid import uuid4
from urllib.parse import urlsplit

ROOT = Path.cwd()

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

STAGE = ROOT / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"

BASE = ROOT / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

PREVIOUS = ROOT / "Testing/Runs/B4_UNIFIED_U6D_R1_20261127_112416_3f142187"

ORIGINAL = ROOT / "Testing/Runs/B4_9B6D_WEAPP_REAL_R1_20261126_191944_db0b1619/frontend"

DEPS = ORIGINAL / "node_modules"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U5C_R1_" + STAMP)
BUILD = RUN / "frontend"

RUN.mkdir(parents=True, exist_ok=False)

results = []
exit_code = 1
original_config = {}
private_values = []

def record(key, value):
    results.append((key, value))

def need(condition, message):
    if not condition:
        raise RuntimeError(message)

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def git(*args):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args],
        stderr=subprocess.PIPE
    ).decode("utf-8").strip()

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def save_json(name, value):
    with (RUN / name).open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2, ensure_ascii=True)

def manifest(folder):
    result = {}

    for parent, dirs, files in os.walk(
        folder, followlinks=False
    ):
        for name in dirs + files:
            p = Path(parent) / name
            stat = p.lstat()

            need(
                not p.is_symlink()
                and not (
                    getattr(stat, "st_file_attributes", 0)
                    & 0x400
                ),
                "Reparse point detected: " +
                p.relative_to(folder).as_posix()
            )

        for name in files:
            p = Path(parent) / name
            result[p.relative_to(folder).as_posix()] = sha(p)

    return dict(sorted(result.items()))

def verify_source():
    expected = read_json(
        BASE / "SOURCE_INTEGRATED_SHA256.json"
    )

    need(manifest(STAGE) == expected,
         "Integrated source manifest mismatch")

    need(git("rev-parse", "HEAD") == CHECKPOINT,
         "Checkpoint mismatch")

    need(
        git("status", "--porcelain", "--untracked-files=no") == "",
        "Tracked working tree changed"
    )

    return expected

def read_test_env(path):
    allowed = {
        "TARO_APP_API_BASE_URL",
        "TARO_APP_ID"
    }

    result = {}

    for line in path.read_text(
        encoding="utf-8-sig"
    ).splitlines():

        line = line.strip()

        if not line or line.startswith("#"):
            continue

        key, sep, value = line.partition("=")

        key = key.strip()

        if key not in allowed:
            continue

        need(sep == "=", "Invalid environment entry")
        need(key not in result,
             "Duplicate selected environment entry")

        value = value.strip()

        if (
            len(value) >= 2
            and value[0] in ("'", '"')
            and value[-1] == value[0]
        ):
            value = value[1:-1]

        result[key] = value

    return result

def controlled_env(source, temporary, endpoint, appid):
    allowed = {
        "PATH", "SYSTEMROOT", "WINDIR", "COMSPEC",
        "PATHEXT", "SYSTEMDRIVE",
        "NUMBER_OF_PROCESSORS",
        "PROCESSOR_ARCHITECTURE", "OS"
    }

    env = {
        key: value for key, value in source.items()
        if key.upper() in allowed
    }

    for key in (
        "TEMP", "TMP", "HOME", "USERPROFILE",
        "APPDATA", "LOCALAPPDATA"
    ):
        env[key] = str(temporary)

    env.update({
        "NODE_ENV": "production",
        "TARO_ENV": "weapp",
        "TARO_APP_API_BASE_URL": endpoint,
        "TARO_APP_ID": appid,
        "CI": "true",
        "npm_config_offline": "true"
    })

    return env

def redact(text):
    for value in private_values:
        if value:
            text = text.replace(value, "[REDACTED]")
    return text

try:
    expected = verify_source()

    record(
        "SOURCE_MANIFEST_BEFORE",
        f"{len(expected)}/{len(expected)} PASS"
    )

    previous = (PREVIOUS / "FINAL_REPORT.txt").read_text(
        encoding="utf-8-sig"
    )

    need(
        "PAGE_PRIVACY_INTEGRATION: 11/11 PASS" in previous
        and "U6D_STATUS: PASS" in previous,
        "Previous U6D evidence missing"
    )

    record("PREVIOUS_U6D_GATE", "PASS")

    # 1. Read only the approved test configuration values.

    for name in (
        "project.config.json",
        ".env.production"
    ):
        original_config[name] = sha(ORIGINAL / name)

    project = read_json(
        ORIGINAL / "project.config.json"
    )

    selected = read_test_env(
        ORIGINAL / ".env.production"
    )

    appid = project.get("appid", "")
    endpoint = selected.get("TARO_APP_API_BASE_URL", "")

    private_values.extend([appid, endpoint])

    need(
        re.fullmatch(r"wx[0-9a-fA-F]{16}", appid)
        is not None,
        "Invalid test AppID format"
    )

    parsed = urlsplit(endpoint)

    need(
        parsed.scheme == "https"
        and bool(parsed.hostname)
        and parsed.username is None
        and parsed.password is None
        and not parsed.query
        and not parsed.fragment
        and not any(c.isspace() for c in endpoint)
        and not any(c in endpoint for c in "'\"\\#$"),
        "Test endpoint must be a clean HTTPS URL"
    )

    if "TARO_APP_ID" in selected:
        need(
            selected["TARO_APP_ID"] == appid,
            "Test AppID mismatch between environment and project"
        )

    need(
        project.get("setting", {}).get("urlCheck") is True,
        "Historical URL checking is not enabled"
    )

    record("TEST_APPID_FORMAT", "PASS")
    record("HTTPS_ENDPOINT_FORMAT", "PASS")
    record("HISTORICAL_URL_CHECK", "ENABLED")
    record("CONFIG_VALUES_DISCLOSED", "NO")

    # 2. Prepare a completely separate build workspace.

    shutil.copytree(STAGE / "frontend", BUILD)

    front_expected = {
        k.removeprefix("frontend/"): v
        for k, v in expected.items()
        if k.startswith("frontend/")
    }

    need(
        manifest(BUILD) == front_expected,
        "Build source copy mismatch"
    )

    record(
        "BUILD_SOURCE_COPY",
        f"{len(front_expected)}/{len(front_expected)} PASS"
    )

    new_project = {
        "appid": appid,
        "projectname": "btwn-unified-r1-test",
        "compileType": "miniprogram",
        "miniprogramRoot": "dist/",
        "setting": {
            "urlCheck": True
        }
    }

    (BUILD / "project.config.json").write_text(
        json.dumps(new_project, indent=2),
        encoding="utf-8"
    )

    (BUILD / ".env.production").write_text(
        "TARO_APP_API_BASE_URL=" + endpoint + "\n"
        + "TARO_APP_ID=" + appid + "\n",
        encoding="utf-8"
    )

    need(
        not (BUILD / "project.private.config.json").exists(),
        "Private devtools configuration was copied"
    )

    need(
        not (BUILD / "dist").exists(),
        "Historical build was copied"
    )

    record("FRESH_TEST_CONFIG", "PASS")
    record("PRIVATE_CONFIG_COPIED", "NO")
    record("HISTORICAL_DIST_COPIED", "NO")

    # 3. Freeze dependencies without linking or modifying originals.

    need(DEPS.is_dir(), "Historical dependencies missing")

    dep_manifest = manifest(DEPS)

    required_bytes = sum(
        (DEPS / name).stat().st_size
        for name in dep_manifest
    )

    need(
        shutil.disk_usage(ROOT).free >
        required_bytes + 1024**3,
        "Insufficient free space for isolated dependencies"
    )

    shutil.copytree(DEPS, BUILD / "node_modules")

    local = BUILD / "node_modules"

    need(
        manifest(local) == dep_manifest,
        "Dependency copy verification failed"
    )

    record(
        "DEPENDENCY_COPY",
        f"{len(dep_manifest)}/{len(dep_manifest)} PASS"
    )

    taro = read_json(
        local / "@tarojs/cli/package.json"
    )

    typescript = read_json(
        local / "typescript/package.json"
    )

    webpack = read_json(
        local / "webpack/package.json"
    )

    need(taro.get("version") == "4.3.0",
         "Unexpected Taro version")

    need(typescript.get("version") == "5.9.3",
         "Unexpected TypeScript version")

    lock = read_json(BUILD / "package-lock.json")

    packages = lock.get("packages", {})

    for name, package in (
        ("@tarojs/cli", taro),
        ("typescript", typescript),
        ("webpack", webpack)
    ):
        need(
            packages.get(
                "node_modules/" + name, {}
            ).get("version") == package.get("version"),
            "Lockfile version mismatch: " + name
        )

    record("TARO_VERSION", taro["version"])
    record("TYPESCRIPT_VERSION", typescript["version"])
    record("WEBPACK_VERSION", webpack["version"])
    record("LOCKFILE_CORE_VERSION_CHECK", "PASS")

    save_json("DEPENDENCY_MANIFEST.json", {
        "file_count": len(dep_manifest),
        "total_bytes": required_bytes,
        "package_lock_sha256": sha(
            BUILD / "package-lock.json"
        ),
        "taro_version": taro["version"],
        "typescript_version": typescript["version"],
        "webpack_version": webpack["version"],
        "files": dep_manifest
    })

    # 4. Verify explicit environment precedence.

    tmp = RUN / "tmp"
    tmp.mkdir()

    synthetic = {
        "PATH": os.environ.get("PATH", ""),
        "NODE_ENV": "development",
        "TARO_APP_API_BASE_URL": "http://wrong.invalid",
        "TARO_APP_ID": "wrong-appid",
        "NODE_OPTIONS": "--require unsafe.cjs",
        "DATABASE_URL": "synthetic-db",
        "APP_SECRET": "synthetic-secret"
    }

    trial = controlled_env(
        synthetic,
        tmp,
        "https://expected.invalid",
        "synthetic-test-appid"
    )

    need(
        trial["NODE_ENV"] == "production",
        "Production mode precedence failed"
    )

    need(
        trial["TARO_APP_API_BASE_URL"] ==
        "https://expected.invalid",
        "Endpoint precedence failed"
    )

    need(
        trial["TARO_APP_ID"] == "synthetic-test-appid",
        "AppID precedence failed"
    )

    for name in (
        "NODE_OPTIONS",
        "DATABASE_URL",
        "APP_SECRET"
    ):
        need(
            name not in trial,
            "Unapproved variable inherited"
        )

    env = controlled_env(
        os.environ, tmp, endpoint, appid
    )

    record("CONTROLLED_MODE_PRECEDENCE", "PASS")
    record("CONTROLLED_ENDPOINT_PRECEDENCE", "PASS")
    record("CONTROLLED_APPID_PRECEDENCE", "PASS")
    record("INHERITED_SENSITIVE_ENV_BLOCKED", "PASS")

    # 5. Execute checkpoint's real Taro DefinePlugin test.
    # This compiles a small synthetic Webpack bundle,
    # not the complete mini-program.

    tests = BUILD / "tests"
    tests.mkdir()

    test_script = tests / "test_build_environment.cjs"

    test_source = subprocess.check_output([
        "git", "-C", str(ROOT), "show",
        CHECKPOINT +
        ":frontend/tests/test_build_environment.cjs"
    ])

    test_script.write_bytes(test_source)

    node = shutil.which("node")

    need(node is not None, "Node executable missing")

    result = subprocess.run(
        [
            node,
            "--test",
            "--test-reporter=tap",
            str(test_script)
        ],
        cwd=BUILD,
        env=env,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=180
    )

    log = redact(
        result.stdout + "\n" + result.stderr
    )

    (RUN / "REAL_DEFINE_PLUGIN_TEST.log").write_text(
        log, encoding="utf-8"
    )

    def count_of(name):
        matches = re.findall(
            rf"^# {name} (\d+)\s*$",
            log, re.M
        )
        return int(matches[-1]) if matches else -1

    passed = count_of("pass")

    ok = (
        result.returncode == 0
        and count_of("tests") == 4
        and passed == 4
        and all(
            count_of(name) == 0
            for name in (
                "fail", "cancelled", "skipped", "todo"
            )
        )
    )

    record(
        "REAL_TARO_DEFINE_PLUGIN_REGRESSION",
        f"{passed}/4 " + ("PASS" if ok else "FAIL")
    )

    record("DEFINE_PLUGIN_TEST_EXIT", result.returncode)

    if not ok:
        for line in log.splitlines():
            if re.match(r"^not ok\b", line):
                record("FAILED_TEST", line)

    need(ok, "Real DefinePlugin test failed")

    # 6. Freeze build inputs and the future command plan.
    # Do not execute the full Taro build in this phase.

    cli_entry = taro.get("bin")

    if isinstance(cli_entry, dict):
        cli_entry = cli_entry.get("taro")

    need(
        isinstance(cli_entry, str),
        "Invalid Taro CLI entry"
    )

    cli = (local / "@tarojs/cli" / cli_entry).resolve()

    need(
        cli.is_file()
        and cli.is_relative_to(local.resolve()),
        "Invalid isolated Taro CLI path"
    )

    for name, value in front_expected.items():
        need(
            sha(BUILD / name) == value,
            "Build source changed during tests: " + name
        )

    need(
        manifest(local) == dep_manifest,
        "Isolated dependencies changed during testing"
    )

    need(
        not (BUILD / "dist").exists(),
        "Unexpected complete build output"
    )

    build_inputs = dict(front_expected)

    for name in (
        ".env.production",
        "project.config.json",
        "tests/test_build_environment.cjs"
    ):
        build_inputs[name] = sha(BUILD / name)

    save_json(
        "BUILD_SOURCE_SHA256.json",
        build_inputs
    )

    save_json("CONFIG_MANIFEST.json", {
        "mode": "production",
        "appid_format_verified": True,
        "https_endpoint_verified": True,
        "url_check": True,
        "actual_values_redacted": True,
        "project_config_sha256": sha(
            BUILD / "project.config.json"
        ),
        "production_env_sha256": sha(
            BUILD / ".env.production"
        ),
        "source_config_sha256": original_config,
        "private_config_copied": False
    })

    save_json("BUILD_PLAN.json", {
        "workspace": str(BUILD),
        "mode": "production",
        "command": [
            node,
            str(cli),
            "build",
            "--type", "weapp",
            "--env", "production",
            "--mode", "production"
        ],
        "output_root": "dist/",
        "environment_policy": "allowlist_explicit_values",
        "environment_values": "LOCAL_CONFIG_ONLY",
        "required_gates_before_execution": [
            "U7_BACKEND_SECURITY_PASS",
            "U8_TYPESCRIPT_PASS",
            "SOURCE_AND_DEPENDENCY_INTEGRITY_PASS"
        ],
        "executed": False
    })

    record("BUILD_INPUT_MANIFEST", "PASS")
    record("DEPENDENCY_MANIFEST", "PASS")
    record("ISOLATED_BUILD_COMMAND_PLAN", "PREPARED")

    exit_code = 0

except Exception as error:
    record("ERROR", redact(str(error)))

finally:
    try:
        expected = verify_source()

        record(
            "SOURCE_MANIFEST_AFTER",
            f"{len(expected)}/{len(expected)} PASS"
        )

        record("CHECKPOINT_UNCHANGED", "PASS")

        for name, value in original_config.items():
            need(
                sha(ORIGINAL / name) == value,
                "Original configuration changed"
            )

        if len(original_config) == 2:
            record("ORIGINAL_CONFIG_UNCHANGED", "PASS")

    except Exception as error:
        record("FINAL_INTEGRITY", redact(str(error)))
        exit_code = 1

    record("FULL_TARO_BUILD_EXECUTED", "NO")
    record("REAL_TARO_DOTENV_PRECEDENCE", "PENDING_U9")
    record("LIVE_HTTPS_CONNECTION", "NOT_TESTED")
    record("DATABASE_ACCESSED", "NO")
    record("BACKEND_SECURITY_REGRESSION", "PENDING_U7")
    record("TYPESCRIPT_PROJECT_CHECK", "PENDING_U8")
    record("RELEASE_GATE", "V1_NO_GO")

    record(
        "U5C_STATUS",
        "PASS" if exit_code == 0 else "FAIL"
    )

    record("EXIT_CODE", exit_code)
    record("BUILD_WORKSPACE", str(BUILD))
    record("EVIDENCE_PATH", str(RUN))

    report = "\n".join(
        ["===== BTWN U5C FINAL REPORT ====="]
        + [f"{key}: {value}" for key, value in results]
        + ["===== END FINAL REPORT ====="]
    )

    (RUN / "FINAL_REPORT.txt").write_text(
        report, encoding="utf-8"
    )

    print(report, flush=True)

raise SystemExit(exit_code)
