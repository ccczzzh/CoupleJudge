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

R8_SHA = (
    "fb61ac29a47fa974829e11178427747cc"
    "941b2e6ce633975ebad82e2c8cb2936"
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
            "b4_unified_u11i_r8_*.py"
        )
        if hashlib.sha256(
            p.read_bytes()
        ).hexdigest() == R8_SHA
    ]

    need(candidates,"Verified R8 runner not found")

    original = candidates[0]

    with tokenize.open(original) as f:
        source = f.read()

    source = replace(
        source,
        "B4_UNIFIED_U11I_R8_",
        "B4_UNIFIED_U11I_R9_"
    )

    source = replace(
        source,
        "U11I R8 FINAL REPORT",
        "U11I R9 FINAL REPORT"
    )

    # Correct the warning field for the current case.
    # Keep legacy historical metadata comparable with R7.
    source = replace(
        source,
        '''                text = (
                    d.recommendation_reason or ""
                )''',
        r'''                recommendation_text = (
                    d.recommendation or ""
                )

                positive_warning = (
                    "\u6309\u76ee\u524d\u586b\u5199\u7684\u4fe1\u606f"
                    in recommendation_text
                )

                conflict_warning = (
                    "\u672a\u6ee1\u8db3\u7684\u6761\u4ef6"
                    in recommendation_text
                )

                report.setdefault(
                    "warning_audit",[]
                ).append({
                    "marker":d.title == marker,
                    "rule_version":
                        d.recommendation_rule_version,
                    "strategy":
                        d.recommendation_strategy,
                    "positive_reminder":positive_warning,
                    "conflict_reminder":conflict_warning
                })

                text = (
                    recommendation_text
                    if d.title == marker
                    else (d.recommendation_reason or "")
                )'''
    )

    # Add precise numeric evidence for the current
    # synthetic case only.
    source = replace(
        source,
        '''                    "bank_count":sum(
                        r.case_id == d.case_id
                        for r in bank
                    )
                })''',
        '''                    "bank_count":sum(
                        r.case_id == d.case_id
                        for r in bank
                    ),
                    **({
                        "warning_source":
                            "recommendation",
                        "strategy":
                            d.recommendation_strategy,
                        "recommendation_digest":
                            key(d.recommendation or ""),
                        "reason_digest":
                            key(d.recommendation_reason or ""),
                        "constraint_rows":[
                            {
                                "side":r.side,
                                "currency":r.currency,
                                "budget_max_minor":
                                    r.budget_max_minor,
                                "option_cost_minor":
                                    r.option_cost_minor,
                                "available_minutes":
                                    r.available_minutes,
                                "option_minutes":
                                    r.option_minutes,
                                "required_features":
                                    sorted(r.required_features or []),
                                "offered_features":
                                    sorted(r.offered_features or [])
                            }
                            for r in sorted(
                                constraints,
                                key=lambda x:x.side
                            )
                            if r.case_id == d.case_id
                        ]
                    } if d.title == marker else {})
                })'''
    )

    source = replace(
        source,
        '    results["RESUMED_FROM_R7"] = True',
        '''    results["RESUMED_FROM_R7"] = True
    results["WARNING_FIELD_CORRECTED"] = True
    results["HISTORICAL_WARNING_CHECK"] = (
        base.get("warning_audit",[])
    )
    results["HISTORICAL_LEGACY_FLAGS_RETAINED_ONLY_FOR_COMPARISON"] = True'''
    )

    source = replace(
        source,
        '''    results["NEW_RECOMMENDATION_METADATA"] = (
        metadata(saved)
    )''',
        '''    results["NEW_RECOMMENDATION_METADATA"] = (
        metadata(saved)
    )

    expected_conditions = sorted([
        ("GBP",5000,2000,180,120),
        ("GBP",5000,1000,180,60)
    ])

    actual_conditions = [
        (
            row["currency"],
            row["budget_max_minor"],
            row["option_cost_minor"],
            row["available_minutes"],
            row["option_minutes"]
        )
        for row in saved["constraint_rows"]
    ]

    results["NUMERIC_INPUTS_MATCH"] = (
        len(actual_conditions) == 2
        and all(
            all(value is not None for value in row)
            for row in actual_conditions
        )
        and sorted(actual_conditions)
            == expected_conditions
    )

    results["NO_EXTRA_REQUIRED_FEATURES"] = all(
        not row["required_features"]
        for row in saved["constraint_rows"]
    )

    results["BOTH_OPTIONS_FEASIBLE"] = (
        saved["strategy"] == "both_feasible"
    )

    need(
        results["NUMERIC_INPUTS_MATCH"],
        "Saved numeric conditions differ from test plan"
    )

    need(
        results["NO_EXTRA_REQUIRED_FEATURES"],
        "Unexpected additional required features"
    )

    need(
        results["BOTH_OPTIONS_FEASIBLE"],
        "Saved feasibility strategy is not both_feasible"
    )'''
    )

    # Validate both the outer runner and the Python
    # probe executed inside the owned API container.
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
        "Container probe not found uniquely"
    )

    compile(
        probes[0],
        "u11i_r9_container_probe.py",
        "exec"
    )

    compile(
        source,
        "b4_unified_u11i_r9.py",
        "exec"
    )

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid4().hex[:8]
    )

    target = PATCHES / (
        "b4_unified_u11i_r9_"+stamp+".py"
    )

    with target.open("x",encoding="utf-8") as f:
        f.write(source)

    print("[PRECHECK] Verified R8 SHA256: PASS")
    print("[PRECHECK] Outer runner syntax: PASS")
    print("[PRECHECK] Container probe syntax: PASS")
    print("[RUN] Checking actual saved warning")

    result = subprocess.run(
        [sys.executable,"-B",str(target)],
        cwd=ROOT
    )

    unchanged = (
        hashlib.sha256(
            original.read_bytes()
        ).hexdigest() == R8_SHA
    )

    print("\n===== U11I R9 RUNNER VERIFICATION =====")
    print("R8_UNCHANGED:",unchanged)
    print("WARNING_SOURCE: recommendation")
    print("R9_SHA256:",hashlib.sha256(
        target.read_bytes()
    ).hexdigest())
    print("BUSINESS_SOURCE_MODIFIED: NO")
    print("EXIT_CODE:",result.returncode)
    print("===== END REPORT =====")

    raise SystemExit(
        result.returncode if unchanged else 1
    )

except Exception as error:
    print("\n===== U11I R9 PRECHECK REPORT =====")
    print("STATUS: FAIL")
    print("ERROR_TYPE:",type(error).__name__)
    print("ERROR:",str(error))
    print("===== END REPORT =====")
    raise SystemExit(1)
