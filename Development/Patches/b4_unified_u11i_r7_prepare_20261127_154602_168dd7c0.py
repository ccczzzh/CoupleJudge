import hashlib
import subprocess
import sys
import tokenize

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()
PATCHES = ROOT / "Development/Patches"

R6_SHA = (
    "7802bdb1fb88628759a6a7904cd970d6"
    "d7cf8104d8344f482f6e11b27e14dc8a"
)

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def replace(source, old, new):
    need(
        source.count(old) == 1,
        "Unexpected anchor: " + repr(old[:100])
    )

    return source.replace(old,new,1)

def replace_section(source, start, end, new):
    need(
        source.count(start) == 1
        and source.count(end) == 1,
        "Section anchors not unique"
    )

    a = source.index(start)
    b = source.index(end,a)

    return source[:a]+new+source[b:]

try:
    candidates = [
        p for p in PATCHES.glob(
            "b4_unified_u11i_r6_*.py"
        )
        if hashlib.sha256(
            p.read_bytes()
        ).hexdigest() == R6_SHA
    ]

    need(candidates,"Verified R6 runner not found")

    original = candidates[0]

    with tokenize.open(original) as f:
        source = f.read()

    source = replace(
        source,
        "B4_UNIFIED_U11I_R6_",
        "B4_UNIFIED_U11I_R7_"
    )

    source = replace(
        source,
        "U11I R6 FINAL REPORT",
        "U11I R7 FINAL REPORT"
    )

    source = replace(
        source,
        'TITLE = "U11I-R6-"',
        'TITLE = "U11I-R7-"'
    )

    source = replace_section(
        source,
        '    need(\n        len(base["relationships"]) == 2',
        '    old_cases = {',
        '''    active = [
        r for r in base["relationships"]
        if r["status"] == "active"
    ]

    historical = [
        r for r in base["relationships"]
        if r["status"] == "unlinked"
    ]

    need(
        len(base["relationships"]) == 3
        and len(active) == 1
        and len(historical) == 2
        and len(base["decisions"]) == 4
        and base["memberships"] == 2
        and active[0]["decisions"] == 0
        and active[0]["bank"] == 0
        and len(set(active[0]["members"])) == 2
        and all(
            r["members"] == active[0]["members"]
            for r in historical
        )
        and not marker_rows(base),
        "Unexpected already-bound baseline"
    )

    old_relations = {
        r["key"]:r
        for r in historical
    }

'''
    )

    source = replace_section(
        source,
        '    progress(20,"Waiting for controlled rebind")',
        '    new_key = active[0]["key"]',
        '''    progress(20,"Verifying existing new relationship")

    bound = base

    results["AFTER_REBIND"] = public_snapshot(bound)
    results["REUSED_EXISTING_BINDING"] = True

    need(
        history_unchanged(bound),
        "Historical data mismatch"
    )

'''
    )

    source = replace(
        source,
        '    results["ACCEPTANCE_PERSISTED"] = True',
        '''    results["ACCEPTANCE_PERSISTED"] = True

    progress(70,"Waiting for positive recommendation")

    wait_for_user(
        "STEP 3B: Complete structured proposals.\\n"
        "iPhone: Museum, budget GBP 50, cost GBP 20, "
        "available 180 min, duration 120 min.\\n"
        "Android: Park walk, budget GBP 50, cost GBP 10, "
        "available 180 min, duration 60 min.\\n"
        "Add a short reason on each device.\\n"
        "Do not select extra required features.\\n"
        "Generate the recommendation once.\\n"
        "Verify both devices show the same positive reminder.\\n"
        "Do not confirm the final outcome."
    )

    recommended = snapshot()
    matched = marker_rows(recommended)

    results["AFTER_RECOMMENDATION"] = (
        public_snapshot(recommended)
    )

    need(
        len(matched) == 1
        and matched[0]["key"] == new_case
        and matched[0]["relation"] == new_key,
        "Recommendation case identity mismatch"
    )

    saved = matched[0]

    results["NEW_RECOMMENDATION_METADATA"] = {
        k:v for k,v in saved.items()
        if k not in ("key","relation","marker")
    }

    need(
        saved["invitation"] == "accepted"
        and saved["recommendation_saved"]
        and saved["constraint_count"] == 2
        and saved["positive_reminder"]
        and not saved["conflict_reminder"]
        and saved["bank_count"] == 0
        and history_unchanged(recommended),
        "Positive recommendation persistence mismatch"
    )

    results["POSITIVE_REMINDER_PERSISTED"] = True'''
    )

    source = replace(
        source,
        '    results["POST_EXIT_DECISION_RETAINED"] = True',
        '''    need(
        matched[0] == saved
        and len(final["decisions"]) == 5,
        "Saved decision metadata changed after exit"
    )

    results["POST_EXIT_RECOMMENDATION_RETAINED"] = True

    results["POST_EXIT_DECISION_RETAINED"] = True'''
    )

    compile(source,"b4_unified_u11i_r7.py","exec")

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid4().hex[:8]
    )

    target = PATCHES / (
        "b4_unified_u11i_r7_"+stamp+".py"
    )

    with target.open("x",encoding="utf-8") as f:
        f.write(source)

    print("[PRECHECK] Verified R6 SHA256: PASS")
    print("[PRECHECK] R7 syntax: PASS")
    print("[RUN] Resuming from existing binding")

    result = subprocess.run(
        [sys.executable,"-B",str(target)],
        cwd=ROOT
    )

    unchanged = (
        hashlib.sha256(
            original.read_bytes()
        ).hexdigest() == R6_SHA
    )

    print("\n===== U11I R7 RUNNER VERIFICATION =====")
    print("R6_UNCHANGED:",unchanged)
    print("R7_SHA256:",hashlib.sha256(
        target.read_bytes()
    ).hexdigest())
    print("BUSINESS_SOURCE_MODIFIED: NO")
    print("EXIT_CODE:",result.returncode)
    print("===== END REPORT =====")

    raise SystemExit(
        result.returncode if unchanged else 1
    )

except Exception as error:
    print("\n===== U11I R7 PRECHECK REPORT =====")
    print("STATUS: FAIL")
    print("ERROR_TYPE:",type(error).__name__)
    print("ERROR:",str(error))
    print("===== END REPORT =====")
    raise SystemExit(1)
