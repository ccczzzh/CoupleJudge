import json
import hashlib
import threading
import urllib.request
import os
import subprocess
import time
from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()

STACK = ROOT / "Testing/Runs/B4_UNIFIED_U9B3B_R2_20261127_134741_f5595212"

RUN = ROOT / "Testing/Runs" / (
    "B4_UNIFIED_U11I_R4_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + uuid4().hex[:8]
)

RUN.mkdir(parents=True, exist_ok=False)

START = time.monotonic()
HEARTBEAT_STOP = threading.Event()
CURRENT_STAGE = {"percent":0,"message":"Starting"}
results = {}
local_titles = []
exit_code = 1

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def cmd(*args, data=None, timeout=20):
    p = subprocess.run(
        list(map(str, args)),
        input=data,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout
    )
    need(
        p.returncode == 0,
        "Command failed: "
        + Path(args[0]).name
        + " " + str(args[1])
    )
    return p.stdout.strip()

def progress(p, text):
    CURRENT_STAGE.update(percent=p,message=text)
    filled = int(p * 30 / 100)
    bar = "#" * filled + "-" * (30-filled)
    print(
        f"[{bar}] {p}% | {text} | "
        f"{time.monotonic()-START:.1f}s",
        flush=True
    )

def heartbeat():
    while not HEARTBEAT_STOP.wait(5):
        progress(
            CURRENT_STAGE["percent"],
            CURRENT_STAGE["message"]
        )

threading.Thread(
    target=heartbeat,daemon=True
).start()

PROBE = r"""
import os
import sys
import json
import hashlib

from pathlib import Path
from collections import Counter
from sqlalchemy import create_engine, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

try:
    inputs = json.load(sys.stdin)
    expected = inputs["app_manifest"]

    matched = 0

    for rel,digest in expected.items():
        path = Path("/app/app") / rel

        if (
            path.is_file()
            and hashlib.sha256(
                path.read_bytes()
            ).hexdigest() == digest
        ):
            matched += 1

    report = {
        "RUNTIME_APP_EXPECTED":len(expected),
        "RUNTIME_APP_MATCHED":matched,
        "RUNTIME_APP_INTEGRITY":
            matched == len(expected) == 73
    }

    url = make_url(
        os.environ["COUPLEJUDGE_DATABASE_URL"]
    )

    assert url.drivername == "mysql+pymysql"
    assert url.host == "cj-test-db"
    assert url.port == 3306
    assert url.database == "btwn_b4_synthetic"
    assert url.username == "btwn_b4_test"

    report["TEST_DSN_VERIFIED"] = True

    from app.models.couple import Couple
    from app.models.decision import Decision
    from app.models.compromise_record import CompromiseRecord

    engine = create_engine(
        url,echo=False,hide_parameters=True
    )

    with engine.connect() as conn:
        conn.exec_driver_sql(
            "START TRANSACTION READ ONLY"
        )

        report["READ_ONLY_TRANSACTION"] = True

        db = Session(
            bind=conn,autoflush=False
        )

        try:
            couples = db.scalars(
                select(Couple)
            ).all()

            decisions = db.scalars(
                select(Decision)
            ).all()

            records = db.scalars(
                select(CompromiseRecord)
            ).all()

            status_counts = Counter(
                c.status for c in couples
            )

            report["TOTAL_RELATIONSHIPS"] = len(
                couples
            )

            report["RELATIONSHIP_STATUS_COUNTS"] = (
                dict(status_counts)
            )

            report["TOTAL_DECISIONS"] = len(
                decisions
            )

            report["TOTAL_LOVE_BANK_RECORDS"] = (
                len(records)
            )

            member_sets = [
                frozenset((
                    c.partner_a_id,
                    c.partner_b_id
                ))
                for c in couples
            ]

            report["TWO_DISTINCT_RELATIONSHIPS"] = (
                len(couples) == 2
                and len({
                    c.couple_id for c in couples
                }) == 2
            )

            report["SAME_TWO_TEST_MEMBERS"] = (
                len(member_sets) == 2
                and all(
                    len(s) == 2
                    for s in member_sets
                )
                and len(set(member_sets)) == 1
            )

            report["BOTH_RELATIONSHIPS_UNLINKED"] = (
                len(couples) == 2
                and status_counts["unlinked"] == 2
            )

            report["NO_ACTIVE_OR_PAUSED_RELATION"] = (
                status_counts["active"] == 0
                and status_counts["paused"] == 0
            )

            couple_map = {
                c.couple_id:c
                for c in couples
            }

            decision_map = {
                d.case_id:d
                for d in decisions
            }

            report["ALL_DECISION_CREATORS_VALID"] = all(
                d.couple_id in couple_map
                and d.created_by in (
                    couple_map[d.couple_id].partner_a_id,
                    couple_map[d.couple_id].partner_b_id
                )
                for d in decisions
            )

            report["ALL_BANK_RECORDS_HAVE_DECISION"] = (
                all(
                    r.case_id in decision_map
                    for r in records
                )
            )

            report["NO_DUPLICATE_BANK_CASES"] = (
                len(records) ==
                len({r.case_id for r in records})
            )

            summaries = []

            for couple in couples:
                cases = [
                    d for d in decisions
                    if d.couple_id == couple.couple_id
                ]

                case_ids = {
                    d.case_id for d in cases
                }

                bank = [
                    r for r in records
                    if r.case_id in case_ids
                ]

                summaries.append({
                    "status":couple.status,
                    "decisions":len(cases),
                    "bank_records":len(bank),
                    "decision_statuses":dict(Counter(
                        d.status for d in cases
                    ))
                })

            import ast
            import inspect

            from app.models import CurrentCoupleMembership
            from app.services.couple_unlink import _finalize_unlink

            report["CURRENT_MEMBERSHIP_COUNT"] = len(
                db.scalars(
                    select(CurrentCoupleMembership)
                ).all()
            )

            report["MEMBERSHIP_CLEARED"] = (
                report["CURRENT_MEMBERSHIP_COUNT"] == 0
            )

            methods = Counter(
                c.unlink_method for c in couples
            )

            report["UNLINK_METHOD_COUNTS"] = dict(
                methods
            )

            report["BOTH_UNLINK_METHODS_VERIFIED"] = (
                methods == Counter({
                    "mutual":1,
                    "safety":1
                })
            )

            report["UNLINK_TIMESTAMPS_PRESENT"] = all(
                c.unlinked_at is not None
                for c in couples
            )

            tree = ast.parse(
                inspect.getsource(_finalize_unlink)
            )

            delete_targets = []

            for node in ast.walk(tree):
                if not isinstance(node,ast.Call):
                    continue

                if (
                    isinstance(node.func,ast.Name)
                    and node.func.id == "delete"
                    and node.args
                ):
                    arg = node.args[0]

                    delete_targets.append(
                        arg.id
                        if isinstance(arg,ast.Name)
                        else "OTHER"
                    )

            report["DIRECT_UNLINK_DELETE_TARGETS"] = (
                sorted(set(delete_targets))
            )

            expected_titles = {
                "INITIAL_STRUCTURED":"\u5468\u672b\u5403\u4ec0\u4e48",
                "INITIAL_QUICK":"\u5468\u672b\u53bb\u54ea\u91cc\u73a9",
                "R04_T01":"R04-T01",
                "R04_T02":"R04-T02",
                "U10F_F01":"U10F-F01",
                "U10F_F02":"U10F-F02",
                "U11_NEW_RELATION":"U11-NEW-RELATION"
            }

            inventory = {}

            for label,title in expected_titles.items():
                if label.startswith("INITIAL_"):
                    matched = [
                        d for d in decisions
                        if d.title.strip() == title
                    ]
                else:
                    matched = [
                        d for d in decisions
                        if d.title.strip().startswith(title)
                    ]

                inventory[label] = {
                    "count":len(matched),
                    "relationship_methods":sorted([
                        str(couple_map[d.couple_id].unlink_method)
                        for d in matched
                        if d.couple_id in couple_map
                    ]),
                    "decision_statuses":dict(Counter(
                        d.status for d in matched
                    ))
                }

            trace = []
            local_titles = []

            ordered = sorted(
                decisions,
                key=lambda d:(
                    d.created_at.isoformat()
                    if d.created_at else "",
                    str(d.case_id)
                )
            )

            for index,d in enumerate(ordered,1):
                couple = couple_map.get(d.couple_id)

                labels = [
                    label
                    for label,title in expected_titles.items()
                    if (
                        d.title.strip() == title
                        if label.startswith("INITIAL_")
                        else d.title.strip().startswith(title)
                    )
                ]

                trace.append({
                    "CASE_INDEX":index,
                    "KNOWN_LABELS":labels or ["OTHER"],
                    "CREATED_AT_UTC":(
                        d.created_at.isoformat()
                        if d.created_at else None
                    ),
                    "DECISION_STATUS":d.status,
                    "INVITATION_STATUS":d.invitation_status,
                    "RELATIONSHIP_METHOD":(
                        couple.unlink_method
                        if couple else None
                    ),
                    "RELATIONSHIP_UNLINKED_AT_UTC":(
                        couple.unlinked_at.isoformat()
                        if couple and couple.unlinked_at
                        else None
                    ),
                    "BANK_RECORD_COUNT":sum(
                        r.case_id == d.case_id
                        for r in records
                    )
                })

                local_titles.append({
                    "CASE_INDEX":index,
                    "TITLE":d.title
                })

            report["ACTUAL_CASE_TRACE"] = trace
            report["LOCAL_ONLY_TITLES"] = local_titles
            report["TRACE_COMPLETED"] = True

            report["EXPECTED_CASE_INVENTORY"] = (
                inventory
            )

            report["EXPECTED_CASES_FOUND"] = sum(
                row["count"] == 1
                for row in inventory.values()
            )

            report["MISSING_EXPECTED_CASES"] = [
                name for name,row in inventory.items()
                if row["count"] == 0
            ]

            report["DUPLICATE_EXPECTED_CASES"] = [
                name for name,row in inventory.items()
                if row["count"] > 1
            ]

            report["EXPECTED_CASES_COMPLETE"] = (
                report["EXPECTED_CASES_FOUND"] == 7
            )

            safety_ids = {
                c.couple_id for c in couples
                if c.unlink_method == "safety"
            }

            safety_cases = {
                d.case_id for d in decisions
                if d.couple_id in safety_ids
            }

            report["SAFETY_RELATION_DECISION_COUNT"] = (
                len(safety_cases)
            )

            report["SAFETY_RELATION_BANK_COUNT"] = sum(
                r.case_id in safety_cases
                for r in records
            )

            report["NEW_RELATION_BANK_EMPTY_INDEPENDENT"] = (
                len(safety_ids) == 1
                and report["SAFETY_RELATION_BANK_COUNT"] == 0
            )

            summaries.sort(
                key=lambda item:item["decisions"],
                reverse=True
            )

            report["RELATIONSHIP_SUMMARIES"] = (
                summaries
            )

            report["OLD_AND_NEW_DATA_SEPARATE"] = (
                len(summaries) == 2
                and summaries[0]["decisions"] > 1
                and summaries[1]["decisions"] == 1
            )

            report["OLD_BANK_RECORDS_RETAINED"] = (
                len(summaries) == 2
                and summaries[0]["bank_records"] >= 1
            )

            report["NEW_RELATION_BANK_EMPTY"] = (
                report["NEW_RELATION_BANK_EMPTY_INDEPENDENT"]
            )

        finally:
            db.close()
            conn.rollback()

    engine.dispose()

    checks = [
        "RUNTIME_APP_INTEGRITY",
        "TEST_DSN_VERIFIED",
        "READ_ONLY_TRANSACTION",
        "TWO_DISTINCT_RELATIONSHIPS",
        "SAME_TWO_TEST_MEMBERS",
        "BOTH_RELATIONSHIPS_UNLINKED",
        "NO_ACTIVE_OR_PAUSED_RELATION",
        "ALL_DECISION_CREATORS_VALID",
        "ALL_BANK_RECORDS_HAVE_DECISION",
        "NO_DUPLICATE_BANK_CASES",
        "OLD_AND_NEW_DATA_SEPARATE",
        "OLD_BANK_RECORDS_RETAINED",
        "NEW_RELATION_BANK_EMPTY",
        "MEMBERSHIP_CLEARED",
        "BOTH_UNLINK_METHODS_VERIFIED",
        "UNLINK_TIMESTAMPS_PRESENT",
        "EXPECTED_CASES_COMPLETE"
    ]

    report["DB_RUNTIME_GATE"] = all(
        report.get(key) is True for key in checks
    )

    print(json.dumps(report))

    raise SystemExit(
        0 if report["DB_RUNTIME_GATE"] else 1
    )

except Exception as error:
    print(json.dumps({
        "PROBE_ERROR_TYPE":type(error).__name__
    }))

    raise SystemExit(1)
"""

try:
    title = ""

    progress(10, "Checking local Docker engine")

    need(
        not any(os.environ.get(k) for k in (
            "DOCKER_HOST", "DOCKER_CONTEXT"
        )),
        "Docker override detected"
    )

    context = cmd("docker","context","show")

    host = cmd(
        "docker","context","inspect",context,
        "--format","{{.Endpoints.docker.Host}}"
    )

    need(
        host.lower().startswith("npipe:"),
        "Docker engine is not local"
    )

    ownership = json.loads(
        (STACK/"OWNERSHIP.json").read_text(
            encoding="utf-8-sig"
        )
    )

    progress(25, "Verifying owned API and database")

    for role in ("api","db","proxy"):
        item = ownership["containers"][role]

        actual = cmd(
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
            actual == expected,
            "Owned container mismatch: "+role
        )

    net = ownership["networks"]["dbnet"]

    network_info = cmd(
        "docker","network","inspect",
        "--format",
        '{{.Id}}|{{.Internal}}|'
        '{{index .Labels "btwn.u9.nonce"}}',
        net["id"]
    )

    need(
        network_info == "|".join([
            net["id"],
            "true",
            ownership["nonce"]
        ]),
        "Unexpected database network"
    )

    members = json.loads(cmd(
        "docker","network","inspect",
        "--format","{{json .Containers}}",
        net["id"]
    ))

    need(
        set(members) == {
            ownership["containers"]["db"]["id"],
            ownership["containers"]["api"]["id"]
        },
        "Unexpected database network members"
    )

    results["OWNED_TEST_STACK"] = "PASS"


    progress(35,"Checking final source and build identity")

    stage_root = ROOT / (
        "Development/Stage/"
        "B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"
    )

    source_run = ROOT / (
        "Testing/Runs/"
        "B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"
    )

    freeze_run = ROOT / (
        "Testing/Runs/"
        "B4_UNIFIED_U9A_R1_20261127_121749_886e3984"
    )

    import_root = ROOT / (
        "Testing/Runs/"
        "B4_UNIFIED_U10A_R1_20261127_135440_498e39b3/"
        "weapp_project/dist"
    )

    source_path = source_run / (
        "SOURCE_INTEGRATED_SHA256.json"
    )

    if not source_path.is_file():
        source_path = stage_root / (
            "SOURCE_INTEGRATED_SHA256.json"
        )

    def manifest(path,count):
        data = json.loads(
            path.read_text(encoding="utf-8-sig")
        )

        need(
            isinstance(data,dict)
            and len(data) == count,
            "Invalid manifest"
        )

        result = {}

        for rel,digest in data.items():
            rel = rel.replace("\\","/")
            p = Path(rel)

            need(
                not p.is_absolute()
                and ".." not in p.parts
                and ":" not in rel,
                "Unsafe manifest path"
            )

            need(
                isinstance(digest,str)
                and len(digest) == 64
                and all(
                    c in "0123456789abcdef"
                    for c in digest.lower()
                ),
                "Invalid SHA256"
            )

            result[rel] = digest.lower()

        need(
            len(result) == count,
            "Duplicate manifest paths"
        )

        return result

    source_manifest = manifest(source_path,139)

    dist_manifest = manifest(
        freeze_run/"DIST_SHA256.json",56
    )

    def verify(root,files,exact=False):
        matched = 0

        for rel,digest in files.items():
            p = root / rel

            if (
                p.is_file()
                and hashlib.sha256(
                    p.read_bytes()
                ).hexdigest() == digest
            ):
                matched += 1

        extra = []

        if exact:
            actual = {
                p.relative_to(root).as_posix()
                for p in root.rglob("*")
                if p.is_file()
            }

            extra = sorted(
                actual-set(files)
            )

        return {
            "expected":len(files),
            "matched":matched,
            "extra":extra,
            "pass":
                matched == len(files)
                and not extra
        }

    results["FINAL_SOURCE"] = verify(
        stage_root,source_manifest
    )

    results["FINAL_FROZEN_DIST"] = verify(
        freeze_run/"frozen_weapp",
        dist_manifest,
        exact=True
    )

    results["FINAL_DEVTOOLS_DIST"] = verify(
        import_root,
        dist_manifest,
        exact=True
    )

    need(
        all(results[key]["pass"] for key in (
            "FINAL_SOURCE",
            "FINAL_FROZEN_DIST",
            "FINAL_DEVTOOLS_DIST"
        )),
        "Final artifact drift detected"
    )

    app_manifest = {
        rel[len("backend/app/"):]:digest
        for rel,digest in source_manifest.items()
        if rel.startswith("backend/app/")
    }

    need(
        len(app_manifest) == 73,
        "Unexpected runtime app file count"
    )

    progress(55, "Auditing final test database")

    p = subprocess.run(
        [
            "docker","exec","-i",
            ownership["containers"]["api"]["id"],
            "python","-B","-c",PROBE
        ],
        input=json.dumps({"app_manifest":app_manifest}),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30
    )

    try:
        data = json.loads(p.stdout.strip())
    except ValueError:
        raise RuntimeError(
            "Diagnostic response was not valid JSON"
        ) from None

    local_titles = data.pop(
        "LOCAL_ONLY_TITLES", []
    )
    results.update(data)

    need(
        p.returncode == 0,
        "Read-only diagnostic failed"
    )

    progress(85, "Checking final local service health")

    with urllib.request.urlopen(
        "http://127.0.0.1:7140/health",
        timeout=5
    ) as response:
        results["LOCAL_HEALTH_HTTP"] = response.status
        health = json.loads(response.read())

    results["RELEASE_READY_FALSE"] = (
        health.get("release_ready") is False
    )

    need(
        results["LOCAL_HEALTH_HTTP"] == 200
        and results["RELEASE_READY_FALSE"],
        "Unexpected local health response"
    )

    progress(95, "Saving final sanitized audit evidence")

    exit_code = 0

except Exception as e:
    results["ERROR_TYPE"] = type(e).__name__

    if isinstance(e, RuntimeError):
        results["ERROR"] = str(e)

finally:
    HEARTBEAT_STOP.set()
    results["MANUAL_U10_U11_REPORTED_CHECKS"] = 89
    results["MANUAL_CHECKS_INDEPENDENTLY_RERUN"] = "NO"
    results["SIMULATOR_BUG001"] = "OPEN"
    results["G02_S2_P0"] = "OPEN"
    results["F5C2_READ_TIMING_RISK"] = "OPEN"
    results["GIT_COMMIT_OR_PUSH"] = "NO"
    results["DATABASE_MUTATIONS"] = "NO"
    results["TOKENS_OR_USER_IDS_EXPORTED"] = "NO"
    results["CONTAINERS_MODIFIED"] = "NO"
    results["SOURCE_MODIFIED"] = "NO"
    results["TAILSCALE_CONFIG_MODIFIED"] = "NO"
    results["DIAGNOSTIC_STATUS"] = (
        "PASS" if exit_code == 0 else "FAIL"
    )
    results["RELEASE_GATE"] = "V1_NO_GO"
    results["EXIT_CODE"] = exit_code
    results["EVIDENCE_PATH"] = str(RUN)

    lines = ["===== B4 UNIFIED U11I R4 FINAL REPORT ====="]

    for key,value in results.items():
        lines.append(
            f"{key}: {json.dumps(value,ensure_ascii=False)}"
        )

    lines.append("===== END FINAL REPORT =====")

    report = "\n".join(lines)

    (RUN/"FINAL_REPORT.txt").write_text(
        report,encoding="utf-8"
    )

    progress(
        100,
        "Diagnostic completed"
        if exit_code == 0 else "Diagnostic failed"
    )

    print("\n"+report)

    print("\n===== LOCAL ONLY: CASE TITLES =====")
    for item in local_titles:
        print(json.dumps(item,ensure_ascii=True))
    print("===== END LOCAL ONLY =====")

raise SystemExit(exit_code)
