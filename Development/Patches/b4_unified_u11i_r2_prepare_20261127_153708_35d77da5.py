import hashlib
import json
import re
import subprocess
import sys
import tokenize

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()
PATCHES = ROOT / "Development/Patches"

D2_SHA = (
    "4b5a53b25b585686c9f1da75b92386cb"
    "ba9446a5162c9740d69182eed31fd547"
)

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def replace(source, old, new):
    count = source.count(old)

    if count != 1:
        raise RuntimeError(
            "Unexpected D2 patch anchor; "
            + "count=" + str(count)
            + "; anchor=" + repr(old[:100])
        )

    return source.replace(old,new,1)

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
                len(summaries) == 2
                and summaries[1]["decisions"] == 1
                and summaries[1]["bank_records"] == 0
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
        "NEW_RELATION_BANK_EMPTY"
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

ARTIFACT_CHECK = r'''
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
'''

try:
    candidates = [
        p for p in PATCHES.glob(
            "u10_bug001_d2_*.py"
        )
        if hashlib.sha256(
            p.read_bytes()
        ).hexdigest() == D2_SHA
    ]

    need(
        len(candidates) >= 1,
        "Verified D2 runner not found"
    )

    original = candidates[0]

    with tokenize.open(original) as f:
        source = f.read()

    source = replace(
        source,
        '"U10_BUG001_D2_"',
        '"B4_UNIFIED_U11I_R2_"'
    )

    source = replace(
        source,
        "===== U10 BUG001 D2 FINAL REPORT =====",
        "===== B4 UNIFIED U11I FINAL REPORT ====="
    )

    source = replace(
        source,
        "import json\nimport os\n",
        "import json\nimport hashlib\n"
        "import threading\n"
        "import urllib.request\n"
        "import os\n",
    )

    source = replace(
        source,
        '''    title = input(
        "Optional test title (press Enter to skip): "
    ).strip()

    need(
        len(title) <= 255,
        "Invalid test title"
    )''',
        '    title = ""'
    )

    pattern = r'PROBE = r""".*?"""'

    need(
        len(re.findall(
            pattern,source,re.S
        )) == 1,
        "Unexpected D2 probe structure"
    )

    source = re.sub(
        pattern,
        lambda _: 'PROBE = r"""'+PROBE+'"""',
        source,
        count=1,
        flags=re.S
    )

    source = replace(
        source,
        'for role in ("api","db"):',
        'for role in ("api","db","proxy"):'
    )

    source = replace(
        source,
        '    progress(50, "Checking decision roles read-only")',
        ARTIFACT_CHECK
        + '\n    progress(55, "Auditing final test database")'
    )

    source = replace(
        source,
        'input=json.dumps({"title":title}),',
        'input=json.dumps({"app_manifest":app_manifest}),'
    )

    source = replace(
        source,
        '    progress(90, "Saving sanitized diagnostic evidence")',
        '''    progress(85, "Checking final local service health")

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

    progress(95, "Saving final sanitized audit evidence")'''
    )

    source = replace(
        source,
        'START = time.monotonic()',
        '''START = time.monotonic()
HEARTBEAT_STOP = threading.Event()
CURRENT_STAGE = {"percent":0,"message":"Starting"}'''
    )

    source = replace(
        source,
        'def progress(p, text):',
        '''def progress(p, text):
    CURRENT_STAGE.update(percent=p,message=text)'''
    )

    source = replace(
        source,
        'PROBE = r"""',
        '''def heartbeat():
    while not HEARTBEAT_STOP.wait(5):
        progress(
            CURRENT_STAGE["percent"],
            CURRENT_STAGE["message"]
        )

threading.Thread(
    target=heartbeat,daemon=True
).start()

PROBE = r"""'''
    )

    source = replace(
        source,
        'finally:\n    results["DATABASE_MUTATIONS"]',
        '''finally:
    HEARTBEAT_STOP.set()
    results["MANUAL_U10_U11_REPORTED_CHECKS"] = 89
    results["MANUAL_CHECKS_INDEPENDENTLY_RERUN"] = "NO"
    results["SIMULATOR_BUG001"] = "OPEN"
    results["G02_S2_P0"] = "OPEN"
    results["F5C2_READ_TIMING_RISK"] = "OPEN"
    results["GIT_COMMIT_OR_PUSH"] = "NO"
    results["DATABASE_MUTATIONS"]'''
    )

    compile(
        source,
        "b4_unified_u11i.py",
        "exec"
    )

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        +"_"+uuid4().hex[:8]
    )

    target = PATCHES / (
        "b4_unified_u11i_r2_"+stamp+".py"
    )

    with target.open("x",encoding="utf-8") as f:
        f.write(source)

    print("[PRECHECK] U11I syntax: PASS")
    print("[RUN] Final read-only audit")

    result = subprocess.run(
        [sys.executable,"-B",str(target)],
        cwd=ROOT
    )

    unchanged = (
        hashlib.sha256(
            original.read_bytes()
        ).hexdigest() == D2_SHA
    )

    print("\n===== U11I RUNNER VERIFICATION =====")
    print("D2_UNCHANGED:",unchanged)
    print("U11I_SYNTAX: PASS")
    print("U11I_SHA256:",hashlib.sha256(
        target.read_bytes()
    ).hexdigest())
    print("EXIT_CODE:",result.returncode)
    print("===== END REPORT =====")

    raise SystemExit(
        result.returncode if unchanged else 1
    )

except Exception as error:
    print("\n===== U11I PRECHECK REPORT =====")
    print("STATUS: FAIL")
    print("ERROR_TYPE:",type(error).__name__)
    print("ERROR:",str(error))
    print("===== END REPORT =====")
    raise SystemExit(1)
