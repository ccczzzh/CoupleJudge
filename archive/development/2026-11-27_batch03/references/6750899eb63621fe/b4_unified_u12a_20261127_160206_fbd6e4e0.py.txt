import hashlib
import json
import os
import subprocess
import threading
import time

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()

STAGE = ROOT / (
    "Development/Stage/"
    "B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"
)

SOURCE_RUN = ROOT / (
    "Testing/Runs/"
    "B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"
)

RUN = ROOT / "Testing/Runs" / (
    "B4_UNIFIED_U12A_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + uuid4().hex[:8]
)

RUN.mkdir(parents=True, exist_ok=False)

EXPECTED_HEAD = (
    "e8683e824d352e35c72aa5e4f2deb51b4ace0509"
)

REMOTE_MAIN_VERIFIED = (
    "1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77"
)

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

def git(*args,allowed=(0,),data=None):
    env = os.environ.copy()
    env["GIT_OPTIONAL_LOCKS"] = "0"

    p = subprocess.run(
        ["git",*args],
        cwd=ROOT,
        env=env,
        input=data,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30
    )

    need(
        p.returncode in allowed,
        "Git read-only command failed: "+args[0]
    )

    return p.stdout

def sha(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

try:
    progress(10,"Checking current Git identity")

    head = git("rev-parse","HEAD").strip()

    branch = git(
        "branch","--show-current"
    ).strip()

    local_main = git(
        "rev-parse","refs/heads/main"
    ).strip()

    origin_main = git(
        "rev-parse","refs/remotes/origin/main"
    ).strip()

    results["CURRENT_BRANCH"] = branch
    results["CURRENT_HEAD"] = head
    results["EXPECTED_CHECKPOINT_MATCH"] = (
        head == EXPECTED_HEAD
    )

    results["LOCAL_MAIN"] = local_main
    results["LOCAL_ORIGIN_MAIN"] = origin_main

    results["REMOTE_MAIN_PREVIOUSLY_VERIFIED"] = (
        REMOTE_MAIN_VERIFIED
    )

    results["REMOTE_TRACKING_REF_MATCH"] = (
        origin_main == REMOTE_MAIN_VERIFIED
    )

    progress(25,"Checking local worktree safety")

    tracked_status = git(
        "status",
        "--porcelain=v1",
        "--untracked-files=no"
    ).strip()

    results["TRACKED_WORKTREE_CLEAN"] = (
        not tracked_status
    )

    results["TRACKED_STATUS"] = (
        tracked_status.splitlines()
        if tracked_status else []
    )

    results["UNTRACKED_STATUS"] = [
        line for line in git(
            "status",
            "--porcelain=v1",
            "--untracked-files=normal"
        ).splitlines()
        if line.startswith("?? ")
    ]

    results["CHECKPOINT_CHANGED_PATHS"] = git(
        "diff",
        "--name-only",
        local_main,
        head
    ).splitlines()

    tracked_paths = {
        p for p in git(
            "ls-tree",
            "-r",
            "--name-only",
            "-z",
            "HEAD"
        ).split("\0")
        if p
    }

    progress(40,"Verifying 139 integration source files")

    manifest_path = (
        SOURCE_RUN/"SOURCE_INTEGRATED_SHA256.json"
    )

    if not manifest_path.is_file():
        manifest_path = (
            STAGE/"SOURCE_INTEGRATED_SHA256.json"
        )

    manifest = json.loads(
        manifest_path.read_text(
            encoding="utf-8-sig"
        )
    )

    need(
        isinstance(manifest,dict)
        and len(manifest) == 139,
        "Unexpected integration manifest"
    )

    identical = []
    updates = []
    additions = []
    collisions = []
    source_errors = []
    unsafe_paths = []

    for raw,digest in manifest.items():
        rel = raw.replace("\\","/")
        path = Path(rel)

        unsafe = (
            path.is_absolute()
            or ".." in path.parts
            or ":" in rel
            or not path.parts
            or path.parts[0] not in (
                "frontend","backend"
            )
            or any(
                part.lower() in (
                    ".git",
                    "node_modules",
                    "dist",
                    "__pycache__",
                    "project.private.config.json"
                )
                or part.lower().startswith(".env")
                for part in path.parts
            )
        )

        if unsafe:
            unsafe_paths.append(rel)
            continue

        src = STAGE/rel

        if (
            not src.is_file()
            or sha(src) != digest.lower()
        ):
            source_errors.append(rel)
            continue

        target = ROOT/rel

        if rel in tracked_paths:
            if (
                target.is_file()
                and sha(target) == digest.lower()
            ):
                identical.append(rel)
            else:
                updates.append(rel)
        else:
            additions.append(rel)

            if target.exists():
                collisions.append(rel)

    progress(65,"Checking candidate paths and collisions")

    ignored_additions = []

    if additions:
        ignored_additions = git(
            "check-ignore",
            "--stdin",
            allowed=(0,1),
            data="\n".join(additions)+"\n"
        ).splitlines()

    results["CANDIDATE_SOURCE_FILES"] = 139

    results["SOURCE_INTEGRITY_PASS"] = (
        not source_errors
        and not unsafe_paths
    )

    results["SOURCE_ERRORS"] = source_errors
    results["UNSAFE_CANDIDATE_PATHS"] = unsafe_paths

    results["IDENTICAL_FILES"] = len(identical)
    results["FILES_TO_UPDATE"] = len(updates)
    results["FILES_TO_ADD"] = len(additions)

    results["UPDATE_PATHS"] = sorted(updates)
    results["ADDITION_PATHS"] = sorted(additions)

    results["UNTRACKED_TARGET_COLLISIONS"] = (
        sorted(collisions)
    )

    results["IGNORED_CANDIDATE_ADDITIONS"] = (
        ignored_additions
    )

    progress(80,"Checking validated deployment asset")

    nginx = ROOT / (
        "Development/Stage/"
        "B4_9B5_UNLINK_UI_R1_20261125_225009_f9078e24/"
        "deployment/nginx.conf"
    )

    expected_nginx = (
        "f17dae99ba7b69eca49a98a0a229cb0ff"
        "c8708efb6f4ce9700ab2a3578592d40"
    )

    results["DEPLOYMENT_NGINX_VERIFIED"] = (
        nginx.is_file()
        and sha(nginx) == expected_nginx
    )

    results["DEPLOYMENT_TARGET_MAPPING"] = (
        "PENDING_REVIEW"
    )

    progress(95,"Preparing integration inventory")

    gate = (
        results["EXPECTED_CHECKPOINT_MATCH"]
        and results["TRACKED_WORKTREE_CLEAN"]
        and results["SOURCE_INTEGRITY_PASS"]
        and results["DEPLOYMENT_NGINX_VERIFIED"]
        and not collisions
        and not ignored_additions
        and len(identical)+len(updates)+len(additions)
            == 139
    )

    results["U12A_INVENTORY_GATE"] = (
        "PASS" if gate else "REVIEW_REQUIRED"
    )

    exit_code = 0 if gate else 1

except Exception as error:
    results["ERROR_TYPE"] = type(error).__name__

    results["ERROR"] = (
        str(error)
        if isinstance(error,RuntimeError)
        else "Unexpected inventory error"
    )

finally:
    STOP.set()

    results["BUSINESS_SOURCE_MODIFIED"] = "NO"
    results["GIT_BRANCH_CREATED"] = "NO"
    results["GIT_FETCH_EXECUTED"] = "NO"
    results["GIT_COMMIT_OR_PUSH"] = "NO"
    results["DATABASE_ACCESSED"] = "NO"
    results["CONTAINERS_MODIFIED"] = "NO"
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
        "===== B4 UNIFIED U12A FINAL REPORT ====="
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

    progress(100,"Integration inventory finished")
    print("\n"+report)

raise SystemExit(exit_code)
