import hashlib
import subprocess
import sys
import tokenize

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()
PATCHES = ROOT / "Development/Patches"

R3_SHA = (
    "7eab16defc46aabda438399e02f189909"
    "efd190d0714c08eca53a840e6f5f5a2"
)

def replace(source, old, new):
    count = source.count(old)

    if count != 1:
        raise RuntimeError(
            "Unexpected anchor: "
            + repr(old[:100])
            + "; count=" + str(count)
        )

    return source.replace(old,new,1)

try:
    candidates = [
        p for p in PATCHES.glob(
            "b4_unified_u11i_r3_*.py"
        )
        if hashlib.sha256(
            p.read_bytes()
        ).hexdigest() == R3_SHA
    ]

    if not candidates:
        raise RuntimeError(
            "Verified R3 runner not found"
        )

    original = candidates[0]

    with tokenize.open(original) as f:
        source = f.read()

    source = replace(
        source,
        '"B4_UNIFIED_U11I_R3_"',
        '"B4_UNIFIED_U11I_R4_"'
    )

    source = replace(
        source,
        "===== B4 UNIFIED U11I R3 FINAL REPORT =====",
        "===== B4 UNIFIED U11I R4 FINAL REPORT ====="
    )

    source = replace(
        source,
        'results = {}',
        'results = {}\nlocal_titles = []'
    )

    source = replace(
        source,
        '            report["EXPECTED_CASE_INVENTORY"] = (',
        '''            trace = []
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

            report["EXPECTED_CASE_INVENTORY"] = ('''
    )

    source = replace(
        source,
        '    results.update(data)',
        '''    local_titles = data.pop(
        "LOCAL_ONLY_TITLES", []
    )
    results.update(data)'''
    )

    source = replace(
        source,
        '    print("\\n"+report)',
        '''    print("\\n"+report)

    print("\\n===== LOCAL ONLY: CASE TITLES =====")
    for item in local_titles:
        print(json.dumps(item,ensure_ascii=True))
    print("===== END LOCAL ONLY =====")'''
    )

    compile(
        source,
        "b4_unified_u11i_r4.py",
        "exec"
    )

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid4().hex[:8]
    )

    target = PATCHES / (
        "b4_unified_u11i_r4_" + stamp + ".py"
    )

    with target.open("x",encoding="utf-8") as f:
        f.write(source)

    print("[PRECHECK] R4 syntax: PASS")
    print("[RUN] Auditing actual decision timeline")

    result = subprocess.run(
        [sys.executable,"-B",str(target)],
        cwd=ROOT
    )

    unchanged = (
        hashlib.sha256(
            original.read_bytes()
        ).hexdigest() == R3_SHA
    )

    print("\n===== U11I R4 RUNNER VERIFICATION =====")
    print("R3_UNCHANGED:",unchanged)
    print("R4_SHA256:",hashlib.sha256(
        target.read_bytes()
    ).hexdigest())
    print("BUSINESS_SOURCE_MODIFIED: NO")
    print("EXIT_CODE:",result.returncode)
    print("===== END REPORT =====")

    raise SystemExit(
        result.returncode if unchanged else 1
    )

except Exception as error:
    print("\n===== U11I R4 PRECHECK REPORT =====")
    print("STATUS: FAIL")
    print("ERROR_TYPE:",type(error).__name__)
    print("ERROR:",str(error))
    print("===== END REPORT =====")
    raise SystemExit(1)
