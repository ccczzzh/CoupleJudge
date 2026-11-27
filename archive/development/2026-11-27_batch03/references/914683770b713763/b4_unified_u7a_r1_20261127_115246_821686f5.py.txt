import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

STAGE = ROOT / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"

BASE = ROOT / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

BUILD = ROOT / "Testing/Runs/B4_UNIFIED_U5C_R1_20261127_112603_133d302e"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U7A_R1_" + STAMP)

RUN.mkdir(parents=True, exist_ok=False)

WORK = RUN / "backend"
PYTHON = ROOT / ".venv/Scripts/python.exe"

START = time.monotonic()
results = []
exit_code = 1

def record(key, value):
    results.append((key, value))

def need(condition, message):
    if not condition:
        raise RuntimeError(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def progress(percent, message):
    width = 30
    filled = int(width * percent / 100)
    bar = "#" * filled + "-" * (width - filled)

    elapsed = int(time.monotonic() - START)

    line = (
        f"[{bar}] {percent:5.1f}% | "
        f"{message} | {elapsed}s"
    )

    print("\r" + line.ljust(115), end="", flush=True)

def git(*args):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args],
        stderr=subprocess.PIPE
    ).decode("utf-8").strip()

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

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
                "Unexpected reparse point"
            )

        for name in files:
            p = Path(parent) / name

            result[
                p.relative_to(folder).as_posix()
            ] = sha(p)

    return result

def verify():
    expected = read_json(
        BASE / "SOURCE_INTEGRATED_SHA256.json"
    )

    need(
        manifest(STAGE) == expected,
        "Candidate source mismatch"
    )

    need(
        git("rev-parse", "HEAD") == CHECKPOINT,
        "Checkpoint mismatch"
    )

    need(
        git("status", "--porcelain", "--untracked-files=no") == "",
        "Tracked working tree changed"
    )

    return expected

def save_json(name, value):
    (RUN / name).write_text(
        json.dumps(value, indent=2, ensure_ascii=True),
        encoding="utf-8"
    )

try:
    progress(0, "Checking source integrity")

    expected = verify()

    record(
        "SOURCE_MANIFEST_BEFORE",
        f"{len(expected)}/{len(expected)} PASS"
    )

    previous = (BUILD / "FINAL_REPORT.txt").read_text(
        encoding="utf-8-sig"
    )

    need(
        "U5C_STATUS: PASS" in previous
        and "EXIT_CODE: 0" in previous,
        "U5C gate missing"
    )

    record("U5C_GATE", "PASS")

    need(
        PYTHON.is_file(),
        "Project virtual environment missing"
    )

    progress(8, "Creating isolated backend test copy")

    shutil.copytree(STAGE / "backend", WORK)

    backend_expected = {
        k.removeprefix("backend/"): v
        for k, v in expected.items()
        if k.startswith("backend/")
    }

    need(
        manifest(WORK) == backend_expected,
        "Backend source copy mismatch"
    )

    record(
        "BACKEND_COPY",
        f"{len(backend_expected)}/{len(backend_expected)} PASS"
    )

    test_dir = WORK / "tests"
    test_dir.mkdir()

    test_files = [
        "test_structured_random_advice.py",
        "test_decision_recommendations_safety.py"
    ]

    test_hashes = {}

    for name in test_files:
        data = subprocess.check_output([
            "git", "-C", str(ROOT), "show",
            CHECKPOINT + ":backend/tests/" + name
        ])

        path = test_dir / name
        path.write_bytes(data)
        test_hashes[name] = sha(path)

    save_json(
        "TEST_SOURCE_SHA256.json",
        test_hashes
    )

    record("CHECKPOINT_TEST_FILES", "2/2 PASS")

    progress(15, "Preparing isolated test environment")

    tmp = RUN / "tmp"
    tmp.mkdir()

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

    for key in (
        "HOME", "USERPROFILE", "APPDATA",
        "LOCALAPPDATA", "TMP", "TEMP"
    ):
        env[key] = str(tmp)

    env["PYTHONUTF8"] = "1"

    record("AMBIENT_DATABASE_ENV_INHERITED", "NO")

    # The child process runs only the two mock-based test suites.
    # Real database connections and socket connections are blocked.

    runner = RUN / "run_mock_backend_tests.py"

    runner.write_text(r"""
import importlib.util
import json
import socket
import sqlite3
import sys
import unittest

from pathlib import Path

work = Path(sys.argv[1]).resolve()
run = Path(sys.argv[2]).resolve()

sys.path.insert(0, str(work))

blocked_attempts = []

def deny(*args, **kwargs):
    blocked_attempts.append("blocked")
    raise RuntimeError(
        "Real network/database connection prohibited"
    )

socket.socket.connect = deny
socket.socket.connect_ex = deny
socket.create_connection = deny

sqlite3.connect = deny
sqlite3.dbapi2.connect = deny

import sqlalchemy

sqlalchemy.engine.Engine.connect = deny
sqlalchemy.engine.Engine.raw_connection = deny

progress_file = run / "TEST_PROGRESS.txt"

completed = 0
summaries = {}

class ProgressResult(unittest.TextTestResult):
    def stopTest(self, test):
        global completed

        super().stopTest(test)
        completed += 1

        with progress_file.open(
            "a", encoding="ascii"
        ) as f:
            f.write(str(completed) + "\n")

def load_suite(name):
    filename = work / "tests" / name

    spec = importlib.util.spec_from_file_location(
        filename.stem, filename
    )

    module = importlib.util.module_from_spec(spec)

    spec.loader.exec_module(module)

    return unittest.defaultTestLoader.loadTestsFromModule(
        module
    )

suites = [
    (
        "STRUCTURED_RANDOM",
        "test_structured_random_advice.py",
        8
    ),
    (
        "RECOMMENDATION_SAFETY",
        "test_decision_recommendations_safety.py",
        23
    )
]

ok = True

for label, filename, expected in suites:
    suite = load_suite(filename)

    if suite.countTestCases() != expected:
        raise RuntimeError("Unexpected test count")

    result = unittest.TextTestRunner(
        verbosity=2,
        resultclass=ProgressResult
    ).run(suite)

    passed = (
        result.testsRun
        - len(result.failures)
        - len(result.errors)
        - len(result.skipped)
        - len(result.expectedFailures)
        - len(result.unexpectedSuccesses)
    )

    success = (
        result.wasSuccessful()
        and passed == expected
        and result.testsRun == expected
    )

    summaries[label] = {
        "expected": expected,
        "passed": passed,
        "success": success
    }

    ok = ok and success

from app.services import decision_recommendations
from app.services import decision_recommendations_v2

for mod in (
    decision_recommendations,
    decision_recommendations_v2
):
    if not Path(mod.__file__).resolve().is_relative_to(work):
        raise RuntimeError("Unexpected service source")

summaries["blocked_connection_attempts"] = len(
    blocked_attempts
)

summaries["candidate_imports_verified"] = True

(run / "MOCK_TEST_RESULTS.json").write_text(
    json.dumps(summaries, indent=2),
    encoding="utf-8"
)

raise SystemExit(
    0 if ok and not blocked_attempts else 1
)
""", encoding="utf-8")

    progress(20, "Running backend tests 0/31")

    log = RUN / "BACKEND_MOCK_REGRESSION.log"

    with log.open("wb") as output:
        child = subprocess.Popen(
            [
                str(PYTHON),
                "-I", "-B", "-X", "utf8",
                str(runner),
                str(WORK),
                str(RUN)
            ],
            cwd=RUN,
            env=env,
            stdout=output,
            stderr=subprocess.STDOUT
        )

        test_start = time.monotonic()

        try:
            while child.poll() is None:
                count = 0

                progress_file = RUN / "TEST_PROGRESS.txt"

                if progress_file.is_file():
                    try:
                        values = [
                            int(x)
                            for x in progress_file.read_text(
                                encoding="ascii"
                            ).splitlines()
                            if x.isdigit()
                        ]

                        count = max(values, default=0)

                    except OSError:
                        pass

                percent = 20 + 55 * min(count, 31) / 31

                progress(
                    percent,
                    f"Backend tests {count}/31"
                )

                if time.monotonic() - test_start > 180:
                    raise RuntimeError(
                        "Backend mock test timeout"
                    )

                time.sleep(1)

        finally:
            if child.poll() is None:
                child.kill()
                child.wait()

        child_exit = child.returncode

    record("BACKEND_TEST_EXIT", child_exit)

    result_file = RUN / "MOCK_TEST_RESULTS.json"

    if result_file.is_file():
        summary = read_json(result_file)

        for name in (
            "STRUCTURED_RANDOM",
            "RECOMMENDATION_SAFETY"
        ):
            item = summary[name]

            record(
                name,
                f"{item['passed']}/{item['expected']} " +
                ("PASS" if item["success"] else "FAIL")
            )

        record(
            "BLOCKED_CONNECTION_ATTEMPTS",
            summary["blocked_connection_attempts"]
        )

        record(
            "CANDIDATE_IMPORTS_VERIFIED",
            summary["candidate_imports_verified"]
        )

    need(
        child_exit == 0 and result_file.is_file(),
        "Backend mock regression failed; inspect log"
    )

    progress(75, "Inspecting historical security test assets")

    historical = {
        "B4_7_REGRESSION": (
            "B4_7_REGRESSION_R1_20261125_221536_097243d2",
            "b4_7_regression_r1.py"
        ),
        "B4_9B3A_PROTOCOL": (
            "B4_9B3A_PROTOCOL_R2_20261125_223731_1860ad59",
            "b4_9b3a_protocol_r2.py"
        ),
        "B4_9B3B_CLIENT_API": (
            "B4_9B3B_CLIENT_API_R1_20261125_224126_53fb1392",
            "b4_9b3b_client_api_r1.py"
        ),
        "B4_9B5_UNLINK": (
            "B4_9B5_UNLINK_UI_R1_20261125_225009_f9078e24",
            "b4_9b5_unlink_ui_r1.py"
        )
    }

    inventory = {}
    found = 0

    for label, (folder, name) in historical.items():
        path = ROOT / "Testing/Runs" / folder / name

        entry = {
            "exists": path.is_file(),
            "path": str(path)
        }

        if path.is_file():
            entry["sha256"] = sha(path)
            found += 1

        inventory[label] = entry

    owner = ROOT / (
        "Development/Stage/"
        "B4_3B2_MYSQL_R2_20261125_212034_29f10f01/"
        "run_mysql.py"
    )

    inventory["MYSQL_OWNER_RUNNER"] = {
        "exists": owner.is_file(),
        "path": str(owner),
        "sha256": sha(owner) if owner.is_file() else None
    }

    save_json(
        "HISTORICAL_SECURITY_ASSETS.json",
        inventory
    )

    record("HISTORICAL_TEST_RUNNERS_FOUND", f"{found}/4")
    record("MYSQL_OWNER_RUNNER_FOUND", owner.is_file())

    progress(85, "Checking Docker availability")

    docker = subprocess.run(
        ["docker", "info", "--format", "{{.OSType}}"],
        capture_output=True,
        text=True,
        timeout=30
    )

    docker_ready = (
        docker.returncode == 0
        and docker.stdout.strip() == "linux"
    )

    record(
        "DOCKER_LINUX_ENGINE",
        "PASS" if docker_ready else "NOT_READY"
    )

    record("DOCKER_CONTAINERS_STARTED", "NO")

    progress(92, "Verifying isolated backend source")

    for name, value in backend_expected.items():
        need(
            sha(WORK / name) == value,
            "Tested backend source changed"
        )

    actual = manifest(WORK)

    expected_copy = {
        **backend_expected,
        **{
            "tests/" + k: v
            for k, v in test_hashes.items()
        }
    }

    need(
        actual == expected_copy,
        "Unexpected isolated backend files"
    )

    record("ISOLATED_BACKEND_UNCHANGED", "PASS")

    exit_code = 0

except Exception as error:
    record("ERROR", str(error))

finally:
    try:
        progress(97, "Final source integrity verification")

        expected = verify()

        record(
            "SOURCE_MANIFEST_AFTER",
            f"{len(expected)}/{len(expected)} PASS"
        )

        record("CHECKPOINT_UNCHANGED", "PASS")

    except Exception as error:
        record("FINAL_INTEGRITY", "FAIL: " + str(error))
        exit_code = 1

    record("REAL_DATABASE_TEST", "PENDING_U7B")
    record("API_SECURITY_TEST", "PENDING_U7B")
    record("FULL_BUILD_EXECUTED", "NO")
    record("RELEASE_GATE", "V1_NO_GO")

    record(
        "U7A_STATUS",
        "PASS" if exit_code == 0 else "FAIL"
    )

    record("EXIT_CODE", exit_code)
    record("EVIDENCE_PATH", str(RUN))

    report = "\n".join(
        ["===== BTWN U7A FINAL REPORT ====="]
        + [f"{key}: {value}" for key, value in results]
        + ["===== END FINAL REPORT ====="]
    )

    (RUN / "FINAL_REPORT.txt").write_text(
        report, encoding="utf-8"
    )

    progress(
        100 if exit_code == 0 else 97,
        "Completed" if exit_code == 0 else "Failed"
    )

    print("\n\n" + report, flush=True)

raise SystemExit(exit_code)
