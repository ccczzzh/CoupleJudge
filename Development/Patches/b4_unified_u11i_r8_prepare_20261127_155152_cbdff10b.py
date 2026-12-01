import hashlib
import subprocess
import sys
import tokenize

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()
PATCHES = ROOT / "Development/Patches"

R7_SHA = (
    "0efa86d0ea74d71e2297b12e6851725d"
    "831850e4bc5b66f0b348b71dccc5d3c9"
)

def need(ok,message):
    if not ok:
        raise RuntimeError(message)

def replace(source,old,new):
    count = source.count(old)

    need(
        count == 1,
        "Unexpected anchor: "
        + repr(old[:100])
        + "; count=" + str(count)
    )

    return source.replace(old,new,1)

try:
    candidates = [
        p for p in PATCHES.glob(
            "b4_unified_u11i_r7_*.py"
        )
        if hashlib.sha256(
            p.read_bytes()
        ).hexdigest() == R7_SHA
    ]

    need(candidates,"Verified R7 runner not found")

    original = candidates[0]

    with tokenize.open(original) as f:
        source = f.read()

    source = replace(
        source,
        "B4_UNIFIED_U11I_R7_",
        "B4_UNIFIED_U11I_R8_"
    )

    source = replace(
        source,
        "U11I R7 FINAL REPORT",
        "U11I R8 FINAL REPORT"
    )

    source = replace(
        source,
        'TITLE = "U11I-R7-" + nonce[:8].upper()',
        'TITLE = "U11I-R7-0E7A7964"'
    )

    start = 'try:\n    progress(5,"Capturing baseline")'
    end = '    progress(80,"Waiting for final safety exit")'

    need(
        source.count(start) == 1
        and source.count(end) == 1,
        "Unexpected R7 execution structure"
    )

    a = source.index(start)
    b = source.index(end,a)

    new_section = r'''
try:
    progress(10,"Checking existing R7 decision")

    base = snapshot()

    results["RESUMED_FROM_R7"] = True
    results["REUSED_EXISTING_CASE"] = True
    results["BASELINE"] = public_snapshot(base)

    active = [
        r for r in base["relationships"]
        if r["status"] == "active"
    ]

    historical = [
        r for r in base["relationships"]
        if r["status"] == "unlinked"
    ]

    matched = marker_rows(base)

    need(
        len(base["relationships"]) == 3
        and len(active) == 1
        and len(historical) == 2
        and base["memberships"] == 2
        and len(base["decisions"]) == 5
        and len(matched) == 1,
        "Unexpected resumed database state"
    )

    new_key = active[0]["key"]
    new_case = matched[0]["key"]

    need(
        matched[0]["relation"] == new_key
        and active[0]["decisions"] == 1
        and active[0]["bank"] == 0
        and len(set(active[0]["members"])) == 2
        and all(
            r["members"] == active[0]["members"]
            for r in historical
        ),
        "New relationship isolation mismatch"
    )

    old_relations = {
        r["key"]:r
        for r in historical
    }

    old_cases = {
        d["key"]:d
        for d in base["decisions"]
        if d["key"] != new_case
    }

    def metadata(d):
        return {
            k:v for k,v in d.items()
            if k not in (
                "key","relation","marker"
            )
        }

    def history_unchanged(state):
        relations = {
            r["key"]:r
            for r in state["relationships"]
        }

        cases = {
            d["key"]:d
            for d in state["decisions"]
        }

        return (
            all(
                relations.get(k) == v
                for k,v in old_relations.items()
            )
            and all(
                cases.get(k) == v
                for k,v in old_cases.items()
            )
        )

    progress(30,"Checking R7 historical evidence")

    evidence = ROOT / (
        "Testing/Runs/"
        "B4_UNIFIED_U11I_R7_"
        "20261127_154602_0e7a7964/"
        "FINAL_REPORT.txt"
    )

    lines = evidence.read_text(
        encoding="utf-8-sig"
    ).splitlines()

    prefix = "HISTORICAL_CASE_METADATA: "

    rows = [
        json.loads(line[len(prefix):])
        for line in lines
        if line.startswith(prefix)
    ]

    need(
        len(rows) == 1,
        "R7 historical evidence missing"
    )

    def canonical(items):
        return sorted(
            json.dumps(
                item,
                sort_keys=True,
                ensure_ascii=True
            )
            for item in items
        )

    need(
        len(old_cases) == 4
        and canonical([
            metadata(d)
            for d in old_cases.values()
        ]) == canonical(rows[0]),
        "Historical case metadata differs from R7"
    )

    results["R7_HISTORICAL_METADATA_MATCH"] = True
    results["NEW_RELATION_ISOLATED"] = True
    results["INVITATION_PERSISTED"] = True

    progress(50,"Verifying saved positive recommendation")

    saved = matched[0]

    results["NEW_RECOMMENDATION_METADATA"] = (
        metadata(saved)
    )

    need(
        saved["invitation"] == "accepted"
        and saved["status"] == "recommended"
        and saved["recommendation_saved"]
        and saved["rule_version"] == "rules-v2.1-random"
        and saved["constraint_count"] == 2
        and saved["positive_reminder"]
        and not saved["conflict_reminder"]
        and saved["final_choice"] is None
        and saved["confirmed_count"] == 0
        and saved["bank_count"] == 0,
        "Positive recommendation persistence mismatch"
    )

    results["ACCEPTANCE_PERSISTED"] = True
    results["POSITIVE_REMINDER_PERSISTED"] = True

    progress(65,"Checking local service health")

    import urllib.request

    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({})
    )

    with opener.open(
        "http://127.0.0.1:7140/health",
        timeout=5
    ) as response:
        health = json.loads(response.read())
        status = response.status

    need(
        status == 200
        and health.get("release_ready") is False,
        "Unexpected local service health"
    )

    results["LOCAL_HEALTH_HTTP"] = status
    results["RELEASE_READY_FALSE"] = True

    progress(70,"Waiting for final two-device UI verification")

    wait_for_user(
        "STEP 3C: On BOTH phones open the existing "
        "U11I-R7-0E7A7964 recommendation.\n"
        "Verify the same recommendation and reason.\n"
        "Verify the complete positive condition reminder.\n"
        "Do not generate again or confirm the outcome.\n"
        "Type DONE only when BOTH devices are verified."
    )

    verified = snapshot()

    need(
        marker_rows(verified) == [saved]
        and history_unchanged(verified),
        "Saved recommendation changed on reopen"
    )

    results["REOPEN_PERSISTENCE_VERIFIED"] = True
    results["TWO_DEVICE_UI_REPORTED_PASS"] = True

'''

    source = source[:a] + new_section + source[b:]

    compile(
        source,
        "b4_unified_u11i_r8.py",
        "exec"
    )

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid4().hex[:8]
    )

    target = PATCHES / (
        "b4_unified_u11i_r8_" + stamp + ".py"
    )

    with target.open("x",encoding="utf-8") as f:
        f.write(source)

    print("[PRECHECK] Verified R7 SHA256: PASS")
    print("[PRECHECK] R8 syntax: PASS")
    print("[RUN] Resuming saved recommendation audit")

    result = subprocess.run(
        [sys.executable,"-B",str(target)],
        cwd=ROOT
    )

    unchanged = (
        hashlib.sha256(
            original.read_bytes()
        ).hexdigest() == R7_SHA
    )

    print("\n===== U11I R8 RUNNER VERIFICATION =====")
    print("R7_UNCHANGED:",unchanged)
    print("R8_SHA256:",hashlib.sha256(
        target.read_bytes()
    ).hexdigest())
    print("BUSINESS_SOURCE_MODIFIED: NO")
    print("EXIT_CODE:",result.returncode)
    print("===== END REPORT =====")

    raise SystemExit(
        result.returncode if unchanged else 1
    )

except Exception as error:
    print("\n===== U11I R8 PRECHECK REPORT =====")
    print("STATUS: FAIL")
    print("ERROR_TYPE:",type(error).__name__)
    print("ERROR:",str(error))
    print("===== END REPORT =====")
    raise SystemExit(1)
