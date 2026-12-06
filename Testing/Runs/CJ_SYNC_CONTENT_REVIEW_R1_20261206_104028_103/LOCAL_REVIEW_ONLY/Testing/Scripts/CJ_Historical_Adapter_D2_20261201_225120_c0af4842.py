import datetime
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import uuid
from collections import Counter

ROOT = pathlib.Path(r"E:\Code\Unity Hub\Code\CoupleJudge")
MAIN = "b94a23f8aa40e8d41990c1055f99b2487d59163f"

r = {
    "stage": "D3.4-ADAPTER-D2",
    "standard": "1.6",
    "lessons_learned": "3.26",
    "registry": "1.52",
    "reviewed_main": MAIN,
    "LL_PRECHECK": "PENDING",
    "LL_ERROR_RECORD": "NO_NEW_ERROR",
    "LL_RETEST": "NOT_EXECUTED",
    "BASELINE_PRECHECK": "PENDING",
    "BASELINE_UPDATE": "NO_CHANGE",
    "docker_commands": "NO",
    "database_writes": "NO",
    "f_drive_access": "NO",
    "baseline_approved": "NO",
    "historical_config_match": "NOT_TESTED",
    "v1_release": "NO_GO",
    "overall": "REVIEW_REQUIRED",
    "error": "NONE"
}

out = None
audit = []
findings = []
field_names = (
    "Status", "Running", "ExitCode",
    "OOMKilled", "StartedAt", "FinishedAt"
)

def need(ok, message):
    if not ok:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def safe(path):
    p = pathlib.Path(path)
    need(p.is_relative_to(ROOT), "PATH_OUTSIDE_ROOT")

    for x in [p, *p.parents]:
        if x == ROOT.parent:
            break
        if x.exists() or x.is_symlink():
            attrs = getattr(x.lstat(), "st_file_attributes", 0)
            need(not x.is_symlink() and not attrs & 1024,
                 "PATH_REDIRECTED")
    return p

def git(*args):
    z = subprocess.run(
        ["git", "-C", str(ROOT), *args],
        capture_output=True,
        timeout=60,
        check=False
    )

    audit.append({
        "argv": list(args),
        "exit_code": z.returncode,
        "stdout_sha256": sha(z.stdout),
        "stderr_sha256": sha(z.stderr)
    })

    need(z.returncode == 0, "GIT_FAILED:" + args[0])
    return z.stdout.decode("utf-8").strip()

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "DUPLICATE_JSON_KEY")
        result[key] = value
    return result

def load_json(raw):
    return json.loads(
        raw.decode("utf-8-sig"),
        object_pairs_hook=unique_object
    )

def full_id(value):
    return (
        type(value) is str and
        re.fullmatch(r"[0-9a-f]{64}", value) is not None
    )

def value_ok(key, value):
    if key == "Status":
        return type(value) is str and value in {
            "created", "running", "paused",
            "restarting", "removing", "exited", "dead"
        }
    if key in ("Running", "OOMKilled"):
        return type(value) is bool
    if key == "ExitCode":
        return type(value) is int
    if key in ("StartedAt", "FinishedAt"):
        return type(value) is str and bool(
            re.fullmatch(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
                r"(?:\.\d+)?Z",
                value
            )
        )
    return False

def inspect_document(doc, expected):
    found = {}

    def walk(node):
        if type(node) is list:
            for x in node:
                walk(x)

        elif type(node) is dict:
            ident = node.get("Id", node.get("id"))

            if full_id(ident) and ident in expected:
                row = found.setdefault(ident, {})

                state = node.get("State", node.get("state"))

                values = {}

                if type(state) is dict:
                    for key in field_names:
                        if key in state and value_ok(key, state[key]):
                            values[key] = state[key]

                elif value_ok("Status", state):
                    values["Status"] = state

                aliases = {
                    "ExitCode": "exit_code",
                    "OOMKilled": "oom_killed",
                    "Running": "running",
                    "StartedAt": "started_at",
                    "FinishedAt": "finished_at"
                }

                for key, alias in aliases.items():
                    if alias in node and value_ok(key, node[alias]):
                        if key in values and values[key] != node[alias]:
                            values[key] = "CONFLICT"
                        else:
                            values[key] = node[alias]

                for key, value in values.items():
                    if key in row and row[key] != value:
                        row[key] = "CONFLICT"
                    else:
                        row[key] = value

            for value in node.values():
                if type(value) in (dict, list):
                    walk(value)

    walk(doc)

    coverage = {
        key: sum(
            key in row and value_ok(key, row[key])
            for row in found.values()
        )
        for key in field_names
    }

    conflicts = sum(
        value == "CONFLICT"
        for row in found.values()
        for value in row.values()
    )

    complete = sum(
        all(key in row and value_ok(key, row[key])
            for key in field_names)
        for row in found.values()
    )

    return {
        "matched_ids": len(found),
        "field_coverage": coverage,
        "complete_state_field_sets": complete,
        "conflicts": conflicts
    }

try:
    rid = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    rid += "_" + uuid.uuid4().hex[:8]

    out = safe(
        ROOT / "Testing" / "Runs" /
        ("CJ_HISTORICAL_ADAPTER_D2_" + rid)
    )
    out.mkdir(parents=True, exist_ok=False)

    r["run_id"] = rid
    r["source_path"] = str(pathlib.Path(__file__))
    r["source_sha256"] = sha(pathlib.Path(__file__).read_bytes())

    # Synthetic schema checks before historical evidence processing.
    fixture_id = "a" * 64

    fixture = {
        "id": fixture_id,
        "state": {
            "Status": "exited",
            "Running": False,
            "ExitCode": 0,
            "OOMKilled": False,
            "StartedAt": "2026-11-28T20:00:00Z",
            "FinishedAt": "2026-11-28T21:00:00Z"
        }
    }

    need(inspect_document(
        fixture, {fixture_id}
    )["complete_state_field_sets"] == 1,
        "FIXTURE_COMPLETE_FAILED")

    need(inspect_document(
        {"id": fixture_id, "state": "exited"},
        {fixture_id}
    )["complete_state_field_sets"] == 0,
        "FIXTURE_MISSING_FAILED")

    need(inspect_document(
        fixture, {"b" * 64}
    )["matched_ids"] == 0,
        "FIXTURE_WRONG_ID_FAILED")

    need(inspect_document(
        [fixture, {"id": fixture_id, "exit_code": 20}],
        {fixture_id}
    )["conflicts"] == 1,
        "FIXTURE_CONFLICT_FAILED")

    r["schema_fixtures"] = "4/4 PASS"

    need(git("branch", "--show-current") == "main",
         "NOT_ON_MAIN")
    need(git("status", "--porcelain", "-uno") == "",
         "TRACKED_CHANGES_PRESENT")

    origin = git("remote", "get-url", "origin").lower()

    need(origin in (
        "https://github.com/ccczzzh/couplejudge",
        "https://github.com/ccczzzh/couplejudge.git"
    ), "UNEXPECTED_ORIGIN")

    remote = git("ls-remote", "origin", "refs/heads/main")
    need(remote.split()[0] == MAIN, "REMOTE_MAIN_CHANGED")

    git("fetch", "origin", "main")
    git("merge", "--ff-only", "--no-overwrite-ignore", MAIN)
    need(git("rev-parse", "HEAD") == MAIN, "MAIN_MISMATCH")

    reg = load_json(safe(
        ROOT / "docs/BASELINE_REGISTRY.json"
    ).read_bytes())

    need(reg["version"] == "1.52", "REGISTRY_CHANGED")
    need("**Version:** 1.6" in safe(
        ROOT / "docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md"
    ).read_text(encoding="utf-8-sig"), "STANDARD_CHANGED")
    need("**Version:** 3.26" in safe(
        ROOT / "docs/LESSONS_LEARNED.md"
    ).read_text(encoding="utf-8-sig"), "LL_CHANGED")

    r["LL_PRECHECK"] = "PASS_SCOPED"
    r["git_sync"] = "PASS"

    records = reg["records"]

    def pinned(key, path):
        record = records[key]
        need(record["type"] == "REPORT_SHA256",
             "PIN_TYPE:" + key)

        p = safe(ROOT / path)
        raw = p.read_bytes()

        need(sha(raw) == record["value"],
             "REPORT_HASH_MISMATCH:" + key)

        return raw

    original_key = "R1_1_INSPECT_FIELDS_REPORT"
    original_path = records[original_key]["object"]

    historical = load_json(
        pinned(original_key, original_path)
    )

    rows = historical["CONTAINERS"]
    ids = [x["id"] for x in rows]

    need(len(ids) == 14 and len(set(ids)) == 14
         and all(full_id(x) for x in ids),
         "HISTORICAL_IDENTITY_CONTRACT")

    additional = [
        records[k]["value"] for k in (
            "R1_SOURCE_CONTAINER",
            "R1_FAILED_FIXTURE_CONTAINER",
            "R1_D4_DEPENDENCY_HELPER"
        )
    ]

    expected = set(ids + additional)
    need(len(expected) == 17, "EXPECTED_17_IDS")

    r["historical_report_hash"] = "PASS"
    r["expected_container_ids"] = 17
    r["historical_status_distribution"] = dict(
        Counter(
            x["state"] if value_ok("Status", x["state"])
            else "UNRECOGNIZED"
            for x in rows
        )
    )

    r["BASELINE_PRECHECK"] = "PASS_HISTORICAL_REFERENCE_ONLY"

    targets = {
        "R1_1_PREFLIGHT_REPORT":
            "Testing/Reports/RECOVERY_R1_1_PREFLIGHT_20261128_203351_c3414c7d.json",
        "R1_1_DIAG_REPORT":
            "Testing/Reports/RECOVERY_R1_1_DIAG_20261128_204125_9d8c48d1.json",
        original_key: original_path,
        "R1_D4_REPORT": records["R1_D4_REPORT"]["object"]
    }

    seen = set()

    for key, path in targets.items():
        p = safe(ROOT / path)
        seen.add(p)

        if not p.is_file():
            findings.append({
                "source": key,
                "status": "FILE_MISSING"
            })
            continue

        if p.stat().st_size > 5 * 1024 * 1024:
            findings.append({
                "source": key,
                "status": "SIZE_LIMIT"
            })
            continue

        raw = pinned(key, path)
        result = inspect_document(load_json(raw), expected)

        findings.append({
            "source": key,
            "status": "PINNED_REPORT_HASH_MATCH",
            **result
        })

    # Bounded discovery: no recursive or whole-drive scan.
    prefix = re.compile(
        r"^(RECOVERY_R1|RESUME[_-]0[124])",
        re.IGNORECASE
    )

    candidates = []

    reports = safe(ROOT / "Testing" / "Reports")

    for p in sorted(reports.glob("*.json")):
        if prefix.match(p.name) and p not in seen:
            candidates.append(p)

    runs = safe(ROOT / "Testing" / "Runs")

    for folder in sorted(runs.iterdir()):
        if not prefix.match(folder.name):
            continue

        try:
            safe(folder)
        except ValueError:
            continue

        if folder.is_dir():
            for p in sorted(folder.glob("*.json")):
                if p not in seen:
                    candidates.append(p)

    candidates = list(dict.fromkeys(candidates))

    r["candidate_limit"] = 60
    r["candidates_discovered"] = len(candidates)
    r["candidate_scan_truncated"] = len(candidates) > 60

    r["candidate_files_checked"] = 0
    r["candidate_files_skipped"] = 0
    r["candidate_parse_errors"] = 0

    for p in candidates[:60]:
        try:
            safe(p)

            if not p.is_file() or p.stat().st_size > 5*1024*1024:
                r["candidate_files_skipped"] += 1
                continue

            raw = p.read_bytes()
            doc = load_json(raw)
            result = inspect_document(doc, expected)

            r["candidate_files_checked"] += 1

            if result["matched_ids"] > 0:
                findings.append({
                    "source": str(p.relative_to(ROOT)),
                    "status": "DISCOVERY_ONLY_NOT_APPROVED",
                    "sha256": sha(raw),
                    **result
                })

        except (ValueError, OSError, RecursionError):
            r["candidate_parse_errors"] += 1

    r["pinned_reports_matched"] = sum(
        x["status"] == "PINNED_REPORT_HASH_MATCH"
        for x in findings
    )

    r["candidate_evidence_hits"] = sum(
        x["status"] == "DISCOVERY_ONLY_NOT_APPROVED"
        for x in findings
    )

    r["findings"] = findings

    r["historical_state_baseline"] = "REVIEW_REQUIRED"
    r["historical_fields_fabricated"] = "NO"
    r["cross_timestamp_merge"] = "NO"
    r["overall"] = "DIAGNOSTIC_COMPLETE_REVIEW_REQUIRED"

    if (
        r["candidate_parse_errors"] > 0 or
        r["pinned_reports_matched"] != len(targets) or
        any(x.get("conflicts", 0) > 0 for x in findings)
    ):
        r["LL_ERROR_RECORD"] = "PENDING_SYNC"

except Exception as exc:
    r["error"] = (
        str(exc) if isinstance(exc, ValueError)
        else type(exc).__name__
    )
    r["LL_ERROR_RECORD"] = "PENDING_SYNC"

finally:
    r["git_audit"] = audit
    path = "NOT_SAVED"
    fingerprint = "NOT_SAVED"

    if out:
        try:
            p = out / "RESULTS.json"
            p.write_text(
                json.dumps(r, indent=2),
                encoding="utf-8"
            )
            path = str(p)
            fingerprint = sha(p.read_bytes())
        except OSError:
            r["error"] = "REPORT_SAVE_FAILED"
            r["overall"] = "REVIEW_REQUIRED"
            r["LL_ERROR_RECORD"] = "PENDING_SYNC"

    print("========== FINAL REPORT ==========")

    for key, value in r.items():
        if key not in ("git_audit", "findings"):
            print(key + ": " + json.dumps(value))

    print("\n--- EVIDENCE FINDINGS ---")
    for item in findings:
        print(json.dumps(item))

    print("Report path:", path)
    print("Report SHA256:", fingerprint)
    print("==================================")

sys.exit(0 if r["error"] == "NONE" else 1)