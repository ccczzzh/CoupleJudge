import hashlib
import subprocess
import sys
import tokenize

from pathlib import Path
from datetime import datetime
from uuid import uuid4

root = Path.cwd()
patches = root / "Development/Patches"

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def replace(source, old, new):
    need(
        source.count(old) == 1,
        "Unexpected D2 patch anchor"
    )
    return source.replace(old, new, 1)

try:
    candidates = []

    for path in patches.glob("u10_bug001_d2_*.py"):
        with tokenize.open(path) as f:
            source = f.read()

        if (
            'report["TOTAL_DECISIONS"]' in source
            and 'report["RECENT_CASES"]' in source
            and 'PROBE = r"""' in source
        ):
            candidates.append((path, source))

    need(
        len(candidates) == 1,
        "Expected exactly one D2 diagnostic runner"
    )

    original, source = candidates[0]

    original_hash = hashlib.sha256(
        original.read_bytes()
    ).hexdigest()

    source = replace(
        source,
        '"U10_BUG001_D2_"',
        '"U10_BUG001_D3A_"'
    )

    source = replace(
        source,
        "===== U10 BUG001 D2 FINAL REPORT =====",
        "===== U10 BUG001 D3A FINAL REPORT ====="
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
        '''    title = input(
        "Enter initiating user's 8-character account prefix: "
    ).strip().lower()

    need(
        len(title) == 8
        and all(c in "0123456789abcdef" for c in title),
        "Invalid account prefix"
    )'''
    )

    source = replace(
        source,
        '''            report["EXACT_TITLE_MATCHES_IN_RECENT"] = (
                sum(row.title == title for row in rows)
                if title else "NOT_REQUESTED"
            )''',
        '''            report["ACCOUNT_PREFIX_CHECK_REQUESTED"] = True'''
    )

    source = replace(
        source,
        '''                    "TITLE_MATCH": (
                        row.title == title
                        if title else None
                    ),''',
        '''                    "INITIATING_USER_MATCHES_PARTNER_A":
                        str(a).lower().startswith(title),
                    "INITIATING_USER_MATCHES_PARTNER_B":
                        str(b).lower().startswith(title),
                    "INITIATING_USER_IS_DB_CREATOR":
                        str(row.created_by).lower().startswith(title),'''
    )

    compile(source, "u10_bug001_d3a.py", "exec")

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid4().hex[:8]
    )

    target = patches / (
        "u10_bug001_d3a_" + stamp + ".py"
    )

    with target.open("x", encoding="utf-8") as f:
        f.write(source)

    print("[PRECHECK] D3A syntax: PASS")
    print("[RUN] Checking actual initiating user identity")

    result = subprocess.run(
        [sys.executable, "-B", str(target)],
        cwd=root
    )

    unchanged = (
        hashlib.sha256(
            original.read_bytes()
        ).hexdigest() == original_hash
    )

    print("\n===== D3A PATCH VERIFICATION =====")
    print("D2_UNCHANGED:", unchanged)
    print("D3A_SYNTAX: PASS")
    print("ACCOUNT_PREFIX_EXPORTED: NO")
    print("BUSINESS_SOURCE_MODIFIED: NO")
    print("EXIT_CODE:", result.returncode)
    print("===== END REPORT =====")

    raise SystemExit(
        result.returncode if unchanged else 1
    )

except Exception as error:
    print("\n===== D3A PRECHECK REPORT =====")
    print("STATUS: FAIL")
    print("ERROR_TYPE:", type(error).__name__)
    print("ERROR:", str(error))
    print("===== END REPORT =====")
    raise SystemExit(1)
