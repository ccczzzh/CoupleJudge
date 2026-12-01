import hashlib
import subprocess
import sys
import tokenize

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()
PATCHES = ROOT / "Development/Patches"

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def replace_once(source, old, new):
    need(
        source.count(old) == 1,
        "Unexpected D1 patch anchor"
    )
    return source.replace(old, new, 1)

try:
    candidates = []

    for path in PATCHES.glob(
        "u10_bug001_d1_*.py"
    ):
        with tokenize.open(path) as f:
            source = f.read()

        if (
            "MATCHING_PENDING_DECISIONS" in source
            and "list_my_decisions" in source
        ):
            candidates.append((path, source))

    need(candidates, "D1 runner not found")

    versions = {
        hashlib.sha256(
            source.encode("utf-8")
        ).hexdigest()
        for _,source in candidates
    }

    need(
        len(versions) == 1,
        "Multiple different D1 runners found"
    )

    original, source = candidates[0]

    original_hash = hashlib.sha256(
        original.read_bytes()
    ).hexdigest()

    source = replace_once(
        source,
        '"U10_BUG001_D1_"',
        '"U10_BUG001_D2_"'
    )

    source = replace_once(
        source,
        "===== U10 BUG001 D1 FINAL REPORT =====",
        "===== U10 BUG001 D2 FINAL REPORT ====="
    )

    source = replace_once(
        source,
        "from sqlalchemy import create_engine, select",
        "from sqlalchemy import create_engine, select, func"
    )

    source = replace_once(
        source,
        '''            rows = db.scalars(
                select(Decision).where(
                    Decision.title == title
                )
            ).all()

            report["MATCHING_DECISIONS"] = len(rows)

            pending = [
                row for row in rows
                if row.invitation_status == "pending"
            ]

            report["MATCHING_PENDING_DECISIONS"] = len(
                pending
            )

            report["MATCHING_COUPLES"] = len({
                row.couple_id for row in rows
            })

            cases = []

            for row in pending:''',
        '''            report["TOTAL_DECISIONS"] = db.scalar(
                select(func.count()).select_from(Decision)
            )

            report["TOTAL_PENDING_DECISIONS"] = db.scalar(
                select(func.count())
                .select_from(Decision)
                .where(
                    Decision.invitation_status == "pending"
                )
            )

            report["TOTAL_ACTIVE_COUPLES"] = db.scalar(
                select(func.count())
                .select_from(Couple)
                .where(Couple.status == "active")
            )

            rows = db.scalars(
                select(Decision)
                .order_by(
                    Decision.created_at.desc(),
                    Decision.case_id.desc()
                )
                .limit(20)
            ).all()

            report["RECENT_DECISIONS_INSPECTED"] = len(rows)

            report["RECENT_PENDING_DECISIONS"] = sum(
                row.invitation_status == "pending"
                for row in rows
            )

            report["EXACT_TITLE_MATCHES_IN_RECENT"] = (
                sum(row.title == title for row in rows)
                if title else "NOT_REQUESTED"
            )

            cases = []

            for case_index, row in enumerate(rows, 1):'''
    )

    source = replace_once(
        source,
        '''                item = {
                    "COUPLE_FOUND": True,''',
        '''                item = {
                    "CASE_INDEX": case_index,
                    "INVITATION_STATUS": row.invitation_status,
                    "DECISION_STATUS": row.status,
                    "TITLE_MATCH": (
                        row.title == title
                        if title else None
                    ),
                    "COUPLE_FOUND": True,'''
    )

    source = replace_once(
        source,
        'report["PENDING_CASES"] = cases',
        'report["RECENT_CASES"] = cases'
    )

    source = replace_once(
        source,
        '''    title = input(
        "Enter the exact TEST decision title: "
    ).strip()

    need(
        0 < len(title) <= 255,
        "Invalid test title"
    )''',
        '''    title = input(
        "Optional test title (press Enter to skip): "
    ).strip()

    need(
        len(title) <= 255,
        "Invalid test title"
    )'''
    )

    compile(source, "u10_bug001_d2.py", "exec")

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid4().hex[:8]
    )

    target = PATCHES / (
        "u10_bug001_d2_" + stamp + ".py"
    )

    with target.open("x", encoding="utf-8") as f:
        f.write(source)

    print("[PRECHECK] D2 syntax: PASS")
    print("[RUN] Starting read-only decision inventory...")

    result = subprocess.run(
        [sys.executable, "-B", str(target)],
        cwd=ROOT
    )

    unchanged = hashlib.sha256(
        original.read_bytes()
    ).hexdigest() == original_hash

    print("\n===== D2 PATCH VERIFICATION =====")
    print("D1_UNCHANGED:", unchanged)
    print("D2_SYNTAX: PASS")
    print("D2_SHA256:", hashlib.sha256(
        target.read_bytes()
    ).hexdigest())
    print("SOURCE_MODIFIED: NO")
    print("EXIT_CODE:", result.returncode)
    print("===== END REPORT =====")

    raise SystemExit(
        result.returncode if unchanged else 1
    )

except Exception as error:
    print("\n===== D2 PRECHECK REPORT =====")
    print("STATUS: FAIL")
    print("ERROR_TYPE:", type(error).__name__)
    print("ERROR:", str(error))
    print("===== END REPORT =====")
    raise SystemExit(1)
