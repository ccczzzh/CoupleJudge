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
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
from concurrent.futures import ThreadPoolExecutor

ROOT = Path.cwd().resolve()

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

STAGE = ROOT / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"

BASE = ROOT / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

PREVIOUS = ROOT / "Testing/Runs/B4_UNIFIED_U7A_R1_20261127_115246_fd962fcb"

HISTORY = ROOT / "Testing/Runs"

OWNER = ROOT / "Development/Stage/B4_3B2_MYSQL_R2_20261125_212034_29f10f01"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

RUN = HISTORY / ("B4_UNIFIED_U7B_R3_" + STAMP)

RUN.mkdir(parents=True, exist_ok=False)

WORK = RUN / "backend"

START = time.monotonic()

results = []
exit_code = 1

console = sys.stdout
progress_lock = threading.Lock()
stop_event = threading.Event()

state = {
    "percent": 0,
    "message": "Initializing"
}

def record(key, value):
    results.append((key, value))

def need(condition, message):
    if not condition:
        raise RuntimeError(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def write_json(name, value):
    with (RUN / name).open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2, ensure_ascii=True)

def display():
    with progress_lock:
        p = state["percent"]
        msg = state["message"]

        filled = int(30 * p / 100)
        bar = "#" * filled + "-" * (30 - filled)

        elapsed = int(time.monotonic() - START)

        line = (
            f"[{bar}] {p:5.1f}% | "
            f"{msg} | {elapsed}s"
        )

        console.write("\r" + line.ljust(125))
        console.flush()

def progress(percent, message):
    with progress_lock:
        state["percent"] = max(
            state["percent"], percent
        )
        state["message"] = message

    display()

def heartbeat():
    while not stop_event.wait(5):
        display()

def git(*args):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args],
        stderr=subprocess.PIPE
    ).decode("utf-8").strip()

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
                    getattr(
                        stat, "st_file_attributes", 0
                    ) & 0x400
                ),
                "Unexpected source reparse point"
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
        git(
            "status",
            "--porcelain",
            "--untracked-files=no"
        ) == "",
        "Tracked working tree changed"
    )

    return expected

def load_verified(path, expected_hash):
    need(path.is_file(), "Historical runner missing")

    need(
        sha(path) == expected_hash,
        "Historical runner hash mismatch: " + path.name
    )

    spec = importlib.util.spec_from_file_location(
        "verified_" + path.stem, path
    )

    mod = importlib.util.module_from_spec(spec)

    spec.loader.exec_module(mod)

    return mod

def container_inventory():
    result = subprocess.run(
        [
            "docker", "ps", "-a",
            "--no-trunc",
            "--format",
            "{{.ID}}|{{.Names}}|{{.State}}"
        ],
        capture_output=True,
        text=True,
        timeout=30
    )

    need(
        result.returncode == 0,
        "Docker inventory unavailable"
    )

    inventory = {}

    for line in result.stdout.splitlines():
        if line.strip():
            ident, name, status = line.split("|", 2)
            inventory[name] = {
                "id": ident,
                "state": status
            }

    return inventory

def sanitize_environment():
    allowed = {
        "PATH", "SYSTEMROOT", "WINDIR", "COMSPEC",
        "PATHEXT", "SYSTEMDRIVE", "OS",
        "PROCESSOR_ARCHITECTURE",
        "NUMBER_OF_PROCESSORS"
    }

    retained = {
        k: v for k, v in os.environ.items()
        if k.upper() in allowed
    }

    tmp = RUN / "tmp"
    tmp.mkdir()

    for key in (
        "HOME", "USERPROFILE", "APPDATA",
        "LOCALAPPDATA", "TMP", "TEMP"
    ):
        retained[key] = str(tmp)

    retained["PYTHONUTF8"] = "1"

    os.environ.clear()
    os.environ.update(retained)

def additional_http_regression(
    engine, backend, cache, site, vendor
):
    import httpx
    from sqlalchemy.orm import sessionmaker
    from app.models import User, AuthSession

    factory = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False
    )

    tokens = {
        i: uuid4().hex + uuid4().hex[:11]
        for i in (3, 4, 5, 6)
    }

    now = datetime.now(timezone.utc).replace(
        tzinfo=None
    )

    with factory.begin() as db:
        for i in tokens:
            db.add(User(
                user_id=UUID(int=i),
                user_name="synthetic",
                wechat_openid="unified-test-" + str(i),
                role="user",
                is_couple_linked=False,
                long_distance=False
            ))

        db.flush()

        for i, token in tokens.items():
            db.add(AuthSession(
                user_id=UUID(int=i),
                token_hash=hashlib.sha256(
                    token.encode()
                ).hexdigest(),
                created_at=now,
                expires_at=now + timedelta(hours=1)
            ))

    server = None
    death = None

    counters = {
        "http_requests": 0
    }

    counter_lock = threading.Lock()

    try:
        server, port, log = cache.start_server(
            backend,
            RUN,
            site,
            vendor,
            "unified_http",
            engine.url.render_as_string(
                hide_password=False
            )
        )

        worker = cache.ready(server, port, log)
        death = cache.death_check(worker)

        base_url = f"http://127.0.0.1:{port}"

        def request(
            method, path, actor=None,
            body=None, expected=200
        ):
            headers = {}

            if actor is not None:
                headers["Authorization"] = (
                    "Bearer " + tokens[actor]
                )

            kwargs = {"headers": headers}

            if body is not None:
                kwargs["json"] = body

            with httpx.Client(
                base_url=base_url,
                trust_env=False,
                timeout=20
            ) as client:

                response = client.request(
                    method,
                    "/api/v1" + path,
                    **kwargs
                )

            with counter_lock:
                counters["http_requests"] += 1

            acceptable = (
                expected if isinstance(expected, tuple)
                else (expected,)
            )

            need(
                response.status_code in acceptable,
                f"{method} {path.split('/')[-1]} "
                f"expected {acceptable}, "
                f"got {response.status_code}"
            )

            cache.assert_headers(response.headers)

            if response.status_code >= 400:
                need(
                    response.json() ==
                    {"detail": "Unavailable"},
                    "Error response exposed information"
                )

                need(
                    not any(
                        key.lower().startswith("x-cj-")
                        for key in response.headers
                    ),
                    "Denied request exposed relationship headers"
                )

            return response

        def bind(a, b):
            invite = request(
                "POST",
                "/couples/invites",
                a, {}, 201
            ).json()

            return request(
                "POST",
                "/couples/invites/accept",
                b,
                {"code": invite["code"]}
            ).json()["couple_id"]

        progress(72, "Testing authentication and couple isolation")

        request("GET", "/couples/me", expected=401)

        couple = bind(3, 4)
        foreign = bind(5, 6)

        need(
            couple != foreign,
            "Synthetic couple identities collided"
        )

        record("TWO_SYNTHETIC_COUPLES", "PASS")

        case = request(
            "POST",
            "/decisions",
            3,
            {
                "couple_id": couple,
                "title": "Synthetic decision"
            },
            201
        ).json()["case_id"]

        detail = "/decisions/" + case

        request(
            "GET", detail, 5,
            expected=404
        )

        request(
            "PATCH",
            detail + "/proposal",
            5,
            {
                "option": "Unauthorized option",
                "reason": "Synthetic"
            },
            404
        )

        request(
            "GET",
            "/couples/" + foreign + "/love-bank",
            3,
            expected=404
        )

        record("CROSS_COUPLE_READ_WRITE_DENIAL", "PASS")

        progress(80, "Testing recommendation concurrency")

        request(
            "POST",
            detail + "/invitation/respond",
            4,
            {"action": "accept"}
        )

        for actor, option in (
            (3, "Museum"),
            (4, "Park")
        ):
            request(
                "PATCH",
                detail + "/proposal",
                actor,
                {
                    "option": option,
                    "reason": "Synthetic reason"
                }
            )

        barrier = threading.Barrier(2)

        def create(actor):
            barrier.wait(timeout=10)

            return request(
                "POST",
                detail + "/recommendation",
                actor,
                expected=(201, 400, 409)
            ).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [
                pool.submit(create, actor)
                for actor in (3, 4)
            ]

            statuses = [
                job.result(timeout=35)
                for job in jobs
            ]

        need(
            statuses.count(201) == 1,
            "Concurrent recommendation did not have exactly one creation"
        )

        saved_a = request(
            "GET",
            detail + "/recommendation",
            3
        ).json()

        saved_b = request(
            "GET",
            detail + "/recommendation",
            4
        ).json()

        for key in (
            "recommendation",
            "strategy",
            "rule_version"
        ):
            need(
                key in saved_a
                and saved_a[key] == saved_b.get(key),
                "Persisted recommendation differs"
            )

        record("CONCURRENT_RECOMMENDATION_SINGLE_CREATE", "PASS")
        record("PERSISTED_RESULT_IDENTICAL", "PASS")

        progress(87, "Testing logout and session revocation")

        request(
            "POST",
            "/auth/logout",
            3,
            expected=204
        )

        request(
            "GET", "/couples/me",
            3,
            expected=401
        )

        request(
            "GET", detail,
            3,
            expected=401
        )

        record("LOGOUT_SESSION_REVOCATION", "PASS")
        record("ADDITIONAL_HTTP_REQUESTS", counters["http_requests"])

    finally:
        if server is not None:
            cache.stop_parent(server)

        if death is not None:
            need(
                death(),
                "Owned supervised worker did not stop"
            )

            record("ADDITIONAL_WORKER_STOPPED", "PASS")

thread = threading.Thread(
    target=heartbeat,
    daemon=True
)

thread.start()

history_hashes = {}
before_containers = None
backend_expected = None

try:
    progress(2, "Verifying candidate and previous gate")

    expected = verify()

    record(
        "SOURCE_MANIFEST_BEFORE",
        f"{len(expected)}/{len(expected)} PASS"
    )

    previous = (
        PREVIOUS / "FINAL_REPORT.txt"
    ).read_text(encoding="utf-8-sig")

    need(
        "U7A_STATUS: PASS" in previous
        and "STRUCTURED_RANDOM: 8/8 PASS" in previous
        and "RECOMMENDATION_SAFETY: 23/23 PASS" in previous,
        "U7A gate missing"
    )

    record("U7A_GATE", "PASS")

    progress(8, "Verifying historical test runners")

    runner_paths = {
        "owner": (
            OWNER / "run_mysql.py",
            "9abb933311ecd8f9641b9efe4bb2d548f53a26c90a9f629682b52c30b48c4be0"
        ),
        "f02": (
            HISTORY /
            "B4_4A_F02_R1_20261125_214059_ea106452" /
            "b4_4a_f02_r1.py",
            "dc941bf8b9b620706c4c1f90a4c61e88334163d6bb6f65a862242bbf850c68a6"
        ),
        "cache": (
            HISTORY /
            "B4_9B1_CACHE_R1_20261125_222649_0605b471" /
            "b4_9b1_cache_r1.py",
            "091a8a05695a90069f20013f5e68444f3a029baa79290b23e0a6e009cdeb81c3"
        ),
        "protocol": (
            HISTORY /
            "B4_9B3A_PROTOCOL_R2_20261125_223731_1860ad59" /
            "b4_9b3a_protocol_r2.py",
            "d489870742492f11319e2ce126c80b7c287db3db8cc126790c0c14ffcec2226e"
        )
    }

    modules = {}

    sys.dont_write_bytecode = True

    for key, (path, digest) in runner_paths.items():
        modules[key] = load_verified(path, digest)
        history_hashes[path] = digest

    owner = modules["owner"]
    f02 = modules["f02"]
    cache = modules["cache"]
    protocol = modules["protocol"]

    for name, digest in f02.OWNER_HASHES.items():
        path = OWNER / name

        need(
            sha(path) == digest,
            "Historical MySQL owner input mismatch"
        )

        history_hashes[path] = digest

    record("HISTORICAL_RUNNER_HASHES", "PASS")

    progress(15, "Creating isolated backend workspace")

    shutil.copytree(STAGE / "backend", WORK)

    backend_expected = {
        k.removeprefix("backend/"): v
        for k, v in expected.items()
        if k.startswith("backend/")
    }

    need(
        manifest(WORK) == backend_expected,
        "Backend copy mismatch"
    )

    record(
        "BACKEND_COPY",
        f"{len(backend_expected)}/{len(backend_expected)} PASS"
    )

    sanitize_environment()
    os.chdir(RUN)

    site = Path(
        sysconfig.get_path("purelib")
    ).resolve(strict=True)

    vendor = Path(
        r"C:\Users\Cui\AppData\Local\Temp\CoupleJudge_P8F6I_Stage_567cb68e7134\mysql_driver_0a57a5d632b4\vendor"
    ).resolve(strict=True)

    need(site.is_dir(), "Historical site missing")
    need(
        (vendor / "pymysql/__init__.py").is_file(),
        "Historical PyMySQL missing"
    )

    sys.path[:0] = [
        str(WORK),
        str(vendor),
        str(site)
    ]

    import sqlalchemy
    import pymysql
    import importlib.metadata as metadata

    need(
        Path(pymysql.__file__).resolve().is_relative_to(vendor),
        "PyMySQL loaded from unexpected path"
    )

    versions = [
        d.version
        for d in metadata.distributions(path=[str(vendor)])
        if d.metadata.get("Name", "").lower() == "pymysql"
    ]

    need(
        versions == ["1.1.2"],
        "Unexpected PyMySQL distribution version"
    )

    record("PYMYSQL_VERSION", versions[0])
    record("HISTORICAL_VENDOR_REUSED", "PASS")
    import alembic
    import httpx
    import uvicorn
    import fastapi
    import pydantic
    import pydantic_core
    from pydantic_core import ArgsKwargs

    core = importlib.import_module(
        "pydantic_core._pydantic_core"
    )

    for module in (
        fastapi,
        pydantic,
        pydantic_core,
        core,
        sqlalchemy,
        alembic,
        httpx,
        uvicorn
    ):
        need(
            Path(module.__file__).resolve().is_relative_to(site),
            "Mixed dependency environment"
        )

    record("PYTHON_VERSION", sys.version.split()[0])
    record("FASTAPI_VERSION", metadata.version("fastapi"))
    record("PYDANTIC_VERSION", metadata.version("pydantic"))
    record("PYDANTIC_CORE_VERSION", metadata.version("pydantic_core"))
    record("PYDANTIC_CORE_IMPORT", "PASS")
    record("DEPENDENCY_ENVIRONMENT_ISOLATION", "PASS")

    record("BACKEND_DEPENDENCIES", "PASS")
    record("AMBIENT_DATABASE_ENV_INHERITED", "NO")

    progress(22, "Checking Docker and pinned MySQL image")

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
            owner.IMAGE,
            "--format", "{{.Id}}"
        ).stdout.strip() == owner.IMAGE,
        "Pinned MySQL image unavailable"
    )

    record("PINNED_MYSQL_IMAGE", "PASS")
    record(
        "EXISTING_CONTAINERS",
        len(before_containers)
    )

    with (RUN / "SECURITY_REGRESSION.log").open(
        "w", encoding="utf-8"
    ) as log, contextlib.redirect_stdout(log), \
         contextlib.redirect_stderr(log):

        progress(30, "Testing supervisor and cache policy")

        cache.local_policy(
            WORK, RUN, site, vendor
        )

        record("SUPERVISOR_AND_LOCAL_CACHE_POLICY", "PASS")

        progress(40, "Starting owned temporary MySQL")

        def exercise(engine, backend, migration):
            need(
                engine.url.host == "127.0.0.1"
                and engine.url.database ==
                "btwn_b4_synthetic",
                "Unexpected test database target"
            )

            progress(50, "Testing real relationship protocol")

            protocol.mysql_contract(
                engine,
                WORK,
                f02.migrate,
                RUN,
                site,
                vendor,
                cache
            )

            record("MYSQL_RELATIONSHIP_PROTOCOL", "PASS")
            record("POST_UNLINK_ACCESS_DENIAL", "PASS")
            record("REAL_TCP_CACHE_POLICY", "PASS")

            progress(68, "Extending live API regression")

            additional_http_regression(
                engine,
                WORK,
                cache,
                site,
                vendor
            )

            progress(92, "Removing owned test container")

        owner.test = exercise

        original_argv = sys.argv[:]

        try:
            sys.argv = [
                str(OWNER / "run_mysql.py"),
                str(OWNER),
                str(site),
                str(vendor),
                str(RUN)
            ]

            owner.main()

        finally:
            sys.argv = original_argv

    outcome = read_json(RUN / "result.json")

    need(
        outcome.get("mysql_synthetic_passed") is True
        and outcome.get("container_removed") is True
        and outcome.get(
            "production_migration_applied"
        ) is False,
        "Owned MySQL regression gate failed"
    )

    record("TEMPORARY_MYSQL_REGRESSION", "PASS")
    record("OWNED_CONTAINER_REMOVED", "PASS")

    progress(96, "Verifying source and historical assets")

    need(
        manifest(WORK) == backend_expected,
        "Test backend source changed"
    )

    record("TEST_BACKEND_UNCHANGED", "PASS")

    exit_code = 0

except Exception as error:
    record("ERROR_TYPE", type(error).__name__)
    record("FAILED_STAGE", state["message"])

    with (RUN / "ERROR_DETAILS.log").open(
        "w", encoding="utf-8"
    ) as f:
        traceback.print_exc(file=f)

    if isinstance(error, ModuleNotFoundError):
        record("MISSING_MODULE", error.name)

finally:
    try:
        progress(98 if exit_code == 0 else state["percent"], "Final integrity and container checks")

        expected = verify()

        record(
            "SOURCE_MANIFEST_AFTER",
            f"{len(expected)}/{len(expected)} PASS"
        )

        record("CHECKPOINT_UNCHANGED", "PASS")

        for path, digest in history_hashes.items():
            need(
                sha(path) == digest,
                "Historical test asset changed"
            )

        record("HISTORICAL_ASSETS_UNCHANGED", "PASS")

        if before_containers is not None:
            current = container_inventory()

            need(
                current == before_containers,
                "Container inventory differs"
            )

            record(
                "PREEXISTING_CONTAINERS_UNCHANGED",
                "PASS"
            )

    except Exception as error:
        record("FINAL_INTEGRITY", "FAIL")
        record("FINAL_ERROR_TYPE", type(error).__name__)
        exit_code = 1

    stop_event.set()
    thread.join(timeout=6)

    record("DATABASE_SCOPE", "SYNTHETIC_ONLY")
    record("PRODUCTION_MIGRATION", "NOT_EXECUTED")
    record("REAL_WECHAT_LOGIN", "NOT_TESTED")
    record("TERMINAL_HTTP_PROOF_AND_RACES", "PENDING")
    record("FULL_30_ROUTE_REGRESSION", "PENDING")
    record("LIVE_HTTPS_PROXY", "PENDING")
    record("FULL_BUILD_EXECUTED", "NO")
    record("RELEASE_GATE", "V1_NO_GO")

    record(
        "U7B_STATUS",
        "PASS" if exit_code == 0 else "FAIL"
    )

    record("EXIT_CODE", exit_code)
    record("EVIDENCE_PATH", str(RUN))

    report = "\n".join(
        ["===== BTWN U7B R3 FINAL REPORT ====="]
        + [
            f"{key}: {value}"
            for key, value in results
        ]
        + ["===== END FINAL REPORT ====="]
    )

    (RUN / "FINAL_REPORT.txt").write_text(
        report, encoding="utf-8"
    )

    progress(
        100 if exit_code == 0 else state["percent"],
        "Completed" if exit_code == 0 else "Failed"
    )

    console.write("\n\n" + report + "\n")
    console.flush()

raise SystemExit(exit_code)


