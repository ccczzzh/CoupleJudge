import hashlib
import json
import os
import subprocess
import threading
import time

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd().resolve()

WORKTREE = ROOT.parent / (
    "CoupleJudge-B4-candidate-20261127_160345_21bc8688"
)

BRANCH = "candidate/b4-unified-20261127_160345_21bc8688"
REF = "refs/heads/" + BRANCH

BASE = "1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77"
COMMIT = "2629a28217bb3ff14bc64809ac3908a7afe1f718"
TREE = "ad2f9fe61d89509f634a4db9a0be6246c216bf34"

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"
OLD_MAIN = "48831852e3b9c7e29384fa10092e366910ae5317"

INDEX_SHA = (
    "7653c3dd98629d6cbb2878b9d83f235a"
    "78ff5f91f9e472fdb1f9380df7980f73"
)

RUNS = ROOT / "Testing/Runs"

BC = RUNS / "B4_UNIFIED_U12BC_20261127_160345_21bc8688"
DE = RUNS / "B4_UNIFIED_U12DE_20261127_160844_c7e13523"
F1 = RUNS / "B4_UNIFIED_U12F_20261127_161043_921c53ea"

RUN = RUNS / (
    "B4_UNIFIED_U12F_R2_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + uuid4().hex[:8]
)

RUN.mkdir(parents=True,exist_ok=False)

START = time.monotonic()
STOP = threading.Event()
stage = {"p":0,"message":"Starting"}

results = {
    "AUTHORIZATION":"PREVIOUSLY_USER_CONFIRMED",
    "EXISTING_COMMIT_REUSED":True,
    "NEW_COMMIT_CREATED":False,
    "PUSH_ATTEMPTED":False,
    "REMOTE_CANDIDATE_VERIFIED":False
}

exit_code = 1

def need(ok,message):
    if not ok:
        raise RuntimeError(message)

def progress(p,message):
    stage.update(p=p,message=message)
    n = int(p*30/100)

    print(
        f"[{'#'*n}{'-'*(30-n)}] "
        f"{p}% | {message} | "
        f"{time.monotonic()-START:.1f}s",
        flush=True
    )

def heartbeat():
    while not STOP.wait(5):
        progress(stage["p"],stage["message"])

threading.Thread(
    target=heartbeat,daemon=True
).start()

def git(*args,cwd=WORKTREE,timeout=60):
    env = os.environ.copy()

    env["GIT_OPTIONAL_LOCKS"] = "0"
    env["GIT_TERMINAL_PROMPT"] = "0"

    p = subprocess.run(
        ["git","-c","color.ui=false",*args],
        cwd=cwd,
        env=env,
        capture_output=True,
        timeout=timeout
    )

    need(
        p.returncode == 0,
        "Git command failed: "
        + args[0]
        + "; exit="
        + str(p.returncode)
    )

    return p.stdout

def txt(*args,cwd=WORKTREE,timeout=60):
    return git(
        *args,cwd=cwd,timeout=timeout
    ).decode("utf-8").strip()

def paths(data):
    return {
        x.decode("utf-8")
        for x in data.split(b"\0")
        if x
    }

def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def sha(data):
    return hashlib.sha256(data).hexdigest()

def remote_refs():
    output = txt(
        "ls-remote","--refs","origin",
        "refs/heads/main",REF,
        timeout=120
    )

    refs = {}

    for line in output.splitlines():
        if line.strip():
            commit,ref = line.split()
            refs[ref] = commit

    return refs

def original_checks():
    return {
        "ORIGINAL_HEAD_CORRECT":
            txt("rev-parse","HEAD",cwd=ROOT)
                == CHECKPOINT,

        "ORIGINAL_BRANCH_CORRECT":
            txt("branch","--show-current",cwd=ROOT)
                == "checkpoint/parser-runtime-20261127",

        "LOCAL_MAIN_UNCHANGED":
            txt(
                "rev-parse","refs/heads/main",
                cwd=ROOT
            ) == OLD_MAIN,

        "ORIGINAL_TRACKED_FILES_CLEAN":
            not txt(
                "status","--porcelain=v1",
                "--untracked-files=no",
                cwd=ROOT
            )
    }

try:
    progress(5,"Loading approved commit evidence")

    bc = read_json(BC/"RESULTS.json")
    de = read_json(DE/"RESULTS.json")
    f1 = read_json(F1/"RESULTS.json")

    need(
        bc["U12BC_GATE"] == "PASS"
        and de["STATUS"] == "PASS"
        and de["TOTAL_STAGED_FILES"] == 77
        and de["FINAL_INDEX_SHA256"] == INDEX_SHA
        and f1["LOCAL_COMMIT"] == COMMIT
        and f1["APPROVED_TREE"] == TREE
        and f1["COMMITTED_TREE_MATCH"]
        and not f1["PUSH_ATTEMPTED"],
        "Previous approval evidence mismatch"
    )

    expected_add = set(
        bc["CANDIDATE_ADDITIONS"]
    ) | {
        "docs/BTWN_V1_0_Daily_Handover_2026-11-27.md",
        "archive/todolist/TODOLIST_2026-11-27_pre-B4-unified.md"
    }

    expected_update = set(
        bc["CANDIDATE_UPDATES"]
    ) | {
        "TODOLIST.md",
        "archive/todolist/README.md"
    }

    expected = expected_add | expected_update

    need(
        len(expected) == 77
        and len(expected_add) == 40
        and len(expected_update) == 37,
        "Expected inventory mismatch"
    )

    progress(20,"Checking exact existing commit")

    actual_tree = txt(
        "rev-parse",COMMIT+"^{tree}"
    )

    actual_parent = txt(
        "rev-list","--parents","-n","1",COMMIT
    ).split()

    actual_paths = paths(git(
        "diff","--no-renames",
        "--name-only","-z",BASE,COMMIT
    ))

    actual_add = paths(git(
        "diff","--no-renames",
        "--name-only","-z","--diff-filter=A",
        BASE,COMMIT
    ))

    actual_update = paths(git(
        "diff","--no-renames",
        "--name-only","-z","--diff-filter=M",
        BASE,COMMIT
    ))

    results["MISSING_COMMIT_PATHS"] = sorted(
        expected-actual_paths
    )

    results["UNEXPECTED_COMMIT_PATHS"] = sorted(
        actual_paths-expected
    )

    results["ACTUAL_COMMIT"] = COMMIT
    results["ACTUAL_TREE"] = actual_tree

    checks = {
        "CANDIDATE_HEAD_CORRECT":
            txt("rev-parse","HEAD") == COMMIT,

        "CANDIDATE_BRANCH_CORRECT":
            txt("branch","--show-current") == BRANCH,

        "APPROVED_TREE_MATCH":
            actual_tree == TREE,

        "PARENT_COMMIT_MATCH":
            actual_parent == [COMMIT,BASE],

        "EXACT_77_PATHS_MATCH":
            actual_paths == expected,

        "EXACT_40_ADDITIONS_MATCH":
            actual_add == expected_add,

        "EXACT_37_UPDATES_MATCH":
            actual_update == expected_update,

        "APPROVED_INDEX_UNCHANGED":
            sha(git("ls-files","--stage","-z"))
                == INDEX_SHA
    }

    progress(35,"Diagnosing working tree differences")

    unstaged = paths(git(
        "diff","--name-only","-z"
    ))

    staged = paths(git(
        "diff","--cached","--name-only","-z"
    ))

    untracked = paths(git(
        "ls-files","--others",
        "--exclude-standard","-z"
    ))

    results["UNSTAGED_TRACKED_PATHS"] = sorted(
        unstaged
    )

    results["STAGED_AFTER_COMMIT_PATHS"] = sorted(
        staged
    )

    results["UNTRACKED_FILE_COUNT"] = len(
        untracked
    )

    results["UNTRACKED_PATHS"] = sorted(
        untracked
    )[:50]

    checks.update({
        "NO_UNSTAGED_TRACKED_CHANGES":
            not unstaged,

        "NO_STAGED_AFTER_COMMIT_CHANGES":
            not staged
    })

    checks.update(original_checks())

    results["INDIVIDUAL_PREPUSH_CHECKS"] = checks

    results["FAILED_CHECKS"] = [
        k for k,v in checks.items()
        if not v
    ]

    results["UNTRACKED_FILES_POLICY"] = (
        "NOT_INCLUDED_IN_EXACT_COMMIT_PUSH"
    )

    need(
        all(checks.values()),
        "Pre-push checks failed: "
        + ",".join(results["FAILED_CHECKS"])
    )

    results["PREPUSH_COMMIT_GATE"] = "PASS"

    progress(50,"Checking remote destination")

    allowed = {
        "https://github.com/ccczzzh/couplejudge",
        "https://github.com/ccczzzh/couplejudge.git",
        "git@github.com:ccczzzh/couplejudge.git",
        "ssh://git@github.com/ccczzzh/couplejudge.git"
    }

    fetch_urls = txt(
        "remote","get-url","--all","origin"
    ).splitlines()

    push_urls = txt(
        "remote","get-url","--push","--all","origin"
    ).splitlines()

    need(
        len(fetch_urls) == 1
        and len(push_urls) == 1
        and all(
            u.lower().rstrip("/") in allowed
            for u in fetch_urls+push_urls
        ),
        "Unexpected remote repository"
    )

    progress(60,"Checking remote branch state")

    before = remote_refs()

    results["REMOTE_MAIN_BEFORE"] = before.get(
        "refs/heads/main"
    )

    results["REMOTE_CANDIDATE_BEFORE"] = (
        before.get(REF)
    )

    need(
        before.get("refs/heads/main") == BASE,
        "Remote main changed"
    )

    need(
        before.get(REF) in (None,COMMIT),
        "Remote candidate has an unexpected commit"
    )

    if before.get(REF) != COMMIT:
        progress(75,"Pushing exact authorized commit")

        results["PUSH_ATTEMPTED"] = True

        git(
            "push",
            "--porcelain",
            "--no-follow-tags",
            "--recurse-submodules=no",
            "origin",
            COMMIT+":"+REF,
            timeout=180
        )

        results["PUSH_COMMAND_SUCCEEDED"] = True

    else:
        results["ALREADY_PUSHED_IDENTICAL_COMMIT"] = True

    progress(90,"Verifying remote commit and main")

    after = remote_refs()

    results["REMOTE_CANDIDATE_COMMIT"] = (
        after.get(REF)
    )

    results["REMOTE_MAIN_AFTER"] = after.get(
        "refs/heads/main"
    )

    results["REMOTE_CANDIDATE_VERIFIED"] = (
        after.get(REF) == COMMIT
    )

    results["REMOTE_MAIN_UNCHANGED"] = (
        after.get("refs/heads/main") == BASE
    )

    results["ORIGINAL_POST_PUSH_CHECKS"] = (
        original_checks()
    )

    need(
        results["REMOTE_CANDIDATE_VERIFIED"]
        and results["REMOTE_MAIN_UNCHANGED"]
        and all(
            results["ORIGINAL_POST_PUSH_CHECKS"].values()
        ),
        "Post-push verification failed"
    )

    results["COMMITTED_FILES"] = len(actual_paths)
    results["CANDIDATE_BRANCH"] = BRANCH

    results["GITHUB_CANDIDATE_URL"] = (
        "https://github.com/ccczzzh/CoupleJudge/tree/"
        + BRANCH
    )

    results["U12F_GATE"] = "PASS"
    results["U12_INTEGRATION_GATE"] = "PASS"
    results["B4_INTEGRATION_PROGRESS"] = "92.3%"

    exit_code = 0

except Exception as error:
    results["ERROR_TYPE"] = type(error).__name__

    results["ERROR"] = (
        str(error)
        if isinstance(error,RuntimeError)
        else "Unexpected recovery error"
    )

finally:
    STOP.set()

    results["NEW_COMMIT_CREATED"] = False
    results["GIT_ADD_EXECUTED"] = "NO"
    results["GIT_RESET_EXECUTED"] = "NO"
    results["FORCE_PUSH_REQUESTED"] = "NO"
    results["MAIN_MERGE_REQUESTED"] = "NO"
    results["DATABASE_ACCESSED"] = "NO"
    results["CONTAINERS_MODIFIED"] = "NO"
    results["PRODUCTION_DEPLOYMENT_REQUESTED"] = "NO"

    results["SIMULATOR_BUG001"] = "OPEN"
    results["G02_S2_P0"] = "OPEN"
    results["F5C2_READ_TIMING_RISK"] = "OPEN"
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
        "===== B4 UNIFIED U12F R2 FINAL REPORT ====="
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

    progress(100,"Recovery workflow finished")

    print("\n"+report)

raise SystemExit(exit_code)
