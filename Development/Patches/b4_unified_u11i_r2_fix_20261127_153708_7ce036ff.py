import hashlib
import subprocess
import sys
import tokenize
import time

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()
PATCHES = ROOT / "Development/Patches"

START = time.monotonic()

RUN = ROOT / "Testing/Runs" / (
    "B4_UNIFIED_U11I_R2_FIX_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + uuid4().hex[:8]
)

RUN.mkdir(parents=True, exist_ok=False)

results = {}
exit_code = 1

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def progress(p, message):
    n = int(p * 30 / 100)
    bar = "#" * n + "-" * (30-n)
    print(
        f"[{bar}] {p}% | {message} | "
        f"{time.monotonic()-START:.1f}s",
        flush=True
    )

try:
    progress(10, "Locating previous U11I preparation script")

    candidates = []

    for path in PATCHES.glob(
        "b4_unified_u11i_prepare_*.py"
    ):
        with tokenize.open(path) as f:
            source = f.read()

        if (
            "ARTIFACT_CHECK" in source
            and "D2_SHA" in source
            and "DB_RUNTIME_GATE" in source
        ):
            candidates.append((path, source))

    need(
        candidates,
        "Original U11I preparation script not found"
    )

    versions = {
        hashlib.sha256(
            source.encode("utf-8")
        ).hexdigest()
        for _, source in candidates
    }

    need(
        len(versions) == 1,
        "Multiple different U11I preparation versions found"
    )

    original, source = candidates[0]

    original_hash = hashlib.sha256(
        original.read_bytes()
    ).hexdigest()

    progress(25, "Repairing ambiguous import anchor")

    old = r'''    source = replace(
        source,
        "import json\n",
        "import json\nimport hashlib\n"
        "import threading\n"
        "import urllib.request\n",
    )'''

    new = r'''    source = replace(
        source,
        "import json\nimport os\n",
        "import json\nimport hashlib\n"
        "import threading\n"
        "import urllib.request\n"
        "import os\n",
    )'''

    need(
        source.count(old) == 1,
        "Original import patch block not found uniquely"
    )

    source = source.replace(old, new, 1)

    progress(40, "Adding precise anchor diagnostics")

    old_helper = '''def replace(source, old, new):
    need(
        source.count(old) == 1,
        "Unexpected D2 patch anchor"
    )
    return source.replace(old,new,1)'''

    new_helper = '''def replace(source, old, new):
    count = source.count(old)

    if count != 1:
        raise RuntimeError(
            "Unexpected D2 patch anchor; "
            + "count=" + str(count)
            + "; anchor=" + repr(old[:100])
        )

    return source.replace(old,new,1)'''

    need(
        source.count(old_helper) == 1,
        "Original replacement helper not found uniquely"
    )

    source = source.replace(
        old_helper,
        new_helper,
        1
    )

    progress(55, "Assigning independent R2 evidence path")

    source = source.replace(
        '"B4_UNIFIED_U11I_"',
        '"B4_UNIFIED_U11I_R2_"'
    )

    source = source.replace(
        '"b4_unified_u11i_"+stamp+".py"',
        '"b4_unified_u11i_r2_"+stamp+".py"'
    )

    compile(
        source,
        "b4_unified_u11i_r2_prepare.py",
        "exec"
    )

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid4().hex[:8]
    )

    target = PATCHES / (
        "b4_unified_u11i_r2_prepare_"
        + stamp + ".py"
    )

    with target.open("x", encoding="utf-8") as f:
        f.write(source)

    results["IMPORT_ANCHOR_REPAIRED"] = True
    results["PRECISE_ERROR_DIAGNOSTICS"] = True
    results["R2_PREPARE_SYNTAX"] = "PASS"

    results["R2_PREPARE_SHA256"] = (
        hashlib.sha256(
            target.read_bytes()
        ).hexdigest()
    )

    progress(70, "Executing corrected U11I audit")

    completed = subprocess.run(
        [sys.executable, "-B", str(target)],
        cwd=ROOT
    )

    results["AUDIT_EXIT_CODE"] = completed.returncode

    results["ORIGINAL_U11I_UNCHANGED"] = (
        hashlib.sha256(
            original.read_bytes()
        ).hexdigest() == original_hash
    )

    exit_code = (
        0 if completed.returncode == 0
        and results["ORIGINAL_U11I_UNCHANGED"]
        else 1
    )

except Exception as error:
    results["ERROR_TYPE"] = type(error).__name__
    results["ERROR"] = str(error)

finally:
    results["BUSINESS_SOURCE_MODIFIED"] = "NO"
    results["GIT_COMMIT_OR_PUSH"] = "NO"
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
        "===== U11I R2 FIX FINAL REPORT ====="
    ]

    for key,value in results.items():
        lines.append(f"{key}: {value}")

    lines.append("===== END FINAL REPORT =====")

    report = "\n".join(lines)

    (RUN/"FINAL_REPORT.txt").write_text(
        report, encoding="utf-8"
    )

    progress(100, "Execution finished")

    print("\n"+report)

raise SystemExit(exit_code)
