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
MAIN = "1d2c3c77549df329642ba97267a5a5dec5ef50c3"
CHECKPOINT = "1c1993f81c096a0dfaeba2efc909be48707d6a9c"
BRANCH = "checkpoint/2026-12-01-collector-v11-d4c"

r = {
    "stage": "D3.4-ADAPTER-D5-A",
    "standard": "1.6",
    "lessons_learned": "3.33",
    "registry": "1.57",
    "reviewed_main": MAIN,
    "checkpoint": CHECKPOINT,
    "python": sys.version.split()[0],
    "LL_PRECHECK": "PENDING",
    "LL_ERROR_RECORD": "NO_NEW_ERROR",
    "LL_RETEST": "NOT_EXECUTED",
    "BASELINE_PRECHECK": "PENDING",
    "BASELINE_UPDATE": "NO_CHANGE",
    "docker_commands": "NO",
    "database_writes": "NO",
    "f_drive_access": "NO",
    "baseline_approved": "NO",
    "live_capture": "NOT_IMPLEMENTED",
    "historical_config_match": "NOT_TESTED",
    "v1_release": "NO_GO",
    "overall": "REVIEW_REQUIRED",
    "error": "NONE"
}

out = None
audit = []
expected = {}
stage = "INITIALIZATION"

def need(ok, message):
    if not ok:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def safe(path):
    p = pathlib.Path(path)
    need(p.is_relative_to(ROOT), "PATH_OUTSIDE_ROOT")
    need(".." not in p.parts, "PATH_TRAVERSAL")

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
        timeout=90,
        check=False
    )

    audit.append({
        "argv": list(args),
        "exit_code": z.returncode,
        "stdout_sha256": sha(z.stdout),
        "stderr_sha256": sha(z.stderr),
        "stderr_present": bool(z.stderr)
    })

    need(z.returncode == 0, "GIT_FAILED:" + args[0])
    return z.stdout

def txt(*args):
    return git(*args).decode("utf-8").strip()

def unique_object(pairs):
    d = {}
    for k,v in pairs:
        need(k not in d, "DUPLICATE_JSON_KEY")
        d[k] = v
    return d

def load(raw):
    return json.loads(
        raw.decode("utf-8-sig"),
        object_pairs_hook=unique_object
    )

def write_new(path, data):
    p = safe(path)
    safe(p.parent).mkdir(parents=True, exist_ok=True)
    with p.open("xb") as f:
        f.write(data)

def save_json(path, value):
    write_new(
        path,
        (json.dumps(value, indent=2) + "\n").encode("utf-8")
    )

def verify_sources():
    return all(
        sha(safe(p).read_bytes()) == h
        for p,h in expected.items()
    )

try:
    need(sys.platform == "win32", "WINDOWS_REQUIRED")

    rid = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    rid += "_" + uuid.uuid4().hex[:8]

    out = safe(ROOT / "Testing" / "Runs" / ("CJ_V11_D5A_" + rid))
    out.mkdir(parents=True, exist_ok=False)

    r["run_id"] = rid

    own = safe(pathlib.Path(__file__))
    own_bytes = own.read_bytes()
    expected[own] = sha(own_bytes)

    r["source_path"] = str(own)
    r["source_sha256"] = sha(own_bytes)
    r["source_size"] = len(own_bytes)

    write_new(out / "Runner" / own.name, own_bytes)

    stage = "GIT_AND_DOCUMENT_PRECHECK"
    print("[1/6] Checking Git and reviewed documents...")

    need(txt("branch", "--show-current") == "main",
         "NOT_ON_MAIN")

    need(txt("status", "--porcelain", "-uno") == "",
         "TRACKED_CHANGES_PRESENT")

    origin = txt("remote", "get-url", "origin").lower()

    need(origin in (
        "https://github.com/ccczzzh/couplejudge",
        "https://github.com/ccczzzh/couplejudge.git"
    ), "UNEXPECTED_ORIGIN")

    need(txt("ls-remote", "origin", "refs/heads/main").split()[0]
         == MAIN, "REMOTE_MAIN_CHANGED")

    git("fetch", "--no-tags", "origin", "main")
    git("merge", "--ff-only", "--no-overwrite-ignore", MAIN)

    need(txt("rev-parse", "HEAD") == MAIN, "MAIN_MISMATCH")

    docs = {
        "TODOLIST.md":
            "df2ea71a617cf62565336fc6d33c5107584d0fbb",
        "docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md":
            "8d0aab15f4c6c6bef19ee0c46e7ddfe0a65caeaf",
        "docs/LESSONS_LEARNED.md":
            "9e074b4aaf1f547d25dacfe1be7f10697784ab15",
        "docs/BASELINE_REGISTRY.json":
            "09b950be2921287e01b0e3c37e16fdab5470e096",
        "docs/BTWN_Docker_Collector_V1_1_Layered_Baseline_Contract.md":
            "1e84db578908f5cbaee0cb9179a7b22b01a27e55"
    }

    for path,blob in docs.items():
        need(txt("rev-parse", MAIN + ":" + path) == blob,
             "DOCUMENT_BLOB_MISMATCH")

    reg = load(git("cat-file", "blob", docs["docs/BASELINE_REGISTRY.json"]))

    need(reg["version"] == "1.57", "REGISTRY_REVISION")
    need(reg["registry_id"] == "CJ-BASELINE-001", "REGISTRY_ID")

    policy = reg["docker_collector_v1_1"]
    need(policy["contract"] == "CJ-DOCKER-LAYERED-1.0",
         "CONTRACT_MISMATCH")

    need(policy["operational_baseline_approved"] is False,
         "UNEXPECTED_BASELINE_APPROVAL")

    r["LL_PRECHECK"] = "PASS_SCOPED"
    r["document_blobs"] = "5/5 PASS"
    r["git_sync"] = "PASS"

    records = reg["records"]
    candidate = policy["d4c"]

    stage = "CHECKPOINT_VERIFICATION"
    print("[2/6] Fetching exact checkpoint...")

    need(records[candidate["checkpoint_commit_key"]]["value"]
         == CHECKPOINT, "CHECKPOINT_PIN")

    need(records[candidate["checkpoint_branch_key"]]["value"]
         == BRANCH, "BRANCH_PIN")

    need(txt("ls-remote", "origin", "refs/heads/" + BRANCH).split()[0]
         == CHECKPOINT, "CHECKPOINT_CHANGED")

    git("fetch", "--no-tags", "origin", BRANCH)

    need(txt("rev-parse", "FETCH_HEAD") == CHECKPOINT,
         "CHECKPOINT_FETCH_MISMATCH")

    stage = "SOURCE_RECOVERY"
    print("[3/6] Verifying all source bytes...")

    allowed = {
        "CJ_Docker_Collector_v1.1_D4B": {
            "historical_adapter.py", "adapter_tests.py",
            "network_validator.py", "compare.py",
            "comparator_tests.py", "run_isolated.py",
            "SOURCE_SHA256.txt"
        },
        "CJ_Docker_Collector_v1.1_D4C": {
            "config_review.py", "config_tests.py",
            "run_d4c.py", "SOURCE_SHA256.txt"
        }
    }

    verified = []
    seen = set()

    for item in candidate["checkpoint_files"]:
        source = records[item["source_key"]]
        blob = records[item["blob_key"]]

        need(source["type"] in ("SCRIPT_SHA256", "MANIFEST_SHA256"),
             "SOURCE_PIN_TYPE")

        need(source["status"] == "REFERENCE_CURRENT_RECHECK_REQUIRED",
             "SOURCE_PIN_STATUS")

        need(blob["type"] == "GIT_BLOB", "BLOB_PIN_TYPE")
        need(blob["object"] == source["object"], "BLOB_OBJECT")

        need(re.fullmatch(r"[0-9a-f]{64}", source["value"]) is not None,
             "SOURCE_HASH_FORMAT")

        need(re.fullmatch(r"[0-9a-f]{40}", blob["value"]) is not None,
             "BLOB_HASH_FORMAT")

        rel = pathlib.PurePosixPath(source["object"])
        parts = rel.parts

        need(len(parts) == 4 and parts[:2] == ("Testing", "Scripts"),
             "SOURCE_PATH")

        need(parts[2] in allowed and parts[3] in allowed[parts[2]],
             "SOURCE_ALLOWLIST")

        need(str(rel) not in seen, "DUPLICATE_SOURCE")
        seen.add(str(rel))

        need(txt("rev-parse", CHECKPOINT + ":" + str(rel))
             == blob["value"], "CHECKPOINT_BLOB_MISMATCH")

        raw = git("cat-file", "blob", blob["value"])

        need(sha(raw) == source["value"], "SOURCE_SHA_MISMATCH")

        target = safe(ROOT / pathlib.Path(*parts))

        if target.exists():
            need(target.is_file() and sha(target.read_bytes())
                 == source["value"], "EXISTING_SOURCE_CONFLICT")

        verified.append((rel, target, raw, source["value"]))

    need(len(verified) == 11, "SOURCE_COUNT")

    r["remote_source_verification"] = "11/11 PASS"
    r["BASELINE_PRECHECK"] = "PASS_SCOPED_OFFLINE"

    stage_root = out / "VerifiedSources"
    recovered = []

    for rel,target,raw,h in verified:
        if not target.exists():
            write_new(target, raw)

        need(sha(safe(target).read_bytes()) == h, "LOCAL_SOURCE_HASH")

        isolated = stage_root / pathlib.Path(*rel.parts)
        write_new(isolated, raw)

        expected[target] = h
        expected[isolated] = h

        recovered.append({
            "path": str(rel),
            "size": len(raw),
            "sha256": h
        })

    r["source_recovery"] = "11/11 PASS"
    r["recovered_files"] = recovered

    bdir = stage_root / "Testing/Scripts/CJ_Docker_Collector_v1.1_D4B"
    cdir = stage_root / "Testing/Scripts/CJ_Docker_Collector_v1.1_D4C"

    stage = "WINDOWS_SYNTHETIC_REGRESSION"
    print("[4/6] Running 72 offline regression tests...")

    need(verify_sources(), "PRE_EXECUTION_SOURCE_DRIFT")

    code = (
        'import sys,runpy; '
        'sys.path[:0]=sys.argv[1:3]; '
        'sys.argv=sys.argv[3:]; '
        'runpy.run_path(sys.argv[0],run_name="__main__")'
    )

    argv = [
        sys.executable, "-I", "-B", "-c", code,
        str(cdir), str(bdir),
        str(cdir / "config_tests.py"),
        str(out / "Actual")
    ]

    r["synthetic_argv"] = argv

    save_json(out / "EXECUTION.json", r)

    z = subprocess.run(
        argv,
        cwd=str(cdir),
        capture_output=True,
        timeout=120,
        check=False
    )

    r["synthetic_exit_code"] = z.returncode

    write_new(out / "synthetic_stdout.txt", z.stdout)
    write_new(out / "synthetic_stderr.txt", z.stderr)

    result_path = safe(out / "Actual" / "RESULTS.json")
    result_raw = result_path.read_bytes()
    result = load(result_raw)

    r["synthetic_result_sha256"] = sha(result_raw)
    r["synthetic_result"] = result

    need(
        z.returncode == 0 and
        result["tests"] == result["passed"] == 72 and
        result["errors"] == result["failures"] == result["skipped"] == 0,
        "WINDOWS_SYNTHETIC_GATE"
    )

    need(verify_sources(), "POST_TEST_SOURCE_DRIFT")
    r["windows_synthetic"] = "72/72 PASS"

    stage = "REAL_HISTORICAL_REPORT"
    print("[5/6] Adapting verified historical report...")

    pin = records["R1_1_INSPECT_FIELDS_REPORT"]

    need(pin["type"] == "REPORT_SHA256" and
         pin["status"] == "REFERENCE_CURRENT_RECHECK_REQUIRED",
         "HISTORICAL_PIN")

    path = safe(ROOT / pin["object"])
    historical_raw = path.read_bytes()

    need(sha(historical_raw) == pin["value"],
         "HISTORICAL_REPORT_HASH")

    r["historical_report_sha256"] = sha(historical_raw)
    r["historical_report_hash"] = "PASS"

    original = load(historical_raw)
    rows = original["CONTAINERS"]

    need(type(rows) is list and len(rows) == 14,
         "HISTORICAL_COUNT")

    need(all(type(row) is dict for row in rows),
         "HISTORICAL_ROW_SCHEMA")

    def element_types(field):
        return dict(Counter(
            type(value).__name__
            for row in rows
            if type(row.get(field)) is list
            for value in row[field]
        ))

    r["historical_mapping_diagnostic"] = {
        "listed_state_matches": sum(
            row.get("listed_state") == row.get("state")
            for row in rows
        ),
        "network_count_decimal_strings": sum(
            type(row.get("network_count")) is str
            and re.fullmatch(r"[0-9]+", row["network_count"]) is not None
            for row in rows
        ),
        "configured_port_element_types":
            element_types("configured_ports"),
        "runtime_port_element_types":
            element_types("runtime_ports"),
        "mysql_tmpfs_true": sum(
            row.get("mysql_tmpfs") is True for row in rows
        ),
        "historical_mount_types_string_count": sum(
            type(row.get("mount_types")) is str for row in rows
        )
    }

    save_json(
        out / "HISTORICAL_MAPPING_DIAGNOSTIC.json",
        r["historical_mapping_diagnostic"]
    )

    need(verify_sources(), "PRE_ADAPTER_SOURCE_DRIFT")

    sys.path.insert(0, str(bdir))

    import historical_adapter as adapter

    need(
        pathlib.Path(adapter.__file__) == bdir / "historical_adapter.py",
        "ADAPTER_IMPORT_PATH"
    )

    model = adapter.adapt(historical_raw, reg, "1.57")

    coverage = adapter.coverage(model)

    need(len(model["L1"]) == len(model["L2"]) == 17,
         "ADAPTER_IDENTITY_COUNT")

    need(len(model["image_ids"]) == 5, "ADAPTER_IMAGE_COUNT")

    need(model["operational_baseline_approved"] is False and
         model["execution_authorized"] is False,
         "UNEXPECTED_PROMOTION")

    need(coverage == {
        "Status": 17,
        "Running": 0,
        "ExitCode": 3,
        "OOMKilled": 3,
        "StartedAt": 2,
        "FinishedAt": 2
    }, "HISTORICAL_COVERAGE_CHANGED")

    r["real_historical_adapter"] = "PASS_SCOPED"
    r["adapted_containers"] = 17
    r["adapted_images"] = 5
    r["observed_state_fields"] = coverage
    r["unknown_state_fields"] = {
        k: 17-v for k,v in coverage.items()
    }

    r["historical_attribute_mapping"] = "DIAGNOSTIC_ONLY"
    r["earlier_preflight_observation"] = "SEPARATE_MAPPING_PENDING"

    stage = "FINAL_VERIFICATION"
    print("[6/6] Checking evidence and source integrity...")

    need(verify_sources(), "FINAL_SOURCE_DRIFT")
    need(sha(safe(path).read_bytes()) == pin["value"],
         "HISTORICAL_REPORT_CHANGED")

    r["sources_unchanged"] = True
    r["historical_report_unchanged"] = True

    r["unverified_gates"] = candidate["unverified_gates"]
    r["LL_RETEST"] = "PASS_SCOPED"
    r["overall"] = "PASS_SCOPED_OFFLINE"

except Exception as exc:
    r["failed_stage"] = stage
    r["error_type"] = type(exc).__name__

    message = str(exc)

    # Only output structured diagnostic codes.
    if re.fullmatch(r"[A-Z0-9_:.-]+", message):
        r["error"] = message
    else:
        r["error"] = "DETAIL_REVIEW_REQUIRED"

    r["LL_ERROR_RECORD"] = "PENDING_SYNC"
    r["overall"] = "REVIEW_REQUIRED"

finally:
    r["git_audit"] = audit

    report_path = "NOT_SAVED"
    report_hash = "NOT_SAVED"

    if out:
        try:
            p = out / "FINAL_RESULTS.json"
            save_json(p, r)
            report_path = str(p)
            report_hash = sha(p.read_bytes())

        except Exception:
            r["report_error"] = "REPORT_SAVE_FAILED"
            r["overall"] = "REVIEW_REQUIRED"
            r["LL_ERROR_RECORD"] = "PENDING_SYNC"

    print("\n========== FINAL REPORT ==========")

    for key,value in r.items():
        if key not in ("git_audit", "recovered_files", "synthetic_argv"):
            print(key + ": " + json.dumps(value))

    print("Report path:", report_path)
    print("Report SHA256:", report_hash)
    print("==================================")

sys.exit(0 if r["overall"] == "PASS_SCOPED_OFFLINE" else 1)