import hashlib
import subprocess
import sys
import tokenize

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()
PATCHES = ROOT / "Development/Patches"

R9_SHA = (
    "056f397be251d01179385bf081465ac37"
    "993acd43fba7e7aa02b7ed6dee058bb"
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
            "b4_unified_u11i_r9_*.py"
        )
        if hashlib.sha256(
            p.read_bytes()
        ).hexdigest() == R9_SHA
    ]

    need(candidates,"Verified R9 runner not found")

    original = candidates[0]

    with tokenize.open(original) as f:
        source = f.read()

    source = replace(
        source,
        "B4_UNIFIED_U11I_R9_",
        "B4_UNIFIED_U11I_R10_"
    )

    source = replace(
        source,
        "U11I R9 FINAL REPORT",
        "U11I R10 FINAL REPORT"
    )

    # Compare safe metadata with the previous report.
    # Digests use a new random salt in each execution,
    # so cross-run digest equality is not required.
    source = replace(
        source,
        '''    expected_conditions = sorted([''',
        '''    previous_report = ROOT / (
        "Testing/Runs/"
        "B4_UNIFIED_U11I_R9_"
        "20261127_155322_90187936/"
        "FINAL_REPORT.txt"
    )

    prefix = "NEW_RECOMMENDATION_METADATA: "

    previous_rows = [
        json.loads(line[len(prefix):])
        for line in previous_report.read_text(
            encoding="utf-8-sig"
        ).splitlines()
        if line.startswith(prefix)
    ]

    need(
        len(previous_rows) == 1,
        "Previous R9 metadata missing"
    )

    def changed_fields(before,after,excluded=()):
        return sorted(
            k for k in set(before)|set(after)
            if k not in excluded
            and before.get(k) != after.get(k)
        )

    previous_changes = changed_fields(
        previous_rows[0],
        metadata(saved),
        (
            "recommendation_digest",
            "reason_digest"
        )
    )

    results["R9_BASELINE_METADATA_DIFFERENCES"] = (
        previous_changes
    )

    results["R9_BASELINE_METADATA_MATCH"] = (
        not previous_changes
    )

    need(
        not previous_changes,
        "Current metadata differs from R9 baseline"
    )

    expected_conditions = sorted(['''
    )

    start = (
        '    progress(70,'
        '"Waiting for final two-device UI verification")'
    )

    end = (
        '    progress(80,'
        '"Waiting for final safety exit")'
    )

    need(
        source.count(start) == 1
        and source.count(end) == 1,
        "Unexpected reopen verification section"
    )

    a = source.index(start)
    b = source.index(end,a)

    new_section = r'''
    def transition_report(state):
        current = marker_rows(state)

        current_fields = (
            changed_fields(saved,current[0])
            if len(current) == 1
            else ["MARKER_COUNT_CHANGED"]
        )

        current_relations = {
            r["key"]:r
            for r in state["relationships"]
        }

        current_cases = {
            d["key"]:d
            for d in state["decisions"]
        }

        relation_changes = []

        for k,old in old_relations.items():
            now = current_relations.get(k)

            if now is None:
                relation_changes.append(
                    ["RELATION_MISSING"]
                )
            else:
                fields = changed_fields(old,now)

                if fields:
                    relation_changes.append(fields)

        case_changes = []

        for k,old in old_cases.items():
            now = current_cases.get(k)

            if now is None:
                case_changes.append(
                    ["CASE_MISSING"]
                )
            else:
                fields = changed_fields(old,now)

                if fields:
                    case_changes.append(fields)

        return {
            "current_case_count":len(current),
            "current_case_changed_fields":
                current_fields,
            "historical_relationship_changes":
                relation_changes,
            "historical_decision_changes":
                case_changes,
            "recommendation_content_unchanged":(
                len(current) == 1
                and current[0].get(
                    "recommendation_digest"
                ) == saved.get(
                    "recommendation_digest"
                )
            ),
            "recommendation_reason_unchanged":(
                len(current) == 1
                and current[0].get(
                    "reason_digest"
                ) == saved.get(
                    "reason_digest"
                )
            ),
            "database_summary":
                public_snapshot(state)
        }

    progress(70,"Waiting for iPhone reopen only")

    wait_for_user(
        "STEP 3C-1: On iPhone ONLY, reopen "
        "U11I-R7-0E7A7964.\n"
        "Verify the existing recommendation "
        "and positive reminder.\n"
        "Do not generate again, edit proposals, "
        "or confirm the outcome.\n"
        "Leave Android untouched."
    )

    after_iphone = snapshot()

    results["IPHONE_REOPEN_DIFF"] = (
        transition_report(after_iphone)
    )

    need(
        marker_rows(after_iphone) == [saved]
        and history_unchanged(after_iphone),
        "Database difference after iPhone reopen"
    )

    results["IPHONE_REOPEN_PERSISTENCE"] = True

    progress(75,"Waiting for Android reopen only")

    wait_for_user(
        "STEP 3C-2: On Android ONLY, reopen "
        "the same existing recommendation.\n"
        "Verify it matches iPhone.\n"
        "Do not generate again, edit proposals, "
        "or confirm the outcome.\n"
        "Leave iPhone untouched."
    )

    verified = snapshot()

    results["ANDROID_REOPEN_DIFF"] = (
        transition_report(verified)
    )

    need(
        marker_rows(verified) == [saved]
        and history_unchanged(verified),
        "Database difference after Android reopen"
    )

    results["ANDROID_REOPEN_PERSISTENCE"] = True
    results["REOPEN_PERSISTENCE_VERIFIED"] = True
    results["TWO_DEVICE_UI_REPORTED_PASS"] = True

'''

    source = source[:a] + new_section + source[b:]

    source = replace(
        source,
        '    final = snapshot()',
        '''    final = snapshot()

    results["POST_EXIT_DIFF"] = (
        transition_report(final)
    )'''
    )

    compile(
        source,
        "b4_unified_u11i_r10.py",
        "exec"
    )

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid4().hex[:8]
    )

    target = PATCHES / (
        "b4_unified_u11i_r10_"+stamp+".py"
    )

    with target.open("x",encoding="utf-8") as f:
        f.write(source)

    print("[PRECHECK] Verified R9 SHA256: PASS")
    print("[PRECHECK] R10 syntax: PASS")
    print("[RUN] Field-level persistence diagnosis")

    result = subprocess.run(
        [sys.executable,"-B",str(target)],
        cwd=ROOT
    )

    unchanged = (
        hashlib.sha256(
            original.read_bytes()
        ).hexdigest() == R9_SHA
    )

    print("\n===== U11I R10 RUNNER VERIFICATION =====")
    print("R9_UNCHANGED:",unchanged)
    print("R10_SHA256:",hashlib.sha256(
        target.read_bytes()
    ).hexdigest())
    print("BUSINESS_SOURCE_MODIFIED: NO")
    print("EXIT_CODE:",result.returncode)
    print("===== END REPORT =====")

    raise SystemExit(
        result.returncode if unchanged else 1
    )

except Exception as error:
    print("\n===== U11I R10 PRECHECK REPORT =====")
    print("STATUS: FAIL")
    print("ERROR_TYPE:",type(error).__name__)
    print("ERROR:",str(error))
    print("===== END REPORT =====")
    raise SystemExit(1)
