import contextlib
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import sysconfig
import threading
import time
import traceback

from pathlib import Path
from datetime import datetime
from uuid import uuid4

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

EXPECTED_MARKERS = [
    "MYSQL_THIRTY_ROUTE_REGISTRY_NO_COLLISIONS",
    "MYSQL_FULL_MAIN_NEGATIVE_BOUNDARY",
    "MYSQL_MUTUAL_CONCURRENT_FIRST_AND_REPLAY_EXACTLY_ONCE",
    "MYSQL_SAFETY_CONCURRENT_FIRST_AND_REPLAY_EXACTLY_ONCE",
    "MYSQL_COMPETING_TERMINAL_ACTORS_DISTINCT_KEYS_SINGLE_WINNER",
    "MYSQL_TERMINAL_REPLAY_SEND_BLOCKS_REBIND_1205_AND_OLD_KEY_DENIED",
    "MYSQL_ALL_30_ROUTES_CONTINUOUS_REAL_MAIN_FLOW"
]

WORKER_SOURCE = r"""
import contextlib
import importlib.util
import json
import os
import socket
import traceback

from pathlib import Path

def load(path):
    spec = importlib.util.spec_from_file_location(
        "u7c_" + Path(path).stem, path
    )

    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def execute(url_text, backend, run_path, f02_path):
    run = Path(run_path)
    backend = Path(backend)

    with (run / "FULL_API_REGRESSION.log").open(
        "w", encoding="utf-8"
    ) as log, contextlib.redirect_stdout(log), \
         contextlib.redirect_stderr(log):

        engine = None

        try:
            import sqlalchemy as sa

            from sqlalchemy.engine import make_url
            from app.services.g01_send_supervisor_candidate import installed

            assert installed(), "Supervisor not installed"

            url = make_url(url_text)

            assert url.host == "127.0.0.1"
            assert url.database == "btwn_b4_synthetic"
            assert url.get_backend_name() == "mysql"

            # Only the owned MySQL localhost endpoint is allowed.
            import threading
            import asyncio

            original_connect = socket.socket.connect
            original_connect_ex = socket.socket.connect_ex
            original_socketpair = socket.socketpair

            scope = threading.local()

            def allowed(address):
                if not isinstance(address, tuple):
                    return False

                if len(address) < 2:
                    return False

                if (
                    address[0] == "127.0.0.1"
                    and address[1] == url.port
                ):
                    return True

                return (
                    getattr(scope, "active", False)
                    and address[0] in ("127.0.0.1", "::1")
                )

            def checked_socketpair(*args, **kwargs):
                previous = getattr(scope, "active", False)

                scope.active = True

                try:
                    return original_socketpair(*args, **kwargs)
                finally:
                    scope.active = previous

            socket.socketpair = checked_socketpair

            def checked_connect(self, address):
                if not allowed(address):
                    raise RuntimeError(
                        "External socket connection blocked"
                    )

                return original_connect(self, address)

            def checked_connect_ex(self, address):
                if not allowed(address):
                    raise RuntimeError(
                        "External socket connection blocked"
                    )

                return original_connect_ex(self, address)

            socket.socket.connect = checked_connect
            socket.socket.connect_ex = checked_connect_ex

            async def asyncio_probe():
                await asyncio.sleep(0)
                return True

            assert asyncio.run(asyncio_probe())
            assert not getattr(scope, "active", False)

            other_port = 1 if url.port != 1 else 2

            assert not allowed(("127.0.0.1", other_port))
            assert not allowed(("192.0.2.1", 443))
            assert allowed(("127.0.0.1", url.port))

            with socket.socket() as probe:
                try:
                    probe.connect(("192.0.2.1", 443))
                except RuntimeError as error:
                    assert str(error) == "External socket connection blocked"
                else:
                    raise RuntimeError("Network guard failed")

            (run / "ASYNCIO_PREFLIGHT.json").write_text(
                json.dumps({
                    "event_loop": "PASS",
                    "socketpair_scope": "PASS",
                    "external_network_blocked": True,
                    "other_loopback_ports_blocked": True,
                    "owned_mysql_allowed": True
                }, indent=2),
                encoding="utf-8"
            )

            reg = load(
                run / "adapted_full_regression.py"
            )

            migration = load(f02_path)

            def marker(message):
                print(message, flush=True)

                if message.startswith("PASS: "):
                    with (
                        run / "TEST_PROGRESS.txt"
                    ).open("a", encoding="ascii") as f:

                        f.write(message[6:] + "\n")

            reg.say = marker

            engine = sa.create_engine(
                url,
                isolation_level="READ COMMITTED",
                hide_parameters=True,
                connect_args={
                    "connect_timeout": 3,
                    "read_timeout": 20,
                    "write_timeout": 20
                }
            )

            reg.exercise(
                engine,
                backend,
                migration.migrate
            )

            (run / "WORKER_RESULT.json").write_text(
                json.dumps({
                    "status": "PASS",
                    "supervisor_installed": True,
                    "external_wechat_mocked": True
                }),
                encoding="utf-8"
            )

        except Exception as error:

            details = {
                "status": "FAIL",
                "error_type": type(error).__name__,
                "trace": [
                    {
                        "file": Path(f.filename).name,
                        "line": f.lineno,
                        "function": f.name
                    }
                    for f in traceback.extract_tb(
                        error.__traceback__
                    )
                ]
            }

            if (
                isinstance(error, RuntimeError)
                and str(error).startswith("STOP: ")
            ):
                details["assertion"] = str(error)

            (run / "WORKER_RESULT.json").write_text(
                json.dumps(details, indent=2),
                encoding="utf-8"
            )

            raise SystemExit(2)

        finally:
            if engine is not None:
                engine.dispose()
"""

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def git_blob(data):
    return hashlib.sha1(
        f"blob {len(data)}\0".encode() + data
    ).hexdigest()

def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def manifest(folder):
    result = {}

    for parent, dirs, files in os.walk(
        folder, followlinks=False
    ):
        for name in dirs + files:
            path = Path(parent) / name

            need(
                not path.is_symlink()
                and not (
                    getattr(
                        path.lstat(),
                        "st_file_attributes", 0
                    ) & 0x400
                ),
                "Unexpected reparse point"
            )

        for name in files:
            path = Path(parent) / name

            result[
                path.relative_to(folder).as_posix()
            ] = sha(path)

    return result

def load_verified(path, digest):
    need(
        sha(path) == digest,
        "Historical hash mismatch: " + path.name
    )

    spec = importlib.util.spec_from_file_location(
        "verified_" + path.stem, path
    )

    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    return mod

def container_inventory():
    result = subprocess.check_output(
        [
            "docker", "ps", "-a", "--no-trunc",
            "--format",
            "{{.ID}}|{{.Names}}|{{.State}}"
        ],
        timeout=30,
        text=True
    )

    return sorted(
        line for line in result.splitlines()
        if line.strip()
    )

def main():
    root = Path.cwd().resolve()

    stage = root / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"

    base = root / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

    previous = root / "Testing/Runs/B4_UNIFIED_U7B_R3_20261127_120318_060dcbce"

    owner_root = root / "Development/Stage/B4_3B2_MYSQL_R2_20261125_212034_29f10f01"

    f02_path = root / "Testing/Runs/B4_4A_F02_R1_20261125_214059_ea106452/b4_4a_f02_r1.py"

    regression_path = root / "Testing/Runs/B4_7_REGRESSION_R1_20261125_221536_097243d2/b4_7_regression_r1.py"

    vendor = Path(
        r"C:\Users\Cui\AppData\Local\Temp\CoupleJudge_P8F6I_Stage_567cb68e7134\mysql_driver_0a57a5d632b4\vendor"
    ).resolve(strict=True)

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid4().hex[:8]
    )

    run = root / "Testing/Runs" / (
        "B4_UNIFIED_U7C_R2_" + stamp
    )

    run.mkdir(parents=True, exist_ok=False)

    work = run / "backend"

    start = time.monotonic()
    console = sys.stdout

    results = []
    history_hashes = {}

    before_containers = None

    state = {
        "percent": 0,
        "message": "Initializing"
    }

    stop = threading.Event()
    lock = threading.Lock()

    exit_code = 1

    def record(key, value):
        results.append((key, value))

    def markers():
        path = run / "TEST_PROGRESS.txt"

        if not path.is_file():
            return []

        return [
            line.strip()
            for line in path.read_text(
                encoding="ascii"
            ).splitlines()
            if line.strip() in EXPECTED_MARKERS
        ]

    def display():
        with lock:
            percent = state["percent"]

            if state["message"] == "Full API regression":
                percent = max(
                    percent,
                    35 + 55 * len(markers()) / 7
                )

            filled = int(30 * percent / 100)

            bar = "#" * filled + "-" * (30-filled)

            elapsed = int(time.monotonic() - start)

            line = (
                f"[{bar}] {percent:5.1f}% | "
                f"{state['message']} | "
                f"Groups {len(markers())}/7 | "
                f"{elapsed}s"
            )

            console.write("\r" + line.ljust(145))
            console.flush()

    def progress(percent, message):
        with lock:
            if state["message"] == "Full API regression":
                state["percent"] = max(
                    state["percent"],
                    35 + 55 * len(markers()) / 7
                )

            state["percent"] = max(
                state["percent"], percent
            )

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
            ["git", "-C", str(root), *args],
            stderr=subprocess.PIPE
        ).decode("utf-8").strip()

    def verify():
        expected = read_json(
            base / "SOURCE_INTEGRATED_SHA256.json"
        )

        need(
            len(expected) == 139,
            "Unexpected source count"
        )

        need(
            manifest(stage) == expected,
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

    try:
        progress(2, "Verifying U7B gate and candidate")

        expected = verify()

        previous_report = (
            previous / "FINAL_REPORT.txt"
        ).read_text(encoding="utf-8-sig")

        for marker in (
            "U7B_STATUS: PASS",
            "EXIT_CODE: 0",
            "OWNED_CONTAINER_REMOVED: PASS",
            "PREEXISTING_CONTAINERS_UNCHANGED: PASS"
        ):
            need(
                marker in previous_report,
                "U7B R3 gate missing"
            )

        record("U7B_R3_GATE", "PASS")
        record("SOURCE_MANIFEST_BEFORE", "139/139 PASS")

        progress(8, "Verifying historical regression")

        sys.dont_write_bytecode = True

        owner = load_verified(
            owner_root / "run_mysql.py",
            "9abb933311ecd8f9641b9efe4bb2d548f53a26c90a9f629682b52c30b48c4be0"
        )

        f02 = load_verified(
            f02_path,
            "dc941bf8b9b620706c4c1f90a4c61e88334163d6bb6f65a862242bbf850c68a6"
        )

        for name, digest in f02.OWNER_HASHES.items():
            path = owner_root / name

            need(
                sha(path) == digest,
                "Historical owner input mismatch"
            )

            history_hashes[path] = digest

        history_hashes[f02_path] = sha(f02_path)

        original = regression_path.read_bytes()

        # Git blob independently identified in the
        # reusable repository's retained history.
        expected_blob = (
            "e2465848c4f0b97bae32ea2d27f3eed153a24944"
        )

        normalized = original.replace(
            b"\r\n", b"\n"
        )

        need(
            expected_blob in (
                git_blob(original),
                git_blob(normalized)
            ),
            "Historical regression Git blob mismatch"
        )

        history_hashes[regression_path] = sha(
            regression_path
        )

        record("HISTORICAL_REGRESSION_BLOB", "PASS")

        source = normalized.decode("utf-8-sig")

        old = (
            "need(r.headers.get('cache-control')"
            "=='no-store','cache policy')"
        )

        new = (
            "need(all("
            "r.headers.get_list(k)==[v] "
            "for k,v in {"
            "'cache-control':"
            "'private, no-store, max-age=0',"
            "'pragma':'no-cache',"
            "'expires':'0',"
            "'surrogate-control':'no-store',"
            "'x-accel-buffering':'no'"
            "}.items()),'cache policy')"
        )

        need(
            source.count(old) == 1,
            "Cache assertion adaptation mismatch"
        )

        adapted = source.replace(old, new)

        compile(
            adapted,
            "adapted_full_regression.py",
            "exec"
        )

        adapted_path = (
            run / "adapted_full_regression.py"
        )

        adapted_path.write_text(
            adapted, encoding="utf-8"
        )

        record("HISTORICAL_ASSERTION_ADAPTATION", "PASS")
        record("ADAPTED_TEST_SHA256", sha(adapted_path))

        progress(15, "Preparing isolated backend")

        shutil.copytree(stage / "backend", work)

        backend_expected = {
            k.removeprefix("backend/"): v
            for k, v in expected.items()
            if k.startswith("backend/")
        }

        need(
            len(backend_expected) == 92
            and manifest(work) == backend_expected,
            "Backend copy mismatch"
        )

        record("BACKEND_COPY", "92/92 PASS")

        allowed = {
            "PATH", "SYSTEMROOT", "WINDIR",
            "COMSPEC", "PATHEXT", "SYSTEMDRIVE",
            "OS", "PROCESSOR_ARCHITECTURE",
            "NUMBER_OF_PROCESSORS"
        }

        retained = {
            k: v for k, v in os.environ.items()
            if k.upper() in allowed
        }

        tmp = run / "tmp"
        tmp.mkdir()

        for key in (
            "HOME", "USERPROFILE", "APPDATA",
            "LOCALAPPDATA", "TMP", "TEMP"
        ):
            retained[key] = str(tmp)

        retained["PYTHONUTF8"] = "1"

        os.environ.clear()
        os.environ.update(retained)

        os.chdir(run)

        site = Path(
            sysconfig.get_path("purelib")
        ).resolve(strict=True)

        sys.path[:0] = [
            str(run),
            str(work),
            str(vendor),
            str(site)
        ]

        import importlib.metadata as metadata

        import fastapi
        import pydantic
        import pydantic_core
        import sqlalchemy
        import pymysql
        import alembic
        import httpx

        from pydantic_core import ArgsKwargs

        need(
            sys.version_info[:3] == (3, 11, 9),
            "Python version differs from U7B R3"
        )

        for name, version in (
            ("fastapi", "0.165.0"),
            ("pydantic", "2.14.4"),
            ("pydantic_core", "2.50.5"),
            ("PyMySQL", "1.1.2")
        ):
            need(
                metadata.version(name) == version,
                "Dependency version changed: " + name
            )

        for module in (
            fastapi, pydantic, pydantic_core,
            sqlalchemy, alembic, httpx
        ):
            need(
                Path(module.__file__).resolve()
                .is_relative_to(site),
                "Mixed dependency environment"
            )

        need(
            Path(pymysql.__file__).resolve()
            .is_relative_to(vendor),
            "Unexpected MySQL driver source"
        )

        record("U7B_PYTHON_ENVIRONMENT_REUSED", "PASS")

        worker_path = run / "u7c_worker.py"

        worker_path.write_text(
            WORKER_SOURCE, encoding="utf-8"
        )

        from u7c_worker import execute

        from app.services.g01_send_supervisor_candidate import supervise

        progress(22, "Checking Docker ownership")

        before_containers = container_inventory()

        need(
            owner.cmd(
                "info", "--format", "{{.OSType}}"
            ).stdout.strip() == "linux",
            "Docker Linux engine unavailable"
        )

        need(
            owner.cmd(
                "image", "inspect",
                owner.IMAGE, "--format", "{{.Id}}"
            ).stdout.strip() == owner.IMAGE,
            "Pinned MySQL image mismatch"
        )

        record("PINNED_MYSQL_IMAGE", "PASS")

        with (run / "OWNER.log").open(
            "w", encoding="utf-8"
        ) as log, contextlib.redirect_stdout(log), \
             contextlib.redirect_stderr(log):

            progress(28, "Starting temporary MySQL")

            def exercise(engine, backend, migration):

                need(
                    engine.url.host == "127.0.0.1"
                    and engine.url.database ==
                    "btwn_b4_synthetic",
                    "Unexpected database target"
                )

                progress(35, "Full API regression")

                outcome = supervise(
                    execute,
                    (
                        engine.url.render_as_string(
                            hide_password=False
                        ),
                        str(work),
                        str(run),
                        str(f02_path)
                    ),
                    lifetime=180
                )

                (run / "SUPERVISOR_RESULT.json").write_text(
                    json.dumps(outcome, indent=2),
                    encoding="utf-8"
                )

                record(
                    "SUPERVISOR_SEND_LEASES_ARMED",
                    outcome["armed"]
                )

                record(
                    "SUPERVISOR_SEND_LEASES_COMPLETED",
                    outcome["completed"]
                )

                record(
                    "SUPERVISOR_EXIT_REASON",
                    outcome["reason"]
                )

                need(
                    outcome["worker_dead"] is True,
                    "Owned worker still running"
                )

                record("OWNED_WORKER_STOPPED", "PASS")

                asyncio_result = run / "ASYNCIO_PREFLIGHT.json"

                if asyncio_result.is_file():
                    info = read_json(asyncio_result)

                    need(
                        info["event_loop"] == "PASS"
                        and info["socketpair_scope"] == "PASS"
                        and info["external_network_blocked"] is True
                        and info["other_loopback_ports_blocked"] is True
                        and info["owned_mysql_allowed"] is True,
                        "Asyncio network isolation gate failed"
                    )

                    record("WINDOWS_ASYNCIO_PREFLIGHT", "PASS")
                    record("NETWORK_ISOLATION_RETAINED", "PASS")

                else:
                    record("WINDOWS_ASYNCIO_PREFLIGHT", "NOT_COMPLETED")

                worker_result = (
                    run / "WORKER_RESULT.json"
                )

                if worker_result.is_file():
                    result = read_json(worker_result)

                    record(
                        "WORKER_STATUS",
                        result["status"]
                    )

                    if result["status"] != "PASS":
                        record(
                            "WORKER_ERROR_TYPE",
                            result.get("error_type")
                        )

                        record(
                            "WORKER_ASSERTION",
                            result.get(
                                "assertion",
                                "See WORKER_RESULT.json"
                            )
                        )

                need(
                    outcome["reason"] == "child_exit"
                    and outcome["exitcode"] == 0,
                    "Supervised regression failed"
                )

                need(
                    outcome["armed"] > 0
                    and outcome["armed"] ==
                    outcome["completed"],
                    "Supervisor lease accounting mismatch"
                )

                need(
                    worker_result.is_file()
                    and read_json(
                        worker_result
                    )["status"] == "PASS",
                    "Worker completion evidence missing"
                )

                need(
                    asyncio_result.is_file(),
                    "Asyncio preflight evidence missing"
                )

                need(
                    markers() == EXPECTED_MARKERS,
                    "Expected regression groups incomplete"
                )

                record("REAL_SUPERVISOR_REGRESSION", "PASS")

                progress(
                    92, "Cleaning owned MySQL container"
                )

            owner.test = exercise

            old_argv = sys.argv[:]

            try:
                sys.argv = [
                    str(owner_root / "run_mysql.py"),
                    str(owner_root),
                    str(site),
                    str(vendor),
                    str(run)
                ]

                owner.main()

            finally:
                sys.argv = old_argv

        result = read_json(run / "result.json")

        need(
            result.get("mysql_synthetic_passed") is True
            and result.get("container_removed") is True
            and result.get(
                "production_migration_applied"
            ) is False,
            "MySQL ownership gate failed"
        )

        record("OWNED_CONTAINER_REMOVED", "PASS")

        progress(96, "Verifying tested source")

        need(
            manifest(work) == backend_expected,
            "Tested backend source changed"
        )

        record("TEST_BACKEND_UNCHANGED", "PASS")

        exit_code = 0

    except Exception as error:

        record("ERROR_TYPE", type(error).__name__)
        record("FAILED_STAGE", state["message"])

        if isinstance(error, RuntimeError):
            record("ERROR", str(error))

        with (run / "ERROR_DETAILS.log").open(
            "w", encoding="utf-8"
        ) as log:

            for frame in traceback.extract_tb(
                error.__traceback__
            ):
                log.write(
                    f"{Path(frame.filename).name}:"
                    f"{frame.lineno} "
                    f"{frame.name}\n"
                )

            log.write(type(error).__name__ + "\n")

    finally:
        try:
            progress(
                98 if exit_code == 0
                else state["percent"],
                "Final integrity checks"
            )

            verify()

            record("SOURCE_MANIFEST_AFTER", "139/139 PASS")
            record("CHECKPOINT_UNCHANGED", "PASS")

            for path, digest in history_hashes.items():
                need(
                    sha(path) == digest,
                    "Historical asset changed"
                )

            record("HISTORICAL_ASSETS_UNCHANGED", "PASS")

            if before_containers is not None:
                need(
                    container_inventory() ==
                    before_containers,
                    "Container inventory changed"
                )

                record(
                    "PREEXISTING_CONTAINERS_UNCHANGED",
                    "PASS"
                )

        except Exception as error:
            record("FINAL_INTEGRITY", "FAIL")
            record("FINAL_ERROR_TYPE", type(error).__name__)
            exit_code = 1

        completed = markers()

        for marker in EXPECTED_MARKERS:
            record(
                marker,
                "PASS" if marker in completed
                else "NOT_COMPLETED"
            )

        record(
            "REGRESSION_GROUPS",
            f"{len(completed)}/7"
        )

        record(
            "FULL_30_ROUTE_REGRESSION",
            "PASS" if exit_code == 0 else "NOT_PASSED"
        )

        record(
            "TERMINAL_HTTP_PROOF_AND_RACES",
            "PASS_ASGI_SYNTHETIC_AUTH"
            if exit_code == 0 else "NOT_PASSED"
        )

        record("REAL_WECHAT_LOGIN", "NOT_TESTED")
        record("REAL_EXTERNAL_HTTPS", "NOT_TESTED")
        record("DATABASE_SCOPE", "SYNTHETIC_ONLY")
        record("PRODUCTION_MIGRATION", "NOT_EXECUTED")
        record("RELEASE_GATE", "V1_NO_GO")

        record(
            "U7C_STATUS",
            "PASS" if exit_code == 0 else "FAIL"
        )

        record("EXIT_CODE", exit_code)
        record("EVIDENCE_PATH", str(run))

        report = "\n".join(
            ["===== BTWN U7C R2 FINAL REPORT ====="]
            + [
                f"{key}: {value}"
                for key, value in results
            ]
            + ["===== END FINAL REPORT ====="]
        )

        (run / "FINAL_REPORT.txt").write_text(
            report, encoding="utf-8"
        )

        stop.set()
        thread.join(timeout=6)

        progress(
            100 if exit_code == 0
            else state["percent"],
            "Completed" if exit_code == 0
            else "Failed"
        )

        console.write("\n\n" + report + "\n")
        console.flush()

    return exit_code

if __name__ == "__main__":
    raise SystemExit(main())

