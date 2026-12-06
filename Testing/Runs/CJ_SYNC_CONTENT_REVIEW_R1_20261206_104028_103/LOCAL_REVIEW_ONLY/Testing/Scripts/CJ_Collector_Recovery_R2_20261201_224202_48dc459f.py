import datetime
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import uuid

ROOT = pathlib.Path(r"E:\Code\Unity Hub\Code\CoupleJudge")
MAIN = "f4ae42c3fa0301bc20d1a926dd95c41743707bb9"
BRANCH = "checkpoint/2026-12-01-docker-collector-v1-source"
COMMIT = "2151289ccf6b18702c0b0e2f3f5db7d9c1d79386"

report = {
    "stage": "D3.4 CHECKPOINT RECOVERY R2",
    "standard": "1.6",
    "lessons_learned": "3.24",
    "registry": "1.50",
    "LL_PRECHECK": "PENDING",
    "LL_ERROR_RECORD": "UPDATED_PRIOR_FAILURE",
    "LL_RETEST": "NOT_EXECUTED",
    "BASELINE_PRECHECK": "PENDING",
    "BASELINE_UPDATE": "NO_CHANGE",
    "main": MAIN,
    "checkpoint": COMMIT,
    "parent_source_sha256": "eff1c346a3794c911f1f4d1937c392bcd185d1f638ee346584a880b4102a44b9", "recovered": [],
    "docker_commands": "NO",
    "database_writes": "NO",
    "f_drive_access": "NO",
    "baseline_approved": "NO",
    "historical_config_match": "NOT_TESTED",
    "v1_release": "NO_GO",
    "overall": "FAIL",
    "error": "NONE"
}

out = None
commands = []

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def safe(path):
    path = pathlib.Path(path)
    require(path.is_relative_to(ROOT), "PATH_OUTSIDE_ROOT")
    for p in [path, *path.parents]:
        if p == ROOT.parent:
            break
        if p.exists() or p.is_symlink():
            attrs = getattr(p.lstat(), "st_file_attributes", 0)
            require(not p.is_symlink() and not attrs & 1024,
                    "REDIRECTED_PATH:" + str(p))
    return path

def git(*args):
    z = subprocess.run(
        ["git", "-C", str(ROOT), *args],
        capture_output=True,
        timeout=60,
        check=False
    )
    commands.append({
        "argv": list(args),
        "exit_code": z.returncode,
        "stdout_sha256": sha(z.stdout),
        "stderr": z.stderr.decode("utf-8", errors="replace")
    })
    require(z.returncode == 0, "GIT_FAILED:" + args[0])
    return z.stdout

def txt(*args):
    return git(*args).decode("utf-8").strip()

try:
    require(ROOT.is_dir() and (ROOT / ".git").exists(),
            "PROJECT_ROOT_INVALID")

    runs = safe(ROOT / "Testing" / "Runs")
    runs.mkdir(exist_ok=True)

    rid = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    rid += "_" + uuid.uuid4().hex[:8]

    out = safe(runs / ("CJ_COLLECTOR_RECOVERY_" + rid))
    out.mkdir(exist_ok=False)

    report["run_id"] = rid
    report["recovery_script"] = str(pathlib.Path(__file__))
    report["recovery_script_sha256"] = sha(
        pathlib.Path(__file__).read_bytes()
    )

    print("[1/5] Checking and synchronizing Git records...")

    require(txt("branch", "--show-current") == "main",
            "NOT_ON_MAIN")
    require(txt("status", "--porcelain", "-uno") == "",
            "TRACKED_CHANGES_PRESENT")
    require(txt("remote", "get-url", "origin").lower() in
            ("https://github.com/ccczzzh/couplejudge", "https://github.com/ccczzzh/couplejudge.git"),
            "UNEXPECTED_ORIGIN")

    remote = txt("ls-remote", "origin", "refs/heads/main")
    require(remote.split()[0] == MAIN, "REMOTE_MAIN_CHANGED")

    git("fetch", "origin", "main")
    git("merge", "--ff-only", "--no-overwrite-ignore", MAIN)

    require(txt("rev-parse", "HEAD") == MAIN, "MAIN_MISMATCH")

    reg = json.loads(
        safe(ROOT / "docs" / "BASELINE_REGISTRY.json")
        .read_text(encoding="utf-8-sig")
    )

    require(reg["version"] == "1.50", "REGISTRY_CHANGED")
    require("**Version:** 1.6" in safe(
        ROOT / "docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md"
    ).read_text(encoding="utf-8-sig"), "STANDARD_CHANGED")
    require("**Version:** 3.24" in safe(
        ROOT / "docs/LESSONS_LEARNED.md"
    ).read_text(encoding="utf-8-sig"), "LL_CHANGED")

    report["LL_PRECHECK"] = "PASS_SCOPED"

    records = reg["records"]
    candidate = reg["docker_collector_candidate"]

    require(candidate["baseline_approved"] is False,
            "UNEXPECTED_APPROVAL_STATUS")
    require(records[candidate["checkpoint_commit_key"]]["value"]
            == COMMIT, "CHECKPOINT_PIN_MISMATCH")
    require(records[candidate["checkpoint_branch_key"]]["value"]
            == BRANCH, "BRANCH_PIN_MISMATCH")

    print("[2/5] Fetching exact source checkpoint...")

    remote = txt("ls-remote", "origin", "refs/heads/" + BRANCH)
    require(remote.split()[0] == COMMIT, "CHECKPOINT_CHANGED")

    git("fetch", "origin", BRANCH)
    require(txt("rev-parse", "FETCH_HEAD") == COMMIT,
            "FETCHED_CHECKPOINT_MISMATCH")

    print("[3/5] Verifying original source bytes...")

    verified = []
    base = ROOT / "Testing/Scripts/CJ_Docker_Collector_v1.0"

    for item in candidate["checkpoint_files"]:
        record = records[item["source_key"]]
        blob = records[item["blob_key"]]["value"]
        rel = record["object"]
        target = safe(ROOT / rel)

        require(target.parent == base, "UNEXPECTED_SOURCE_PATH")
        require(txt("rev-parse", COMMIT + ":" + rel) == blob,
                "GIT_BLOB_MISMATCH")

        data = git("cat-file", "blob", blob)
        require(sha(data) == record["value"],
                "SOURCE_HASH_MISMATCH:" + rel)

        # Preserve verified source bytes in isolated run evidence.
        (out / target.name).write_bytes(data)

        if target.exists():
            require(target.is_file() and
                    sha(target.read_bytes()) == record["value"],
                    "EXISTING_FILE_CONFLICT:" + rel)

        verified.append((target, data, record["value"]))

    require(len(verified) == 4, "SOURCE_COUNT_MISMATCH")
    require(len({p for p, _, _ in verified}) == 4,
            "DUPLICATE_SOURCE_PATH")

    dep = records["CJ_NET_VALIDATOR_V1_CORE"]
    require(sha(safe(ROOT / dep["object"]).read_bytes())
            == dep["value"], "VALIDATOR_DEPENDENCY_MISMATCH")

    report["BASELINE_PRECHECK"] = "PASS_SCOPED_SYNTHETIC"

    print("[4/5] Restoring sources without overwriting...")

    safe(base).mkdir(exist_ok=True)

    for target, data, expected in verified:
        safe(target)
        if not target.exists():
            with target.open("xb") as f:
                f.write(data)

        require(sha(target.read_bytes()) == expected,
                "RESTORE_HASH_MISMATCH")

        report["recovered"].append({
            "file": target.name,
            "sha256": expected,
            "result": "PASS"
        })

    report["source_recovery"] = "4/4 PASS"
    report["dependency_hash"] = "PASS"

    print("[5/5] Running saved offline acceptance...")

    argv = [
        sys.executable, "-I", "-B",
        str(base / "run_offline.py"),
        "--reviewed-main", MAIN
    ]

    report["offline_argv"] = argv

    z = subprocess.run(
        argv,
        cwd=str(ROOT),
        capture_output=True,
        timeout=180,
        check=False
    )

    (out / "offline_stdout.txt").write_bytes(z.stdout)
    (out / "offline_stderr.txt").write_bytes(z.stderr)

    report["offline_exit_code"] = z.returncode
    report["offline_output"] = z.stdout.decode(
        "utf-8", errors="replace"
    ).splitlines()

    require(z.returncode == 0, "OFFLINE_REVIEW_REQUIRED")

    report["LL_RETEST"] = "PASS_SCOPED"
    report["overall"] = "PASS_SCOPED"

except Exception as e:
    report["error"] = str(e)
    report["LL_ERROR_RECORD"] = "PENDING_SYNC"
    report["overall"] = "REVIEW_REQUIRED"

finally:
    report["git_commands"] = commands

    path = "NOT_SAVED"
    fingerprint = "NOT_SAVED"

    if out:
        try:
            p = out / "RESULTS.json"
            p.write_text(
                json.dumps(report, indent=2),
                encoding="utf-8"
            )
            path = str(p)
            fingerprint = sha(p.read_bytes())
        except Exception as e:
            report["overall"] = "REVIEW_REQUIRED"
            report["report_error"] = str(e)

    print("\n========== FINAL REPORT ==========")

    for k, v in report.items():
        if k not in ("git_commands", "offline_output"):
            print(k + ": " + str(v))

    if "offline_output" in report:
        print("\n--- COLLECTOR OFFLINE RESULT ---")
        for line in report["offline_output"]:
            print(line)

    print("\nRecovery report path:", path)
    print("Recovery report SHA256:", fingerprint)
    print("==================================")

sys.exit(0 if report["overall"] == "PASS_SCOPED" else 1)