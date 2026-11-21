"""BTWN R20 frozen release-gate review.

Read-only Git objects + pinned SUCCESS run snapshots; ALWAYS NO-GO.
No production database, migration, server, backup, external process or G01
uncommitted checkout is opened. This tool intentionally has no GO operation.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = Path(__file__).with_name("evidence_manifest.json")
PIN = "527eb915b20258047a8a9d4bfec2f2ef3599db8d"
G01 = "990e74c417698ce2e8f616a88c51a94f881d805f"
REPO = "ccczzzh/CoupleJudge"
STAGES = (
    ("R15", 44906628728, "0d2491389f904181fdbf21b60604e72cd85e126e", "validation/r15-worker-lifecycle-isolated"),
    ("R16", 44907367557, "58c9fb3c2c05f015fdf98d24d871dfad3482cdbb", "validation/r16-external-entrypoint-interlocks"),
    ("R17", 44908225403, "6f24087fd332e0b4f19876b068b89de1ab68f599", "validation/r17-writer-connection-topology"),
    ("R18", 44909697734, "277becee24c5c57c002dafb171f8393dee1755ab", "validation/r18-windows-reparse-toctou"),
    ("R19", 44921869911, "641617f36b56dcb3d3fab14de2f13fedc9838485", "validation/r19-synthetic-backup-restore-durability"),
)
GATES = (
    "REAL_APP_WORKER_LIFECYCLE_NOT_INSTRUMENTED",
    "RUNTIME_ALL_WRITER_AND_DB_HANDLE_TOPOLOGY_NOT_ATTESTED",
    "INDEPENDENT_AUTH_SESSION_ADMISSION_NOT_IMPLEMENTED",
    "PERSISTENT_STARTUP_AND_SCHEDULED_BACKUP_MAINTENANCE_INTERLOCK_NOT_IMPLEMENTED",
    "CLI_AND_ALEMBIC_ENTRYPOINTS_NOT_INTERLOCKED",
    "G01_UNCOMMITTED_RUNTIME_CHANGES_NOT_APPROVED_FOR_EXECUTION",
    "WINDOWS_R2_R3_SYMLINK_GATE_OPEN",
    "BACKUP_RESTORE_AND_POWER_LOSS_DURABILITY_NOT_PROVEN",
    "G01_0009_RAISE_ONLY_AND_RELEASE_NO_GO",
)
FALSE_KEYS = (
    "pinned_main_public_0009_present",
    "g01_uncommitted_0009_independently_inspected_in_r20",
    "real_production_db_access",
    "real_backup_restore_access",
    "real_os_worker_owner_attested",
    "real_external_interlock_deployed",
    "real_windows_r2_r3_original_replay",
    "real_powerloss_durability_proven",
    "migration_authorized",
    "release_authorized",
    "unreviewed_g01_approved_for_execution",
)
PINNED_ANCHORS = {
    "backend/backup-local-persistent.ps1":
        ("src.backup(dst, pages=0)", "PRAGMA integrity_check", "os.rename(partial, final)"),
    "backend/run-scheduled-backup.ps1":
        ("& $backupScript -Backup", "Assert-NotReparsePoint"),
    "backend/start-local-persistent.ps1":
        ("sqlite3.connect(uri, uri=True, timeout=10)", "-m uvicorn"),
    "backend/app/database.py":
        ("def _session_factory", "engine = create_engine(url, pool_pre_ping=True)", "def get_db()"),
    "backend/app/dependencies.py":
        ("def get_current_user_id", "factory = _session_factory()", "with factory() as db"),
    "backend/migrations_mysql/env.py":
        ("raise RuntimeError(", "Database connections and migrations are not permitted."),
}
EXPECTED_MIGRATIONS = [f"{number:04d}" for number in range(1, 9)]


class Refused(RuntimeError):
    pass


def check(condition: bool, reason: str) -> None:
    if condition is not True:
        raise Refused("R20_FAIL_CLOSED:" + reason)


def read_manifest(path: Path = MANIFEST) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Refused("R20_MANIFEST_MISSING_OR_CORRUPT") from exc
    check(type(data) is dict, "MANIFEST_SCHEMA")
    return data


def validate_manifest(doc: dict) -> dict:
    """Cannot turn historical/synthetic PASS into live release authority."""
    check(type(doc) is dict, "MANIFEST_SCHEMA")
    expected = {
        "schema": "BTWN_R20_RELEASE_GATE_EVIDENCE_V1",
        "repository": REPO,
        "pinned_main": PIN,
        "g01_detached_base": G01,
        "review_scope": "READ_ONLY_PINNED_GIT_AND_GITHUB_ACTIONS; NO_G01_UNCOMMITTED_WORKTREE",
        "release_decision": "NO-GO",
        "remaining_open_gates": 9,
        "planning_estimate_pct": 82,
        "planning_estimate_not_release_readiness": True,
    }
    for key, value in expected.items():
        check(type(doc.get(key)) is type(value) and doc[key] == value,
              "MANIFEST_FIELD_" + key)
    for key in FALSE_KEYS:
        check(doc.get(key) is False, "PRODUCTION_AUTHORITY_MUST_BE_FALSE_" + key)
    check(doc.get("pinned_main_migrations") == EXPECTED_MIGRATIONS,
          "PINNED_MAIN_MIGRATIONS_0001_0008_ONLY")
    check(type(doc.get("r1_r14_historical")) is str
          and "Not independent" in doc["r1_r14_historical"],
          "HISTORICAL_EVIDENCE_UNATTESTED")
    previous = doc.get("r14_last_user_windows_log")
    check(type(previous) is dict
          and previous.get("source") == "USER_SUBMITTED_LOG_NOT_REEXECUTED_IN_R20",
          "R14_USER_LOG_NOT_LIVE_PROOF")
    runs = doc.get("r15_r19_verified_github_actions")
    check(type(runs) is list and len(runs) == len(STAGES), "FIVE_RUNS_REQUIRED")
    for item, (stage, run_id, sha, branch) in zip(runs, STAGES):
        check(type(item) is dict
              and item.get("stage") == stage
              and type(item.get("run_id")) is int and item["run_id"] == run_id
              and item.get("head_sha") == sha
              and item.get("branch") == branch
              and item.get("workflow") == f".github/workflows/{stage.lower()}-isolated.yml"
              and type(item.get("claim")) is str and bool(item["claim"].strip()),
              "RUN_PROVENANCE_" + stage)
    gates = doc.get("gates")
    check(type(gates) is list and len(gates) == 9, "NINE_GATES_REQUIRED")
    for n, (gate, expected_id) in enumerate(zip(gates, GATES), start=1):
        check(type(gate) is dict and type(gate.get("number")) is int
              and gate["number"] == n and gate.get("id") == expected_id,
              "GATE_ID_" + str(n))
        check(gate.get("status") == "OPEN"
              and gate.get("release_blocking") is True
              and gate.get("production_proof_supplied") is False
              and type(gate.get("required_proof")) is str
              and len(gate["required_proof"].strip()) >= 35,
              "GATE_REQUIRES_REAL_PROOF_" + str(n))
    return {
        "review": "R20_SYNTHETIC_AND_SOURCE_EVIDENCE_VALIDATED",
        "decision": "NO-GO",
        "release_enabled": False,
        "migration_authorized": False,
        "gates_open": 9,
        "gates_closed": 0,
        "pinned_main": PIN,
        "completed_prior_ci_runs": 5,
        "github_windows_linux_jobs": 10,
        "real_g01_uncommitted_worktree_reviewed": False,
        "real_production_interlock_deployed": False,
        "real_database_access": False,
        "physical_power_loss_proven": False,
        "overall_planning_estimate_pct": 82,
    }


def git(repo: Path, *args: str) -> str:
    # git show may contain Chinese UTF-8 source text. Windows cp1252 must NOT
    # implicitly decode subprocess pipes; accept only valid UTF-8 Git bytes.
    cp = subprocess.run(["git", "-C", str(repo), *args],
                        capture_output=True, timeout=30, check=False)
    if cp.returncode != 0:
        raise Refused("R20_GIT_READ_FAILED")
    try:
        return cp.stdout.decode("utf-8-sig").strip()
    except UnicodeDecodeError as exc:
        raise Refused("R20_GIT_SOURCE_NOT_UTF8") from exc


def check_git(repo: Path = ROOT) -> dict:
    """Independent pinned provenance checks, no materialisation of live data."""
    repo = Path(repo).resolve()
    check(git(repo, "rev-parse", "refs/remotes/origin/main") == PIN,
          "ORIGIN_MAIN_MUST_MATCH_PIN")
    migrations = git(repo, "ls-tree", "-r", "--name-only", PIN, "--",
                     "backend/migrations/versions").splitlines()
    check(len(migrations) == 8, "MAIN_MUST_HAVE_EIGHT_MIGRATIONS")
    for filename, number in zip(sorted(migrations), EXPECTED_MIGRATIONS):
        check(Path(filename).name.startswith(number + "_")
              and filename.endswith(".py"), "PINNED_MAIN_MIGRATION_" + number)
    for path, anchors in PINNED_ANCHORS.items():
        content = git(repo, "show", PIN + ":" + path)
        check(all(a in content for a in anchors),
              "PINNED_MAIN_SOURCE_ANCHOR_" + path)
    for stage, _, sha, _ in STAGES:
        git(repo, "cat-file", "-e", sha + "^{commit}")
        git(repo, "merge-base", "--is-ancestor", PIN, sha)
        changed = git(repo, "diff", "--name-only", PIN, sha).splitlines()
        check(bool(changed)
              and all(p.startswith(f"validation/{stage.lower()}/") or
                      p == f".github/workflows/{stage.lower()}-isolated.yml"
                      for p in changed),
              "PRIOR_STAGE_CHANGED_PRODUCTION_SOURCE_" + stage)
        check(f"validation/{stage.lower()}/README.md" in changed,
              "PRIOR_STAGE_REPORT_ABSENT_" + stage)
    changed = git(repo, "diff", "--name-only", PIN, "HEAD").splitlines()
    check(bool(changed)
          and all(p.startswith("validation/r20/") or
                  p == ".github/workflows/r20-isolated.yml" for p in changed),
          "R20_BRANCH_CHANGED_PROTECTED_MAIN")
    check("validation/r20/evidence_manifest.json" in changed,
          "R20_MANIFEST_NOT_PRESENT")
    return {
        "origin_main_pinned": True,
        "pinned_main_migration_versions": len(migrations),
        "pinned_main_0009_present": False,
        "source_anchors_verified": len(PINNED_ANCHORS),
        "prior_stages_isolated_from_production": len(STAGES),
        "r20_branch_validation_only": True,
        "local_g01_uncommitted_contents_inspected": False,
    }


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, default=None)
    args = p.parse_args()
    decision = validate_manifest(read_manifest())
    review = check_git(ROOT)
    decision["source_review"] = review
    encoded = json.dumps(decision, sort_keys=True, indent=2) + "\n"
    if args.output is not None:
        dest = args.output.resolve()
        # Do not write into any checkout source directory.
        check(ROOT not in dest.parents and dest != ROOT, "OUTPUT_MUST_BE_OUTSIDE_REPO")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("x", encoding="utf-8") as stream:
            stream.write(encoded)
    print("R20_GITHUB_PRIOR_CI_RUNS=5 PINNED")
    print("R20_GITHUB_PRIOR_OS_JOBS=10 EXPECTED_SUCCESS")
    print("R20_GITHUB_PRIOR_STAGE_SOURCE_DIFFS=5/5 VALIDATION_ONLY")
    print("R20_PINNED_MAIN=UNCHANGED")
    print("R20_PINNED_MAIN_MIGRATIONS=0001_THROUGH_0008_ONLY")
    print("R20_ORIGINAL_G01_UNCOMMITTED_0009_RECHECKED=FALSE")
    print("R20_OPEN_GATES=9")
    print("R20_RELEASE_DECISION=NO-GO")
    print("R20_REAL_MIGRATION_AUTHORIZED=FALSE")
    print("R20_REAL_DATABASE_ACCESS=FALSE")
    print("R20_OVERALL_DEVELOPMENT_ESTIMATE=82% (PLANNING_ONLY)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (Refused, OSError, subprocess.TimeoutExpired) as exc:
        print("R20_RESULT=FAIL_CLOSED: " + str(exc), file=sys.stderr)
        raise SystemExit(2)
