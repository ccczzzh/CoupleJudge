import ast
import hashlib
import subprocess
import sys
import tokenize

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()
PATCHES = ROOT / "Development/Patches"

R10_SHA = (
    "1becb64f70fb37e4af5515ae585f98642"
    "3283e939c9e6e9435ee9bb65d8eef1c"
)

def need(ok,message):
    if not ok:
        raise RuntimeError(message)

MAIN = r'''
try:
    progress(10,"Checking completed decision")

    base = snapshot()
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
        "Unexpected completed-case baseline"
    )

    saved = matched[0]
    relation = active[0]
    new_key = relation["key"]
    new_case = saved["key"]

    def metadata(d):
        return {
            k:v for k,v in d.items()
            if k not in ("key","relation","marker")
        }

    results["COMPLETED_CASE_METADATA"] = metadata(saved)

    results["ACTIVE_RELATION_SUMMARY"] = {
        "decisions":relation["decisions"],
        "bank_records":relation["bank"],
        "member_count":len(relation["members"])
    }

    checks = {
        "CASE_BELONGS_TO_NEW_RELATION":
            saved["relation"] == new_key,

        "ONE_NEW_DECISION":
            relation["decisions"] == 1,

        "SAME_TWO_TEST_MEMBERS":
            len(set(relation["members"])) == 2
            and all(
                r["members"] == relation["members"]
                for r in historical
            ),

        "OUTCOME_COMPLETED":
            saved["status"] == "completed",

        "VALID_FINAL_CHOICE":
            saved["final_choice"] in (
                "option_a","option_b"
            ),

        "BOTH_PARTNERS_CONFIRMED":
            saved["confirmed_count"] == 2,

        "ONE_BANK_RECORD_FOR_CASE":
            saved["bank_count"] == 1,

        "ONE_BANK_RECORD_FOR_NEW_RELATION":
            relation["bank"] == 1,

        "TOTAL_BANK_RECORDS_TWO":
            sum(
                r["bank"]
                for r in base["relationships"]
            ) == 2,

        "INVITATION_ACCEPTED":
            saved["invitation"] == "accepted",

        "RECOMMENDATION_SAVED":
            saved["recommendation_saved"] is True,

        "POSITIVE_WARNING_CORRECT":
            saved["positive_reminder"] is True
            and saved["conflict_reminder"] is False,

        "BOTH_OPTIONS_FEASIBLE":
            saved["strategy"] == "both_feasible",

        "RULE_VERSION_CORRECT":
            saved["rule_version"] == "rules-v2.1-random"
    }

    results["COMPLETED_CASE_CHECKS"] = checks

    failed = [
        k for k,v in checks.items()
        if not v
    ]

    need(
        not failed,
        "Completed-case checks failed: "
        + ",".join(failed)
    )

    progress(30,"Checking earlier evidence")

    def read_report_row(path,prefix):
        rows = [
            json.loads(line[len(prefix):])
            for line in path.read_text(
                encoding="utf-8-sig"
            ).splitlines()
            if line.startswith(prefix)
        ]

        need(
            len(rows) == 1,
            "Missing expected evidence row"
        )

        return rows[0]

    r9 = read_report_row(
        ROOT / (
            "Testing/Runs/"
            "B4_UNIFIED_U11I_R9_"
            "20261127_155322_90187936/"
            "FINAL_REPORT.txt"
        ),
        "NEW_RECOMMENDATION_METADATA: "
    )

    # These fields should remain stable after outcome
    # confirmation. Digests from different runs have
    # different salts and are not compared here.

    stable_fields = [
        "invitation",
        "recommendation_saved",
        "rule_version",
        "constraint_count",
        "positive_reminder",
        "conflict_reminder",
        "warning_source",
        "strategy",
        "constraint_rows"
    ]

    differences = [
        k for k in stable_fields
        if saved.get(k) != r9.get(k)
    ]

    results["R9_STABLE_FIELD_DIFFERENCES"] = differences

    need(
        not differences,
        "Recommendation metadata mismatch: "
        + ",".join(differences)
    )

    old_cases = [
        metadata(d)
        for d in base["decisions"]
        if d["key"] != new_case
    ]

    r7 = read_report_row(
        ROOT / (
            "Testing/Runs/"
            "B4_UNIFIED_U11I_R7_"
            "20261127_154602_0e7a7964/"
            "FINAL_REPORT.txt"
        ),
        "HISTORICAL_CASE_METADATA: "
    )

    def canonical(rows):
        return sorted(
            json.dumps(
                r,sort_keys=True,ensure_ascii=True
            )
            for r in rows
        )

    results["HISTORICAL_METADATA_MATCH"] = (
        len(old_cases) == 4
        and canonical(old_cases) == canonical(r7)
    )

    need(
        results["HISTORICAL_METADATA_MATCH"],
        "Historical decision metadata changed"
    )

    results["NEW_BANK_RECORD_VERIFIED"] = True
    results["COMPLETED_OUTCOME_VERIFIED"] = True
    results["POSITIVE_RECOMMENDATION_VERIFIED"] = True

    progress(50,"Waiting for final safety exit")

    wait_for_user(
        "FINAL STEP: Android performs immediate "
        "safety exit from the current TEST relationship.\n"
        "Refresh iPhone relationship status.\n"
        "Verify BOTH devices are unlinked.\n"
        "Verify the old shared decision and Love Bank "
        "are no longer accessible.\n"
        "Do not rebind or create any new decision.\n"
        "Type DONE only after all checks are complete."
    )

    progress(75,"Checking post-exit persistence")

    final = snapshot()
    results["AFTER_SAFETY_EXIT"] = (
        public_snapshot(final)
    )

    before_cases = {
        d["key"]:d
        for d in base["decisions"]
    }

    after_cases = {
        d["key"]:d
        for d in final["decisions"]
    }

    case_differences = []

    for key,old in before_cases.items():
        now = after_cases.get(key)

        if now is None:
            case_differences.append(
                ["CASE_MISSING"]
            )
        else:
            changed = sorted(
                k for k in set(old)|set(now)
                if old.get(k) != now.get(k)
            )

            if changed:
                case_differences.append(changed)

    results["POST_EXIT_CASE_DIFFERENCES"] = (
        case_differences
    )

    results["ALL_DECISION_METADATA_UNCHANGED"] = (
        before_cases == after_cases
    )

    current = marker_rows(final)

    results["RECOMMENDATION_CONTENT_UNCHANGED"] = (
        len(current) == 1
        and current[0]["recommendation_digest"]
            == saved["recommendation_digest"]
    )

    results["RECOMMENDATION_REASON_UNCHANGED"] = (
        len(current) == 1
        and current[0]["reason_digest"]
            == saved["reason_digest"]
    )

    expected_relations = {
        r["key"]:dict(r)
        for r in base["relationships"]
    }

    expected_relations[new_key]["status"] = "unlinked"
    expected_relations[new_key]["method"] = "safety"

    actual_relations = {
        r["key"]:r
        for r in final["relationships"]
    }

    final_checks = {
        "ALL_THREE_RELATIONSHIPS_UNLINKED":
            len(final["relationships"]) == 3
            and all(
                r["status"] == "unlinked"
                for r in final["relationships"]
            ),

        "CURRENT_MEMBERSHIPS_CLEARED":
            final["memberships"] == 0,

        "RELATIONSHIP_TRANSITION_CORRECT":
            expected_relations == actual_relations,

        "ALL_FIVE_DECISIONS_RETAINED":
            len(final["decisions"]) == 5
            and before_cases.keys() == after_cases.keys(),

        "DECISION_METADATA_UNCHANGED":
            results["ALL_DECISION_METADATA_UNCHANGED"],

        "RECOMMENDATION_CONTENT_RETAINED":
            results["RECOMMENDATION_CONTENT_UNCHANGED"],

        "RECOMMENDATION_REASON_RETAINED":
            results["RECOMMENDATION_REASON_UNCHANGED"],

        "LOVE_BANK_RECORDS_RETAINED":
            sum(
                r["bank"]
                for r in final["relationships"]
            ) == 2,

        "NEW_DECISION_REMAINS_IN_OLD_RELATION":
            len(current) == 1
            and current[0]["relation"] == new_key
            and current[0]["bank_count"] == 1
    }

    results["FINAL_PERSISTENCE_CHECKS"] = final_checks

    failed = [
        k for k,v in final_checks.items()
        if not v
    ]

    need(
        not failed,
        "Post-exit checks failed: "
        + ",".join(failed)
    )

    progress(95,"Checking local service health")

    import urllib.request

    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({})
    )

    with opener.open(
        "http://127.0.0.1:7140/health",
        timeout=5
    ) as response:
        health = json.loads(response.read())
        results["LOCAL_HEALTH_HTTP"] = response.status

    need(
        results["LOCAL_HEALTH_HTTP"] == 200
        and health.get("release_ready") is False,
        "Unexpected local health state"
    )

    results["TWO_DEVICE_EXIT_UI_REPORTED_PASS"] = True
    results["CONTROLLED_PERSISTENCE_GATE"] = "PASS"

    exit_code = 0

except Exception as error:
    results["ERROR_TYPE"] = type(error).__name__
    results["ERROR"] = (
        str(error)
        if isinstance(error,RuntimeError)
        else "Unexpected diagnostic error"
    )

finally:
    STOP.set()

    results["SCRIPT_DATABASE_WRITES"] = "NO"
    results["BUSINESS_SOURCE_MODIFIED"] = "NO"
    results["CONTAINERS_MODIFIED"] = "NO"
    results["GIT_COMMIT_OR_PUSH"] = "NO"
    results["RAW_IDS_OR_TOKENS_EXPORTED"] = "NO"
    results["SIMULATOR_BUG001"] = "OPEN"
    results["G02_S2_P0"] = "OPEN"
    results["F5C2_READ_TIMING_RISK"] = "OPEN"
    results["RELEASE_GATE"] = "V1_NO_GO"

    results["STATUS"] = (
        "PASS" if exit_code == 0 else "FAIL"
    )

    results["ELAPSED_SECONDS"] = round(
        time.monotonic()-START,2
    )

    results["EVIDENCE_PATH"] = str(RUN)
    results["EXIT_CODE"] = exit_code

    lines = [
        "===== B4 UNIFIED U11I R11 FINAL REPORT ====="
    ]

    for k,v in results.items():
        lines.append(
            k+": "+json.dumps(v,ensure_ascii=True)
        )

    lines.append("===== END FINAL REPORT =====")

    report = "\n".join(lines)

    (RUN/"FINAL_REPORT.txt").write_text(
        report,encoding="utf-8"
    )

    (RUN/"RESULTS.json").write_text(
        json.dumps(
            results,ensure_ascii=True,indent=2
        ),
        encoding="utf-8"
    )

    progress(100,"Final audit finished")
    print("\n"+report)

raise SystemExit(exit_code)
'''

try:
    candidates = [
        p for p in PATCHES.glob(
            "b4_unified_u11i_r10_*.py"
        )
        if hashlib.sha256(
            p.read_bytes()
        ).hexdigest() == R10_SHA
    ]

    need(
        candidates,
        "Verified R10 runner not found"
    )

    original = candidates[0]

    with tokenize.open(original) as f:
        source = f.read()

    anchor = (
        'try:\n    progress(10,'
        '"Checking existing R7 decision")'
    )

    need(
        source.count(anchor) == 1,
        "R10 entry point not found uniquely"
    )

    # Reuse only the verified infrastructure.
    # Replace the entire old interactive workflow.

    prefix = source[:source.index(anchor)]

    need(
        prefix.count("B4_UNIFIED_U11I_R10_") == 1,
        "Unexpected evidence path definition"
    )

    prefix = prefix.replace(
        "B4_UNIFIED_U11I_R10_",
        "B4_UNIFIED_U11I_R11_",
        1
    )

    source = prefix + MAIN

    tree = ast.parse(source)

    probes = [
        ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node,ast.Assign)
        and any(
            isinstance(t,ast.Name)
            and t.id == "PROBE"
            for t in node.targets
        )
    ]

    need(
        len(probes) == 1,
        "Container probe missing"
    )

    need(
        "START TRANSACTION READ ONLY" in probes[0],
        "Read-only transaction guard missing"
    )

    compile(
        probes[0],
        "u11i_r11_probe.py","exec"
    )

    compile(
        source,
        "b4_unified_u11i_r11.py","exec"
    )

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid4().hex[:8]
    )

    target = PATCHES / (
        "b4_unified_u11i_r11_"+stamp+".py"
    )

    with target.open("x",encoding="utf-8") as f:
        f.write(source)

    print("[PRECHECK] Verified R10 SHA256: PASS")
    print("[PRECHECK] Runner syntax: PASS")
    print("[PRECHECK] Container probe syntax: PASS")
    print("[RUN] Completed-case final audit")

    result = subprocess.run(
        [sys.executable,"-B",str(target)],
        cwd=ROOT
    )

    unchanged = (
        hashlib.sha256(
            original.read_bytes()
        ).hexdigest() == R10_SHA
    )

    print("\n===== U11I R11 RUNNER VERIFICATION =====")
    print("R10_UNCHANGED:",unchanged)
    print("R11_SHA256:",hashlib.sha256(
        target.read_bytes()
    ).hexdigest())
    print("BUSINESS_SOURCE_MODIFIED: NO")
    print("EXIT_CODE:",result.returncode)
    print("===== END REPORT =====")

    raise SystemExit(
        result.returncode if unchanged else 1
    )

except Exception as error:
    print("\n===== U11I R11 PRECHECK REPORT =====")
    print("STATUS: FAIL")
    print("ERROR_TYPE:",type(error).__name__)
    print("ERROR:",str(error))
    print("===== END REPORT =====")
    raise SystemExit(1)
