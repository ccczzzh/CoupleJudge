import hashlib
import json
import os
import shutil
import subprocess
import threading
import time

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd().resolve()

STAMP = (
    datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + uuid4().hex[:8]
)

RUN = ROOT / "Testing/Runs" / (
    "B4_UNIFIED_U12BC_" + STAMP
)

RUN.mkdir(parents=True, exist_ok=False)

WORKTREE = ROOT.parent / (
    "CoupleJudge-B4-candidate-" + STAMP
)

BRANCH = "candidate/b4-unified-" + STAMP

STAGE = ROOT / (
    "Development/Stage/"
    "B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"
)

SOURCE_RUN = ROOT / (
    "Testing/Runs/"
    "B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"
)

U12A = ROOT / (
    "Testing/Runs/"
    "B4_UNIFIED_U12A_20261127_160206_e02d5856"
)

OLD_MAIN = (
    "48831852e3b9c7e29384fa10092e366910ae5317"
)

CHECKPOINT = (
    "e8683e824d352e35c72aa5e4f2deb51b4ace0509"
)

REMOTE_MAIN = (
    "1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77"
)

CHECKPOINT_EXTRAS = [
    "frontend/scripts/build-weapp-isolated.cjs",
    "frontend/tests/test_build_environment.cjs",
    "frontend/tests/test_saved_random_display.cjs"
]

EXPECTED_CHECKPOINT_PATHS = set(
    CHECKPOINT_EXTRAS + [
        "frontend/config/index.ts",
        "frontend/src/pages/decision-recommendation/index.tsx"
    ]
)

EXPECTED_REMOTE_PATHS = {
    "README.en.md",
    "README.md",
    "TODOLIST.md",
    "archive/readme/README.en_2026-11-24_pre-G4H3E2.md",
    "archive/readme/README.md",
    "archive/readme/README_2026-11-24_pre-G4H3E2.md",
    "archive/todolist/README.md",
    "archive/todolist/TODOLIST_2026-11-25_pre-B4_9B6C.md",
    "archive/todolist/TODOLIST_2026-11-26_pre-C3_8_parser_fix.md",
    "docs/BTWN_V1_0_Daily_Handover_2026-11-25.md",
    "docs/BTWN_V1_0_Daily_Handover_2026-11-26.md",
    "docs/product/BTWN_iOS_Development_Plan.md",
    "docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md"
}

START = time.monotonic()
STOP = threading.Event()

stage = {"p":0,"message":"Starting"}
results = {}
exit_code = 1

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

def sha(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def git(*args,cwd=ROOT,timeout=30):
    p = subprocess.run(
        ["git",*args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout
    )

    need(
        p.returncode == 0,
        "Git command failed: "+args[0]
    )

    return p.stdout

def paths(output):
    return {
        value for value in output.split("\0")
        if value
    }

def clean(cwd):
    return not git(
        "status","--porcelain=v1",
        "--untracked-files=no",
        cwd=cwd
    ).strip()

def safe_rel(raw):
    rel = raw.replace("\\","/")
    p = Path(rel)

    need(
        not p.is_absolute()
        and ".." not in p.parts
        and ":" not in rel
        and bool(p.parts)
        and not any(
            part.lower() in (
                ".git","node_modules","dist",
                "__pycache__",
                "project.private.config.json"
            )
            or part.lower().startswith(".env")
            for part in p.parts
        ),
        "Unsafe candidate path"
    )

    return rel

def copy_verified(src,rel,digest):
    rel = safe_rel(rel)

    need(
        src.is_file() and sha(src) == digest,
        "Source integrity failure: "+rel
    )

    target = WORKTREE / rel

    need(
        target.resolve().is_relative_to(
            WORKTREE.resolve()
        ),
        "Unsafe destination: "+rel
    )

    target.parent.mkdir(
        parents=True,exist_ok=True
    )

    # Avoid unnecessary writes.
    if (
        not target.is_file()
        or sha(target) != digest
    ):
        shutil.copyfile(src,target)

    need(
        sha(target) == digest,
        "Destination verification failed: "+rel
    )

try:
    progress(5,"Checking approved inventory")

    inventory = json.loads(
        (U12A/"RESULTS.json").read_text(
            encoding="utf-8-sig"
        )
    )

    need(
        inventory.get(
            "U12A_INVENTORY_GATE"
        ) == "PASS"
        and inventory.get(
            "CURRENT_HEAD"
        ) == CHECKPOINT,
        "U12A evidence invalid"
    )

    need(
        git("rev-parse","HEAD").strip()
            == CHECKPOINT
        and git(
            "rev-parse","refs/heads/main"
        ).strip() == OLD_MAIN
        and clean(ROOT),
        "Original worktree state changed"
    )

    original_branch = git(
        "branch","--show-current"
    ).strip()

    need(
        original_branch ==
            "checkpoint/parser-runtime-20261127",
        "Unexpected current branch"
    )

    need(
        paths(git(
            "diff","--name-only","-z",
            OLD_MAIN,CHECKPOINT
        )) == EXPECTED_CHECKPOINT_PATHS,
        "Unexpected checkpoint source changes"
    )

    progress(15,"Checking origin repository")

    origin = git(
        "remote","get-url","origin"
    ).strip().lower().rstrip("/")

    need(
        origin in {
            "https://github.com/ccczzzh/couplejudge",
            "https://github.com/ccczzzh/couplejudge.git",
            "git@github.com:ccczzzh/couplejudge.git",
            "ssh://git@github.com/ccczzzh/couplejudge.git"
        },
        "Unexpected origin repository"
    )

    progress(25,"Fetching verified remote main")

    git(
        "fetch","--no-tags","origin",
        "refs/heads/main:refs/remotes/origin/main",
        timeout=120
    )

    fetched = git(
        "rev-parse","refs/remotes/origin/main"
    ).strip()

    results["FETCHED_REMOTE_MAIN"] = fetched

    need(
        fetched == REMOTE_MAIN,
        "Remote main changed; review required"
    )

    remote_paths = paths(git(
        "diff","--name-only","-z",
        OLD_MAIN,fetched
    ))

    need(
        remote_paths == EXPECTED_REMOTE_PATHS,
        "Unexpected remote main differences"
    )

    ahead = git(
        "rev-list","--left-right","--count",
        OLD_MAIN+"..."+fetched
    ).strip().split()

    need(
        ahead == ["0","9"],
        "Unexpected remote commit history"
    )

    results["REMOTE_DOCUMENT_CHANGES"] = (
        sorted(remote_paths)
    )

    results["REMOTE_AHEAD_BY"] = 9
    results["REMOTE_SOURCE_CHANGES"] = 0

    progress(35,"Preparing source manifest")

    manifest_path = (
        SOURCE_RUN/"SOURCE_INTEGRATED_SHA256.json"
    )

    if not manifest_path.is_file():
        manifest_path = (
            STAGE/"SOURCE_INTEGRATED_SHA256.json"
        )

    raw_manifest = json.loads(
        manifest_path.read_text(
            encoding="utf-8-sig"
        )
    )

    need(
        isinstance(raw_manifest,dict)
        and len(raw_manifest) == 139,
        "Invalid integration manifest"
    )

    source_manifest = {}

    for raw,digest in raw_manifest.items():
        rel = safe_rel(raw)

        need(
            rel.startswith(
                ("frontend/","backend/")
            )
            and isinstance(digest,str)
            and len(digest) == 64
            and all(
                c in "0123456789abcdef"
                for c in digest.lower()
            ),
            "Invalid source manifest entry"
        )

        source_manifest[rel] = digest.lower()

    need(
        len(source_manifest) == 139,
        "Duplicate manifest paths"
    )

    entries = {
        rel:(STAGE/rel,digest)
        for rel,digest in source_manifest.items()
    }

    for rel in CHECKPOINT_EXTRAS:
        p = ROOT/rel

        need(
            p.is_file() and rel not in entries,
            "Checkpoint extra missing or duplicated"
        )

        entries[rel] = (p,sha(p))

    nginx = ROOT / (
        "Development/Stage/"
        "B4_9B5_UNLINK_UI_R1_20261125_225009_f9078e24/"
        "deployment/nginx.conf"
    )

    nginx_target = (
        "deployment/candidate/b4/nginx.conf"
    )

    entries[nginx_target] = (
        nginx,
        "f17dae99ba7b69eca49a98a0a229cb0ff"
        "c8708efb6f4ce9700ab2a3578592d40"
    )

    need(
        len(entries) == 143
        and all(
            p.is_file() and sha(p) == digest
            for p,digest in entries.values()
        ),
        "Candidate source verification failed"
    )

    progress(45,"Creating separate candidate worktree")

    need(
        not WORKTREE.exists(),
        "Candidate worktree already exists"
    )

    git(
        "worktree","add","-b",BRANCH,
        str(WORKTREE),fetched,
        timeout=120
    )

    results["CANDIDATE_BRANCH_CREATED"] = True
    results["CANDIDATE_BRANCH"] = BRANCH
    results["CANDIDATE_WORKTREE"] = str(WORKTREE)
    results["CANDIDATE_BASE_COMMIT"] = fetched

    need(
        clean(WORKTREE)
        and git(
            "rev-parse","HEAD",cwd=WORKTREE
        ).strip() == fetched,
        "New worktree is not clean"
    )

    tracked_before = paths(git(
        "ls-files","-z",cwd=WORKTREE
    ))

    for i,(rel,(src,digest)) in enumerate(
        sorted(entries.items()),1
    ):
        copy_verified(src,rel,digest)

        if i % 10 == 0 or i == len(entries):
            progress(
                45+int(35*i/len(entries)),
                f"Integrating candidate files "
                f"{i}/{len(entries)}"
            )

    progress(85,"Verifying integrated file bytes")

    matched = sum(
        (WORKTREE/rel).is_file()
        and sha(WORKTREE/rel) == digest
        for rel,(_,digest) in entries.items()
    )

    results["CANDIDATE_FILES_EXPECTED"] = 143
    results["CANDIDATE_FILES_MATCHED"] = matched

    need(
        matched == 143,
        "Candidate bytes differ from source"
    )

    expected_additions = (
        set(entries)-tracked_before
    )

    actual_additions = paths(git(
        "ls-files","--others",
        "--exclude-standard","-z",
        cwd=WORKTREE
    ))

    updates = paths(git(
        "diff","--name-only","-z",
        "HEAD",cwd=WORKTREE
    ))

    staged = paths(git(
        "diff","--cached","--name-only",
        "-z",cwd=WORKTREE
    ))

    results["CANDIDATE_ADDITIONS"] = (
        sorted(actual_additions)
    )

    results["CANDIDATE_UPDATES"] = sorted(updates)
    results["CANDIDATE_ADDITION_COUNT"] = (
        len(actual_additions)
    )
    results["CANDIDATE_UPDATE_COUNT"] = len(updates)

    need(
        actual_additions == expected_additions
        and updates.issubset(set(entries))
        and not staged,
        "Unexpected candidate worktree changes"
    )

    progress(95,"Protecting original worktree and evidence")

    original_unchanged = (
        git("rev-parse","HEAD").strip()
            == CHECKPOINT
        and git(
            "rev-parse","refs/heads/main"
        ).strip() == OLD_MAIN
        and git(
            "branch","--show-current"
        ).strip() == original_branch
        and clean(ROOT)
    )

    results["ORIGINAL_WORKTREE_UNCHANGED"] = (
        original_unchanged
    )

    results["SOURCE_FILES_UNCHANGED"] = all(
        sha(src) == digest
        for src,digest in entries.values()
    )

    need(
        original_unchanged
        and results["SOURCE_FILES_UNCHANGED"],
        "Original source protection check failed"
    )

    candidate_manifest = {
        rel:digest
        for rel,(_,digest) in sorted(entries.items())
    }

    manifest_output = (
        RUN/"CANDIDATE_SHA256.json"
    )

    manifest_output.write_text(
        json.dumps(
            candidate_manifest,
            indent=2,sort_keys=True
        ),
        encoding="utf-8"
    )

    results["CANDIDATE_MANIFEST_SHA256"] = (
        sha(manifest_output)
    )

    results["INTEGRATED_SOURCE_FILES"] = 139
    results["CHECKPOINT_EXTRA_FILES"] = 3
    results["CANDIDATE_DEPLOYMENT_FILES"] = 1
    results["U12BC_GATE"] = "PASS"

    exit_code = 0

except Exception as error:
    results["ERROR_TYPE"] = type(error).__name__

    results["ERROR"] = (
        str(error)
        if isinstance(error,RuntimeError)
        else "Unexpected integration error"
    )

finally:
    STOP.set()

    results["GIT_STAGE_EXECUTED"] = "NO"
    results["GIT_COMMIT_OR_PUSH"] = "NO"
    results["MAIN_MERGED"] = "NO"
    results["DATABASE_ACCESSED"] = "NO"
    results["CONTAINERS_MODIFIED"] = "NO"
    results["PRODUCTION_DEPLOYMENT"] = "NO"
    results["RELEASE_GATE"] = "V1_NO_GO"

    results["STATUS"] = (
        "PASS" if exit_code == 0
        else "FAIL"
    )

    results["ELAPSED_SECONDS"] = round(
        time.monotonic()-START,2
    )

    results["EVIDENCE_PATH"] = str(RUN)
    results["EXIT_CODE"] = exit_code

    lines = [
        "===== B4 UNIFIED U12BC FINAL REPORT ====="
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

    progress(100,"Candidate integration finished")

    print("\n"+report)

raise SystemExit(exit_code)
