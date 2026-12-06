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
BRANCH_REF = "refs/heads/" + BRANCH

BASE = "1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77"
CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"
OLD_MAIN = "48831852e3b9c7e29384fa10092e366910ae5317"

EXPECTED_INDEX_SHA = (
    "7653c3dd98629d6cbb2878b9d83f235a"
    "78ff5f91f9e472fdb1f9380df7980f73"
)

COMMIT_MESSAGE = (
    "feat: integrate validated B4 privacy "
    "and decision runtime candidate"
)

EVIDENCE = ROOT / (
    "Testing/Runs/"
    "B4_UNIFIED_U12DE_20261127_160844_c7e13523"
)

RUN = ROOT / "Testing/Runs" / (
    "B4_UNIFIED_U12F_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + uuid4().hex[:8]
)

RUN.mkdir(parents=True,exist_ok=False)

START = time.monotonic()
STOP = threading.Event()
stage = {"p":0,"message":"Starting"}

results = {
    "AUTHORIZATION": "USER_CONFIRMED",
    "AUTHORIZED_FILES": 77,
    "DOCUMENT_REVIEW": "USER_APPROVED",
    "WHITESPACE_EXCEPTION": "USER_APPROVED",
    "LOCAL_COMMIT_CREATED": False,
    "PUSH_ATTEMPTED": False,
    "REMOTE_CANDIDATE_VERIFIED": False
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

def sha(data):
    return hashlib.sha256(data).hexdigest()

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
        "Git operation failed: "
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
        p.decode("utf-8")
        for p in data.split(b"\0")
        if p
    }

def original_protected():
    return (
        txt(
            "rev-parse","HEAD",cwd=ROOT
        ) == CHECKPOINT
        and txt(
            "branch","--show-current",cwd=ROOT
        ) == "checkpoint/parser-runtime-20261127"
        and txt(
            "rev-parse","refs/heads/main",cwd=ROOT
        ) == OLD_MAIN
        and not txt(
            "status","--porcelain=v1",
            "--untracked-files=no",cwd=ROOT
        )
    )

def remote_refs():
    output = txt(
        "ls-remote","--refs","origin",
        "refs/heads/main",BRANCH_REF,
        timeout=120
    )

    refs = {}

    for line in output.splitlines():
        if not line.strip():
            continue

        commit,ref = line.split()

        refs[ref] = commit

    return refs

def clean_candidate():
    return (
        not git(
            "diff","--name-only","-z"
        )
        and not git(
            "ls-files","--others",
            "--exclude-standard","-z"
        )
    )

try:
    progress(5,"Checking approved candidate identity")

    need(
        WORKTREE.is_dir(),
        "Candidate worktree missing"
    )

    need(
        txt("branch","--show-current") == BRANCH
        and txt("rev-parse","HEAD") == BASE,
        "Unexpected candidate branch or HEAD"
    )

    need(
        original_protected(),
        "Original worktree is no longer unchanged"
    )

    prior = json.loads(
        (EVIDENCE/"RESULTS.json").read_text(
            encoding="utf-8-sig"
        )
    )

    need(
        prior["STATUS"] == "PASS"
        and prior["U12D_FINAL_GATE"] ==
            "PASS_WITH_DOCUMENTED_WHITESPACE_EXCEPTION"
        and prior["U12E_DOCUMENT_PREPARATION"] == "PASS"
        and prior["TOTAL_STAGED_FILES"] == 77
        and prior["FINAL_INDEX_SHA256"]
            == EXPECTED_INDEX_SHA
        and prior["GLOBAL_RELEASE_BLOCKERS_PRESERVED"]
        and prior["OLD_TODO_ARCHIVE_BYTE_EXACT"],
        "Previous acceptance evidence mismatch"
    )

    progress(15,"Checking authorized Git index")

    index = git(
        "ls-files","--stage","-z"
    )

    results["PRECOMMIT_INDEX_SHA256"] = sha(index)

    need(
        sha(index) == EXPECTED_INDEX_SHA,
        "Git index changed after authorization"
    )

    staged = paths(git(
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

    results["AUTHORIZED_INVENTORY"] = {
        "total":len(staged),
        "added":len(added),
        "updated":len(updated),
        "deleted":len(deleted)
    }

    need(
        len(staged) == 77
        and len(added) == 40
        and len(updated) == 37
        and not deleted
        and staged == added|updated
        and clean_candidate(),
        "Authorized file inventory mismatch"
    )

    progress(25,"Checking repository destination")

    approved_urls = {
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
            u.lower().rstrip("/") in approved_urls
            for u in fetch_urls+push_urls
        ),
        "Unexpected Git remote destination"
    )

    results["REMOTE_REPOSITORY_VERIFIED"] = True

    progress(35,"Checking remote main and candidate branch")

    before = remote_refs()

    results["REMOTE_MAIN_BEFORE"] = before.get(
        "refs/heads/main"
    )

    results["REMOTE_CANDIDATE_ALREADY_EXISTS"] = (
        BRANCH_REF in before
    )

    need(
        before.get("refs/heads/main") == BASE
        and BRANCH_REF not in before,
        "Remote references changed; review required"
    )

    progress(40,"Freezing approved commit tree")

    need(
        sha(git("ls-files","--stage","-z"))
            == EXPECTED_INDEX_SHA
        and clean_candidate(),
        "Candidate changed before commit"
    )

    approved_tree = txt("write-tree")

    results["APPROVED_TREE"] = approved_tree

    progress(50,"Creating authorized local commit")

    # Use the normal Git commit workflow.
    # Do not bypass commit hooks or signing policy.
    git(
        "commit","-m",COMMIT_MESSAGE,
        timeout=120
    )

    commit = txt("rev-parse","HEAD")

    results["LOCAL_COMMIT_CREATED"] = True
    results["LOCAL_COMMIT"] = commit
    results["COMMIT_MESSAGE"] = COMMIT_MESSAGE

    progress(65,"Verifying committed tree and parent")

    actual_tree = txt(
        "rev-parse","HEAD^{tree}"
    )

    parent = txt(
        "rev-list","--parents","-n","1","HEAD"
    ).split()

    actual_changes = paths(git(
        "diff","--name-only","-z",
        BASE,commit
    ))

    results["COMMITTED_TREE"] = actual_tree
    results["COMMITTED_FILES"] = len(actual_changes)

    results["COMMITTED_TREE_MATCH"] = (
        actual_tree == approved_tree
    )

    results["COMMIT_PARENT_MATCH"] = (
        parent == [commit,BASE]
    )

    need(
        actual_tree == approved_tree
        and parent == [commit,BASE]
        and actual_changes == staged
        and txt("branch","--show-current") == BRANCH
        and not txt(
            "status","--porcelain=v1",
            "--untracked-files=all"
        )
        and original_protected(),
        "Committed content differs from authorization"
    )

    results["PREPUSH_COMMIT_GATE"] = "PASS"

    progress(75,"Rechecking remote before push")

    refs = remote_refs()

    need(
        refs.get("refs/heads/main") == BASE
        and BRANCH_REF not in refs,
        "Remote changed after local commit"
    )

    progress(80,"Pushing only authorized candidate branch")

    results["PUSH_ATTEMPTED"] = True

    git(
        "push",
        "--porcelain",
        "--no-follow-tags",
        "--recurse-submodules=no",
        "origin",
        BRANCH_REF+":"+BRANCH_REF,
        timeout=180
    )

    results["PUSH_COMMAND_SUCCEEDED"] = True

    progress(90,"Verifying remote commit identity")

    after = remote_refs()

    results["REMOTE_CANDIDATE_COMMIT"] = after.get(
        BRANCH_REF
    )

    results["REMOTE_MAIN_AFTER"] = after.get(
        "refs/heads/main"
    )

    results["REMOTE_CANDIDATE_VERIFIED"] = (
        after.get(BRANCH_REF) == commit
    )

    results["REMOTE_MAIN_UNCHANGED"] = (
        after.get("refs/heads/main") == BASE
    )

    results["ORIGINAL_WORKTREE_UNCHANGED"] = (
        original_protected()
    )

    need(
        results["REMOTE_CANDIDATE_VERIFIED"]
        and results["REMOTE_MAIN_UNCHANGED"]
        and results["ORIGINAL_WORKTREE_UNCHANGED"],
        "Post-push verification failed"
    )

    results["CANDIDATE_BRANCH"] = BRANCH

    results["GITHUB_CANDIDATE_URL"] = (
        "https://github.com/ccczzzh/CoupleJudge/tree/"
        + BRANCH
    )

    results["U12F_GATE"] = "PASS"
    results["U12_INTEGRATION_GATE"] = "PASS"
    results["B4_COMPLETED_STAGES"] = "12/13"
    results["B4_INTEGRATION_PROGRESS"] = "92.3%"

    exit_code = 0

except Exception as error:
    results["ERROR_TYPE"] = type(error).__name__

    results["ERROR"] = (
        str(error)
        if isinstance(error,RuntimeError)
        else "Unexpected commit or push error"
    )

    results["RECOVERY_POLICY"] = (
        "PRESERVE_LOCAL_STATE_AND_REVIEW"
    )

finally:
    STOP.set()

    # Record the observed final local HEAD even when
    # a commit or push command returned an error.
    try:
        results["OBSERVED_LOCAL_HEAD"] = txt(
            "rev-parse","HEAD"
        )

        results["LOCAL_HEAD_DIFFERS_FROM_BASE"] = (
            results["OBSERVED_LOCAL_HEAD"] != BASE
        )

    except Exception:
        results["OBSERVED_LOCAL_HEAD"] = "UNVERIFIED"

    results["MAIN_MERGE_REQUESTED"] = "NO"
    results["FORCE_PUSH_REQUESTED"] = "NO"
    results["DATABASE_ACCESSED_BY_SCRIPT"] = "NO"
    results["CONTAINER_CHANGES_REQUESTED"] = "NO"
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
        "===== B4 UNIFIED U12F FINAL REPORT ====="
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

    progress(100,"Commit and push workflow finished")
    print("\n"+report)

raise SystemExit(exit_code)
