import hashlib
import json
import os
import re
import subprocess
import threading
import time

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd().resolve()

PREVIOUS = ROOT / (
    "Testing/Runs/"
    "B4_UNIFIED_U12BC_20261127_160345_21bc8688"
)

WORKTREE = ROOT.parent / (
    "CoupleJudge-B4-candidate-20261127_160345_21bc8688"
)

BRANCH = "candidate/b4-unified-20261127_160345_21bc8688"

BASE = "1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77"

CHECKPOINT = (
    "e8683e824d352e35c72aa5e4f2deb51b4ace0509"
)

OLD_MAIN = (
    "48831852e3b9c7e29384fa10092e366910ae5317"
)

MANIFEST_SHA = (
    "0e62babf44373cda719c90c68f80cdf195"
    "aefdbaf93cc3d72da7551e95f2e774"
)

RUN = ROOT / "Testing/Runs" / (
    "B4_UNIFIED_U12D_R2_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + uuid4().hex[:8]
)

RUN.mkdir(parents=True, exist_ok=False)

START = time.monotonic()
STOP = threading.Event()
stage = {"p":0,"message":"Starting"}

results = {}
exit_code = 1
stage_attempted = False

def need(ok,message):
    if not ok:
        raise RuntimeError(message)

def progress(p,message):
    stage.update(p=p,message=message)

    n = int(p*30/100)
    bar = "#"*n + "-"*(30-n)

    print(
        f"[{bar}] {p}% | {message} | "
        f"{time.monotonic()-START:.1f}s",
        flush=True
    )

def heartbeat():
    while not STOP.wait(5):
        progress(stage["p"],stage["message"])

threading.Thread(
    target=heartbeat,daemon=True
).start()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def git(*args,cwd=WORKTREE,allowed=(0,)):
    env = os.environ.copy()
    env["GIT_OPTIONAL_LOCKS"] = "0"

    p = subprocess.run(
        ["git",*args],
        cwd=cwd,
        env=env,
        capture_output=True,
        timeout=60
    )

    need(
        p.returncode in allowed,
        "Git operation failed: "+args[0]
    )

    return p.stdout

def text(*args,cwd=WORKTREE):
    return git(
        *args,cwd=cwd
    ).decode("utf-8").strip()

def paths(data):
    return {
        item.decode("utf-8")
        for item in data.split(b"\0")
        if item
    }

def original_protected():
    return (
        text("rev-parse","HEAD",cwd=ROOT)
            == CHECKPOINT
        and text(
            "rev-parse","refs/heads/main",
            cwd=ROOT
        ) == OLD_MAIN
        and text(
            "branch","--show-current",
            cwd=ROOT
        ) == "checkpoint/parser-runtime-20261127"
        and not text(
            "status","--porcelain=v1",
            "--untracked-files=no",
            cwd=ROOT
        )
    )

# Heuristic scan only. Never print matched values.
patterns = {
    "PRIVATE_KEY":re.compile(
        rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?"
        rb"PRIVATE KEY-----"
    ),

    "GITHUB_TOKEN":re.compile(
        rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|"
        rb"github_pat_[A-Za-z0-9_]{30,})"
    ),

    "AWS_ACCESS_KEY":re.compile(
        rb"AKIA[0-9A-Z]{16}"
    ),

    "WECHAT_SECRET_LITERAL":re.compile(
        rb"(?i)(?:wechat_app_secret|appsecret)"
        rb"\s*[:=]\s*['\"]?"
        rb"[a-f0-9]{32}(?![a-f0-9])"
    ),

    "DATABASE_CREDENTIAL_URL":re.compile(
        rb"(?i)(?:mysql(?:\+pymysql)?|"
        rb"postgresql(?:\+psycopg2)?)://"
        rb"[^/\s:'\"{}<>]+:"
        rb"[^@\s'\"{}<>]+@"
    ),

    "CONFLICT_MARKER":re.compile(
        rb"(?m)^(?:<<<<<<<|>>>>>>>) "
    )
}

try:
    progress(5,"Checking candidate identity")

    need(
        WORKTREE.is_dir(),
        "Candidate worktree missing"
    )

    need(
        text("rev-parse","HEAD") == BASE
        and text(
            "branch","--show-current"
        ) == BRANCH,
        "Candidate branch or base changed"
    )

    need(
        original_protected(),
        "Original worktree changed"
    )

    manifest_path = (
        PREVIOUS/"CANDIDATE_SHA256.json"
    )

    need(
        digest(manifest_path.read_bytes())
            == MANIFEST_SHA,
        "Candidate manifest hash mismatch"
    )

    manifest = json.loads(
        manifest_path.read_text(
            encoding="utf-8-sig"
        )
    )

    previous = json.loads(
        (PREVIOUS/"RESULTS.json").read_text(
            encoding="utf-8-sig"
        )
    )

    expected_add = set(
        previous["CANDIDATE_ADDITIONS"]
    )

    expected_update = set(
        previous["CANDIDATE_UPDATES"]
    )

    expected_changes = (
        expected_add | expected_update
    )

    need(
        previous["U12BC_GATE"] == "PASS"
        and len(manifest) == 143
        and len(expected_add) == 38
        and len(expected_update) == 35
        and len(expected_changes) == 73
        and expected_changes.issubset(manifest),
        "Unexpected integration inventory"
    )

    results["EXPECTED_CHANGE_COUNT"] = 73

    progress(15,"Checking worktree changes")

    need(
        paths(git(
            "diff","--name-only","-z","HEAD"
        )) == expected_update,
        "Tracked update list changed"
    )

    need(
        paths(git(
            "ls-files","--others",
            "--exclude-standard","-z"
        )) == expected_add,
        "Untracked addition list changed"
    )

    need(
        not git(
            "diff","--cached","--name-only","-z"
        ),
        "Candidate index already contains changes"
    )

    progress(25,"Checking 143 source files")

    file_bytes = {}
    mismatches = []
    findings = []
    scanned_text = 0

    for i,(rel,expected) in enumerate(
        sorted(manifest.items()),1
    ):
        p = Path(rel)

        need(
            not p.is_absolute()
            and ".." not in p.parts
            and ":" not in rel
            and not any(
                part.lower() in (
                    ".git","node_modules","dist",
                    "__pycache__",
                    "project.private.config.json"
                )
                or part.lower().startswith(".env")
                for part in p.parts
            ),
            "Unsafe manifest path"
        )

        target = WORKTREE/rel

        need(
            target.resolve().is_relative_to(
                WORKTREE.resolve()
            )
            and not target.is_symlink(),
            "Unsafe candidate destination"
        )

        if not target.is_file():
            mismatches.append(rel)
            continue

        raw = target.read_bytes()

        if digest(raw) != expected:
            mismatches.append(rel)
            continue

        file_bytes[rel] = raw

        if b"\0" not in raw:
            scanned_text += 1

            for name,pattern in patterns.items():
                if pattern.search(raw):
                    findings.append({
                        "file":rel,
                        "rule":name
                    })

        if i % 20 == 0 or i == 143:
            progress(
                25+int(15*i/143),
                f"Source verification {i}/143"
            )

    results["WORKTREE_FILES_MATCHED"] = len(
        file_bytes
    )

    results["SOURCE_MISMATCHES"] = mismatches
    results["TEXT_FILES_SCANNED"] = scanned_text
    results["SENSITIVE_PATTERN_FINDINGS"] = findings

    need(
        len(file_bytes) == 143
        and not mismatches,
        "Candidate source drift detected"
    )

    need(
        not findings,
        "Sensitive pattern or conflict marker "
        "requires review before staging"
    )

    progress(45,"Checking runtime source coverage")

    tracked = paths(git("ls-files","-z"))

    runtime_extras = sorted(
        p for p in tracked | expected_add
        if p.startswith((
            "backend/app/",
            "frontend/src/"
        ))
        and p not in manifest
    )

    results["RUNTIME_SOURCE_EXTRAS"] = (
        runtime_extras
    )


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


    progress(50,"Checking Git file conversion rules")

    attrs = git(
        "check-attr","-z",
        "filter","working-tree-encoding",
        "--",*sorted(manifest)
    ).split(b"\0")

    if attrs and attrs[-1] == b"":
        attrs.pop()

    need(
        len(attrs) % 3 == 0,
        "Unexpected Git attribute output"
    )

    custom_conversion = []

    for i in range(0,len(attrs),3):
        rel,attribute,value = [
            item.decode("utf-8")
            for item in attrs[i:i+3]
        ]

        if value not in (
            "unspecified","unset"
        ):
            custom_conversion.append({
                "file":rel,
                "attribute":attribute
            })

    results["CUSTOM_GIT_CONVERSIONS"] = (
        custom_conversion
    )

    need(
        not custom_conversion,
        "Custom Git filters or encoding "
        "require review"
    )

    progress(55,"Staging exact approved paths")

    stage_attempted = True

    git(
        "add","--",
        *sorted(expected_changes)
    )

    progress(65,"Checking staged change inventory")

    actual = paths(git(
        "diff","--cached","--name-only","-z"
    ))

    added = paths(git(
        "diff","--cached","--name-only","-z",
        "--diff-filter=A"
    ))

    updated = paths(git(
        "diff","--cached","--name-only","-z",
        "--diff-filter=M"
    ))

    deleted = paths(git(
        "diff","--cached","--name-only","-z",
        "--diff-filter=D"
    ))

    results["STAGED_FILES"] = len(actual)
    results["STAGED_ADDITIONS"] = len(added)
    results["STAGED_UPDATES"] = len(updated)
    results["STAGED_DELETIONS"] = len(deleted)

    need(
        actual == expected_changes
        and added == expected_add
        and updated == expected_update
        and not deleted,
        "Staged inventory mismatch"
    )

    progress(70,"Comparing staged Git blobs")

    exact = []
    normalized = []
    blob_errors = []
    blob_manifest = {}

    for i,(rel,raw) in enumerate(
        sorted(file_bytes.items()),1
    ):
        blob = git(
            "cat-file","blob",":"+rel
        )

        blob_manifest[rel] = digest(blob)

        if blob == raw:
            exact.append(rel)

        elif (
            b"\0" not in raw
            and b"\0" not in blob
            and raw.replace(b"\r\n",b"\n")
                == blob.replace(b"\r\n",b"\n")
        ):
            normalized.append(rel)

        else:
            blob_errors.append(rel)

        if i % 20 == 0 or i == 143:
            progress(
                70+int(20*i/143),
                f"Git blob verification {i}/143"
            )

    results["GIT_BLOBS_EXACT"] = len(exact)
    results["GIT_BLOBS_EOL_ONLY"] = len(normalized)
    results["EOL_NORMALIZED_PATHS"] = normalized
    results["GIT_BLOB_MISMATCHES"] = blob_errors

    need(
        len(exact)+len(normalized) == 143
        and not blob_errors,
        "Git blob content differs from "
        "validated source"
    )

    progress(92,"Checking final staging state")

    whitespace = git(
        "diff","--cached","--check",
        allowed=(0,1,2)
    )

    results["GIT_DIFF_CHECK_OUTPUT_LINES"] = (
        len(whitespace.splitlines())
    )

    results["WHITESPACE_REVIEW_REQUIRED"] = (
        bool(whitespace.strip())
    )

    results["WHITESPACE_LOCATIONS"] = []

    for line in whitespace.decode(
        "utf-8",errors="replace"
    ).splitlines():
        match = re.match(
            r"^(.+?):(\d+):\s*(.*)$",
            line
        )

        if match:
            rel = match.group(1)

            if rel in manifest:
                results["WHITESPACE_LOCATIONS"].append({
                    "file":rel,
                    "line":int(match.group(2))
                })

    results["NO_UNSTAGED_TRACKED_CHANGES"] = (
        not git(
            "diff","--name-only","-z"
        )
    )

    results["NO_UNTRACKED_CANDIDATE_FILES"] = (
        not git(
            "ls-files","--others",
            "--exclude-standard","-z"
        )
    )

    results["CANDIDATE_BYTES_UNCHANGED"] = all(
        digest((WORKTREE/rel).read_bytes())
            == expected
        for rel,expected in manifest.items()
    )

    results["ORIGINAL_WORKTREE_UNCHANGED"] = (
        original_protected()
    )

    need(
        results["NO_UNSTAGED_TRACKED_CHANGES"]
        and results["NO_UNTRACKED_CANDIDATE_FILES"]
        and results["CANDIDATE_BYTES_UNCHANGED"]
        and results["ORIGINAL_WORKTREE_UNCHANGED"]
        and text("rev-parse","HEAD") == BASE,
        "Unexpected final worktree state"
    )

    output = RUN/"GIT_BLOB_SHA256.json"

    output.write_text(
        json.dumps(
            blob_manifest,
            indent=2,sort_keys=True
        ),
        encoding="utf-8"
    )

    results["GIT_BLOB_MANIFEST_SHA256"] = (
        digest(output.read_bytes())
    )

    results["U12D_CONTENT_GATE"] = "PASS"

    results["U12D_GATE"] = (
        "REVIEW_REQUIRED"
        if results["WHITESPACE_REVIEW_REQUIRED"]
        else "PASS"
    )

    exit_code = (
        0 if results["U12D_GATE"] == "PASS"
        else 1
    )

except Exception as error:
    results["ERROR_TYPE"] = type(error).__name__

    results["ERROR"] = (
        str(error)
        if isinstance(error,RuntimeError)
        else "Unexpected Git audit error"
    )

finally:
    STOP.set()

    results["GIT_STAGE_ATTEMPTED"] = stage_attempted
    results["GIT_COMMIT_OR_PUSH"] = "NO"
    results["MAIN_MERGED"] = "NO"
    results["DATABASE_ACCESSED"] = "NO"
    results["CONTAINERS_MODIFIED"] = "NO"
    results["PRODUCTION_DEPLOYMENT"] = "NO"
    results["RELEASE_GATE"] = "V1_NO_GO"

    results["STATUS"] = (
        "PASS" if exit_code == 0
        else "REVIEW_REQUIRED"
    )

    results["ELAPSED_SECONDS"] = round(
        time.monotonic()-START,2
    )

    results["EVIDENCE_PATH"] = str(RUN)
    results["EXIT_CODE"] = exit_code

    lines = [
        "===== B4 UNIFIED U12D R2 FINAL REPORT ====="
    ]

    for k,v in results.items():
        lines.append(
            k+": "+json.dumps(
                v,ensure_ascii=True
            )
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

    progress(100,"Git content audit finished")
    print("\n"+report)

raise SystemExit(exit_code)
