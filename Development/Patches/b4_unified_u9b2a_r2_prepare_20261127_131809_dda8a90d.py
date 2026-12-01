import ast
import hashlib
import subprocess
import sys
import tokenize

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd().resolve()
PATCHES = ROOT / "Development/Patches"

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def replace_once(source, old, new):
    need(
        source.count(old) == 1,
        "Patch anchor mismatch"
    )
    return source.replace(old, new, 1)

try:
    print(
        "[PRECHECK] Identifying U9B2A R1 source...",
        flush=True
    )

    candidates = []

    for path in sorted(
        PATCHES.glob("b4_unified_u9b2a_r1_*.py")
    ):
        with tokenize.open(path) as f:
            text = f.read()

        if all(marker in text for marker in (
            'B4_UNIFIED_U9B2A_R1_',
            'assert url.host == "cj-test-db"',
            '"start","-a",helper,timeout=180',
            'migration_code = r"""',
            'sha256:902451100580c2614a487eaeac218ef0f84fec4f03b6f8dfef5ef325c0825dc0'
        )):
            candidates.append((path, text))

    need(
        bool(candidates),
        "Compatible R1 script not found"
    )

    distinct = {
        hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest()
        for _, text in candidates
    }

    if len(distinct) != 1:
        for path, _ in candidates:
            print(
                "R1_CANDIDATE:",
                path.name,
                sha(path)
            )

        raise RuntimeError(
            "Multiple distinct R1 scripts; "
            "refusing ambiguous selection"
        )

    original, source = candidates[0]
    original_hash = sha(original)

    # Change only migration helper networking.
    source = replace_once(
        source,
        '''    assert url.host == "cj-test-db"''',
        '''    assert url.host == "127.0.0.1"
    assert url.port == 3306'''
    )

    source = replace_once(
        source,
        '''    helper = create_container(
        "migration",BACKEND,
        [
            "--network",db_net,''',
        '''    # Migration helper shares the owned DB network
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
            "--network","container:"+db,'''
    )

    source = replace_once(
        source,
        '''        ["-B","-c",migration_code],
        env=api_env
    )''',
        '''        ["-B","-c",migration_code],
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
    record("MIGRATION_DATABASE_PORT_PUBLISHED","NO")'''
    )

    # Add stage-specific migration diagnostics.
    source = replace_once(
        source,
        '''from pathlib import Path

try:
    import sqlalchemy as sa''',
        '''from pathlib import Path
import traceback

migration_phase = "IMPORT_DEPENDENCIES"

try:
    import sqlalchemy as sa'''
    )

    source = replace_once(
        source,
        '''    deadline = time.monotonic()+90

    while True:''',
        '''    migration_phase = "WAIT_FOR_MYSQL"

    deadline = time.monotonic()+90

    while True:'''
    )

    source = replace_once(
        source,
        '''    versions = []

    for path in sorted(''',
        '''    migration_phase = "LOAD_MIGRATION_CHAIN"

    versions = []

    for path in sorted('''
    )

    source = replace_once(
        source,
        '''        for migration in versions:
            with Operations.context(''',
        '''        for migration in versions:
            migration_phase = (
                "UPGRADE_" + str(migration.revision)
            )

            with Operations.context('''
    )

    source = replace_once(
        source,
        '''    with engine.connect() as c:
        tables = sa.inspect(c).get_table_names()''',
        '''    migration_phase = "VERIFY_DATABASE_SCHEMA"

    with engine.connect() as c:
        tables = sa.inspect(c).get_table_names()'''
    )

    source = replace_once(
        source,
        '''except Exception as error:
    print(json.dumps({
        "status":"FAIL",
        "error_type":type(error).__name__
    }))
    raise SystemExit(2)''',
        '''except Exception as error:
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
    raise SystemExit(2)'''
    )

    # Preserve migration diagnostics BEFORE cleanup.
    source = replace_once(
        source,
        '''    migration_output = docker(
        "start","-a",helper,timeout=180
    )

    migration_result = json.loads(
        migration_output.splitlines()[-1]
    )''',
        '''    migration_process = subprocess.run(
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
    )'''
    )

    # Preserve the normal API DSN unchanged.
    source = replace_once(
        source,
        '"B4_UNIFIED_U9B2A_R1_"',
        '"B4_UNIFIED_U9B2A_R2_"'
    )

    source = replace_once(
        source,
        "===== BTWN U9B2A FINAL REPORT =====",
        "===== BTWN U9B2A R2 FINAL REPORT ====="
    )

    # Compile both runner and embedded migration code.
    compile(source, "u9b2a_r2.py", "exec")

    tree = ast.parse(source)

    embedded = [
        node.value.value
        for node in ast.walk(tree)
        if isinstance(node,ast.Assign)
        and any(
            isinstance(target,ast.Name)
            and target.id=="migration_code"
            for target in node.targets
        )
        and isinstance(node.value,ast.Constant)
    ]

    need(
        len(embedded)==1,
        "Embedded migration source not found"
    )

    compile(
        embedded[0],
        "migration_helper.py",
        "exec"
    )

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid4().hex[:8]
    )

    target = PATCHES / (
        "b4_unified_u9b2a_r2_"+stamp+".py"
    )

    with target.open("x",encoding="utf-8") as f:
        f.write(source)

    target_hash = sha(target)

    print("[PRECHECK] Syntax checks passed.",flush=True)

    print(
        "[RUN] Starting U9B2A R2...",
        flush=True
    )

    result = subprocess.run(
        [sys.executable,"-B",str(target)],
        cwd=ROOT
    )

    unchanged = sha(original)==original_hash

    final_code = (
        result.returncode if unchanged else 1
    )

    print(
        "\n===== U9B2A R2 PATCH VERIFICATION ====="
    )
    print("R1_SCRIPT:",original.name)
    print("R1_UNCHANGED:",unchanged)
    print("R1_SHA256:",original_hash)
    print("R2_SHA256:",target_hash)
    print("SYNTAX_PREFLIGHT: PASS")
    print("MIGRATION_SOURCE_MODIFIED: NO")
    print("BUSINESS_SOURCE_MODIFIED: NO")
    print("DEPENDENCIES_INSTALLED: NO")
    print("FINAL_EXIT_CODE:",final_code)
    print("===== END PATCH VERIFICATION =====")

    raise SystemExit(final_code)

except Exception as error:
    print("\n===== U9B2A R2 PRECHECK REPORT =====")
    print("STATUS: FAIL")
    print("ERROR_TYPE:",type(error).__name__)
    print("ERROR:",str(error))
    print("V1_NO_GO")
    print("===== END REPORT =====")

    raise SystemExit(1)
