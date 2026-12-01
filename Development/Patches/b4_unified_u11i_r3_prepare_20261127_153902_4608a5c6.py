import hashlib
import subprocess
import sys
import tokenize

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()
PATCHES = ROOT / "Development/Patches"

R2_SHA = (
    "57cb6bbaedadef7e25d5e2d78e13d7abd"
    "581e9db132d063e00676a48488e33fc"
)

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def replace(source, old, new):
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
            "b4_unified_u11i_r2_*.py"
        )
        if hashlib.sha256(
            p.read_bytes()
        ).hexdigest() == R2_SHA
    ]

    need(
        candidates,
        "Verified R2 runner not found"
    )

    original = candidates[0]

    with tokenize.open(original) as f:
        source = f.read()

    source = replace(
        source,
        '"B4_UNIFIED_U11I_R2_"',
        '"B4_UNIFIED_U11I_R3_"'
    )

    source = replace(
        source,
        "===== B4 UNIFIED U11I FINAL REPORT =====",
        "===== B4 UNIFIED U11I R3 FINAL REPORT ====="
    )

    source = replace(
        source,
        "            summaries.sort(",
        '''            import ast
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
                "INITIAL_STRUCTURED":"\\u5468\\u672b\\u5403\\u4ec0\\u4e48",
                "INITIAL_QUICK":"\\u5468\\u672b\\u53bb\\u54ea\\u91cc\\u73a9",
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

            summaries.sort('''
    )

    source = replace(
        source,
        '''            report["NEW_RELATION_BANK_EMPTY"] = (
                len(summaries) == 2
                and summaries[1]["decisions"] == 1
                and summaries[1]["bank_records"] == 0
            )''',
        '''            report["NEW_RELATION_BANK_EMPTY"] = (
                report["NEW_RELATION_BANK_EMPTY_INDEPENDENT"]
            )'''
    )

    source = replace(
        source,
        '''        "NEW_RELATION_BANK_EMPTY"
    ]''',
        '''        "NEW_RELATION_BANK_EMPTY",
        "MEMBERSHIP_CLEARED",
        "BOTH_UNLINK_METHODS_VERIFIED",
        "UNLINK_TIMESTAMPS_PRESENT",
        "EXPECTED_CASES_COMPLETE"
    ]'''
    )

    compile(
        source,
        "b4_unified_u11i_r3.py",
        "exec"
    )

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid4().hex[:8]
    )

    target = PATCHES / (
        "b4_unified_u11i_r3_" + stamp + ".py"
    )

    with target.open("x",encoding="utf-8") as f:
        f.write(source)

    print("[PRECHECK] R3 syntax: PASS")
    print("[RUN] Auditing exact test-case coverage")

    result = subprocess.run(
        [sys.executable,"-B",str(target)],
        cwd=ROOT
    )

    unchanged = (
        hashlib.sha256(
            original.read_bytes()
        ).hexdigest() == R2_SHA
    )

    print("\n===== U11I R3 RUNNER VERIFICATION =====")
    print("R2_UNCHANGED:",unchanged)
    print("R3_SHA256:",hashlib.sha256(
        target.read_bytes()
    ).hexdigest())
    print("BUSINESS_SOURCE_MODIFIED: NO")
    print("EXIT_CODE:",result.returncode)
    print("===== END REPORT =====")

    raise SystemExit(
        result.returncode if unchanged else 1
    )

except Exception as error:
    print("\n===== U11I R3 PRECHECK REPORT =====")
    print("STATUS: FAIL")
    print("ERROR_TYPE:",type(error).__name__)
    print("ERROR:",str(error))
    print("===== END REPORT =====")
    raise SystemExit(1)
