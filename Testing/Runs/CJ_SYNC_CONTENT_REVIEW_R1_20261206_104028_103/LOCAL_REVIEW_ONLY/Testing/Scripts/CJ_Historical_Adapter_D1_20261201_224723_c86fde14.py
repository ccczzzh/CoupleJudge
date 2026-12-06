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
MAIN = "5c44a5e59670a13af9568fd97ca78b080850fe72"

r = {
    "stage": "D3.4-ADAPTER-D1",
    "standard": "1.6",
    "lessons_learned": "3.25",
    "registry": "1.51",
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

def need(ok, message):
    if not ok:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def full_id(value):
    return isinstance(value, str) and bool(
        re.fullmatch(r"[0-9a-f]{64}", value)
    )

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
        capture_output=True, timeout=60, check=False
    )
    audit.append({
        "argv": list(args),
        "exit_code": z.returncode,
        "stdout_sha256": sha(z.stdout),
        "stderr_sha256": sha(z.stderr),
        "stderr_present": bool(z.stderr)
    })
    need(z.returncode == 0, "GIT_FAILED:" + args[0])
    return z.stdout.decode("utf-8").strip()

def unique_object(pairs):
    d = {}
    for key, value in pairs:
        need(key not in d, "DUPLICATE_JSON_KEY")
        d[key] = value
    return d

def load_json(data):
    return json.loads(
        data.decode("utf-8-sig"),
        object_pairs_hook=unique_object
    )

def shape(value):
    if type(value) is dict:
        return "object:" + ",".join(sorted(value))
    if type(value) is list:
        return "list"
    return type(value).__name__

def pin(reg, key, typ):
    record = reg["records"][key]
    need(record["type"] == typ, "PIN_TYPE:" + key)
    need(record["status"] ==
         "REFERENCE_CURRENT_RECHECK_REQUIRED",
         "PIN_STATUS:" + key)
    return record["value"]

try:
    rid = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    rid += "_" + uuid.uuid4().hex[:8]

    runs = safe(ROOT / "Testing" / "Runs")
    runs.mkdir(exist_ok=True)

    out = safe(runs / ("CJ_HISTORICAL_ADAPTER_D1_" + rid))
    out.mkdir(exist_ok=False)

    r["run_id"] = rid
    r["source_path"] = str(pathlib.Path(__file__))
    r["source_sha256"] = sha(pathlib.Path(__file__).read_bytes())

    need(full_id("a" * 64), "ID_FIXTURE_POSITIVE")
    need(not full_id("a" * 63), "ID_FIXTURE_SHORT")
    need(not full_id("z" * 64), "ID_FIXTURE_NONHEX")
    r["id_fixtures"] = "3/3 PASS"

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

    need(reg["version"] == "1.51", "REGISTRY_CHANGED")
    need("**Version:** 1.6" in safe(
        ROOT / "docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md"
    ).read_text(encoding="utf-8-sig"), "STANDARD_CHANGED")
    need("**Version:** 3.25" in safe(
        ROOT / "docs/LESSONS_LEARNED.md"
    ).read_text(encoding="utf-8-sig"), "LL_CHANGED")

    r["LL_PRECHECK"] = "PASS_SCOPED"
    r["git_sync"] = "PASS"

    rec = reg["records"]["R1_1_INSPECT_FIELDS_REPORT"]
    expected_hash = pin(reg, "R1_1_INSPECT_FIELDS_REPORT",
                        "REPORT_SHA256")

    historical = safe(ROOT / rec["object"])
    raw = historical.read_bytes()

    need(sha(raw) == expected_hash,
         "HISTORICAL_REPORT_HASH_MISMATCH")
    r["historical_report_hash"] = "PASS"

    doc = load_json(raw)
    rows = doc["CONTAINERS"]

    need(type(rows) is list and len(rows) == 14,
         "HISTORICAL_CONTAINER_COUNT")
    need(all(type(row) is dict for row in rows),
         "HISTORICAL_ROW_SCHEMA")
    need(doc["FIELD_ERRORS"] == [], "HISTORICAL_FIELD_ERRORS")

    r["historical_containers"] = len(rows)
    r["historical_field_errors"] = len(doc["FIELD_ERRORS"])

    fields = (
        "id", "name", "image", "state", "listed_state",
        "mount_types", "mysql_tmpfs", "configured_ports",
        "runtime_ports", "network_count"
    )

    r["field_coverage"] = {
        field: sum(field in row for row in rows)
        for field in fields
    }

    r["field_shapes"] = {
        field: dict(Counter(
            shape(row[field]) if field in row else "MISSING"
            for row in rows
        ))
        for field in fields
    }

    ids = [row.get("id") for row in rows]
    valid_ids = [i for i in ids if full_id(i)]

    keys = [
        "R1_SOURCE_CONTAINER",
        "R1_FAILED_FIXTURE_CONTAINER",
        "R1_D4_DEPENDENCY_HELPER"
    ]

    added = [pin(reg, key, "CONTAINER_ID") for key in keys]

    need(all(full_id(i) for i in added),
         "ADDITIONAL_CONTAINER_ID_FORMAT")
    need(len(set(added)) == 3,
         "ADDITIONAL_CONTAINER_DUPLICATE")

    r["historical_full_ids"] = len(valid_ids)
    r["historical_unique_full_ids"] = len(set(valid_ids))
    r["additional_registered_ids"] = len(added)
    r["overlap_count"] = len(set(valid_ids) & set(added))
    r["combined_unique_ids"] = len(set(valid_ids) | set(added))

    identity_ok = (
        len(valid_ids) == len(set(valid_ids)) == 14
        and r["overlap_count"] == 0
        and r["combined_unique_ids"] == 17
    )

    r["historical_identity_contract"] = (
        "PASS" if identity_ok else "REVIEW_REQUIRED"
    )

    image_keys = reg["diagnostic_image_inventory"]["keys"]
    image_ids = {pin(reg, key, "IMAGE_ID") for key in image_keys}
    need(len(image_ids) == 5, "REGISTERED_IMAGE_COUNT")

    r["registered_images"] = len(image_ids)
    r["historical_rows_matching_registered_image"] = sum(
        isinstance(row.get("image"), str)
        and row["image"] in image_ids for row in rows
    )

    required = (
        "Status", "Running", "ExitCode", "OOMKilled",
        "StartedAt", "FinishedAt"
    )

    r["collector_state_field_coverage"] = {
        field: sum(
            type(row.get("state")) is dict
            and field in row["state"] for row in rows
        )
        for field in required
    }

    r["additional_state_coverage"] = {
        field: sum(
            field in reg["records"][key]["latest_observation"]
            for key in keys
        )
        for field in (
            "state", "exit_code", "oom_killed",
            "started_at", "finished_at"
        )
    }

    r["historical_adapter"] = "FIELD_MAPPING_REVIEW_REQUIRED"
    r["live_capture"] = "NOT_IMPLEMENTED"
    r["BASELINE_PRECHECK"] = "PASS_HISTORICAL_REFERENCE_ONLY"

    need(identity_ok, "HISTORICAL_IDENTITY_CONTRACT")

    r["overall"] = "DIAGNOSTIC_COMPLETE_REVIEW_REQUIRED"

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
        if key != "git_audit":
            print(key + ": " + json.dumps(value))
    print("Report path:", path)
    print("Report SHA256:", fingerprint)
    print("==================================")

sys.exit(0 if r["error"] == "NONE" else 1)