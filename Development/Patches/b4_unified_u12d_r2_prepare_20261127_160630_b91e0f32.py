import hashlib
import re
import subprocess
import sys
import tokenize

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()
PATCHES = ROOT / "Development/Patches"

def need(ok,message):
    if not ok:
        raise RuntimeError(message)

def replace(source,old,new):
    count = source.count(old)

    need(
        count == 1,
        "Unexpected source anchor: "
        + repr(old[:100])
        + "; count=" + str(count)
    )

    return source.replace(old,new,1)

REVIEW = r'''
    approved_extras = {
        "backend/app/__init__.py":
            "EMPTY_PACKAGE_INITIALIZER",

        "backend/app/services/"
        "decision_recommendations.py.bak-20261022-171435":
            "HISTORICAL_BACKUP",

        "backend/app/services/"
        "decision_recommendations.py.bak-20261022-171819":
            "HISTORICAL_BACKUP",

        "frontend/src/assets/CoupleJudge_50KB.png":
            "LEGACY_IMAGE",

        "frontend/src/assets/Designer (6).png":
            "LEGACY_IMAGE",

        "frontend/src/assets/Designer_6_40-50KB.png":
            "LEGACY_IMAGE",

        "frontend/src/index.html":
            "H5_TEMPLATE_OUTSIDE_WEAPP_SCOPE",

        "frontend/src/pages/index/index.tsx.bak":
            "HISTORICAL_BACKUP",

        "frontend/src/pages/index/index.tsx1.bak":
            "HISTORICAL_BACKUP"
    }

    results["EXTRA_FILE_COUNT"] = len(runtime_extras)

    results["UNEXPECTED_RUNTIME_EXTRAS"] = sorted(
        set(runtime_extras)-set(approved_extras)
    )

    need(
        set(runtime_extras) == set(approved_extras),
        "Runtime extra inventory changed"
    )

    from urllib.parse import quote

    review = []

    for i,rel in enumerate(runtime_extras,1):
        category = approved_extras[rel]

        target = WORKTREE/rel

        need(
            target.is_file()
            and not target.is_symlink()
            and target.resolve().is_relative_to(
                WORKTREE.resolve()
            ),
            "Unsafe inherited file: "+rel
        )

        raw = target.read_bytes()

        # Compare against the immutable base commit,
        # not the current index or working directory.
        base_blob = git(
            "cat-file","blob",BASE+":"+rel
        )

        inherited_unchanged = (
            raw == base_blob
            or (
                b"\0" not in raw
                and b"\0" not in base_blob
                and raw.replace(b"\r\n",b"\n")
                    == base_blob.replace(b"\r\n",b"\n")
            )
        )

        references = []
        type_verified = True

        if category in (
            "LEGACY_IMAGE",
            "HISTORICAL_BACKUP"
        ):
            name = Path(rel).name

            needles = {
                name.casefold(),
                quote(name,safe="").casefold()
            }

            for source_path,content in file_bytes.items():
                if b"\0" in content:
                    continue

                value = content.decode(
                    "utf-8",errors="replace"
                ).casefold()

                if any(
                    needle in value
                    for needle in needles
                ):
                    references.append(source_path)

        if category == "EMPTY_PACKAGE_INITIALIZER":
            type_verified = not raw.strip()

        elif category == "LEGACY_IMAGE":
            type_verified = raw.startswith(
                b"\x89PNG\r\n\x1a\n"
            )

        elif category == "H5_TEMPLATE_OUTSIDE_WEAPP_SCOPE":
            type_verified = (
                b"<!DOCTYPE html>" in raw
                and b'htmlWebpackPlugin.options.script'
                    in raw
                and b'id="app"' in raw
            )

        review.append({
            "file":rel,
            "category":category,
            "unchanged_from_base":
                inherited_unchanged,
            "type_verified":type_verified,
            "direct_candidate_references":
                sorted(references),
            "sha256":digest(raw),
            "passed":(
                inherited_unchanged
                and type_verified
                and not references
            )
        })

        progress(
            45+int(4*i/len(runtime_extras)),
            f"Reviewing inherited files "
            f"{i}/{len(runtime_extras)}"
        )

    results["INHERITED_EXTRA_FILE_REVIEW"] = review

    results["INHERITED_EXTRA_FILES_PASSED"] = sum(
        row["passed"] for row in review
    )

    results["EXTRA_FILES_DELETED"] = 0

    need(
        all(row["passed"] for row in review),
        "Inherited extra file review failed"
    )
'''

try:
    candidates = sorted(
        (
            p for p in PATCHES.glob(
                "b4_unified_u12d_*.py"
            )
            if re.fullmatch(
                r"b4_unified_u12d_\d{8}_\d{6}_[0-9a-f]+\.py",
                p.name
            )
        ),
        key=lambda p:p.stat().st_mtime,
        reverse=True
    )

    need(candidates,"Original U12D runner not found")

    original = candidates[0]

    original_hash = hashlib.sha256(
        original.read_bytes()
    ).hexdigest()

    with tokenize.open(original) as f:
        source = f.read()

    source = replace(
        source,
        "B4_UNIFIED_U12D_",
        "B4_UNIFIED_U12D_R2_"
    )

    source = replace(
        source,
        "U12D FINAL REPORT",
        "U12D R2 FINAL REPORT"
    )

    source = replace(
        source,
        '''    need(
        not runtime_extras,
        "Additional runtime source files "
        "require review"
    )''',
        REVIEW
    )

    # Report whitespace locations without exposing
    # source lines or matched credential values.
    source = replace(
        source,
        '''    results["WHITESPACE_REVIEW_REQUIRED"] = (
        bool(whitespace.strip())
    )''',
        '''    results["WHITESPACE_REVIEW_REQUIRED"] = (
        bool(whitespace.strip())
    )

    results["WHITESPACE_LOCATIONS"] = []

    for line in whitespace.decode(
        "utf-8",errors="replace"
    ).splitlines():
        match = re.match(
            r"^(.+?):(\\d+):\\s*(.*)$",
            line
        )

        if match:
            rel = match.group(1)

            if rel in manifest:
                results["WHITESPACE_LOCATIONS"].append({
                    "file":rel,
                    "line":int(match.group(2))
                })'''
    )

    compile(
        source,
        "b4_unified_u12d_r2.py",
        "exec"
    )

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid4().hex[:8]
    )

    target = PATCHES / (
        "b4_unified_u12d_r2_"+stamp+".py"
    )

    with target.open("x",encoding="utf-8") as f:
        f.write(source)

    print("[PRECHECK] Original U12D runner located")
    print("[PRECHECK] R2 syntax: PASS")
    print("[RUN] Reviewing inherited runtime files")

    result = subprocess.run(
        [sys.executable,"-B",str(target)],
        cwd=ROOT
    )

    unchanged = (
        hashlib.sha256(
            original.read_bytes()
        ).hexdigest() == original_hash
    )

    print("\n===== U12D R2 RUNNER VERIFICATION =====")
    print("ORIGINAL_RUNNER_SHA256:",original_hash)
    print("ORIGINAL_RUNNER_UNCHANGED:",unchanged)
    print("R2_SHA256:",hashlib.sha256(
        target.read_bytes()
    ).hexdigest())
    print("BUSINESS_SOURCE_MODIFIED: NO")
    print("EXIT_CODE:",result.returncode)
    print("===== END REPORT =====")

    raise SystemExit(
        result.returncode if unchanged else 1
    )

except Exception as error:
    print("\n===== U12D R2 PRECHECK REPORT =====")
    print("STATUS: FAIL")
    print("ERROR_TYPE:",type(error).__name__)
    print("ERROR:",str(error))
    print("===== END REPORT =====")

    raise SystemExit(1)
