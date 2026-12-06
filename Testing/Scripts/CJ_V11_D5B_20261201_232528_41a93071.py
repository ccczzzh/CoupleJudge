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
MAIN = "9767e03140832ef1ca635e4c213825beeb8d4774"

r = {
    "stage": "D3.4-ADAPTER-D5-B",
    "standard": "1.6",
    "lessons_learned": "3.34",
    "registry": "1.58",
    "reviewed_main": MAIN,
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

def need(ok, code):
    if not ok:
        raise ValueError(code)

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
        "stderr_sha256": sha(z.stderr)
    })
    need(z.returncode == 0, "GIT_FAILED:" + args[0])
    return z.stdout

def txt(*args):
    return git(*args).decode("utf-8").strip()

def unique(pairs):
    d = {}
    for k,v in pairs:
        need(k not in d, "DUPLICATE_JSON_KEY")
        d[k] = v
    return d

def invalid_constant(value):
    raise ValueError("NONFINITE_JSON")

def load(raw):
    return json.loads(
        raw.decode("utf-8-sig"),
        object_pairs_hook=unique,
        parse_constant=invalid_constant
    )

def write_new(path, data):
    p = safe(path)
    safe(p.parent).mkdir(parents=True, exist_ok=True)
    with p.open("xb") as f:
        f.write(data)

def save_json(path, data):
    write_new(
        path,
        (json.dumps(data, indent=2) + "\n").encode("utf-8")
    )

def verify_sources():
    return all(
        sha(safe(p).read_bytes()) == h
        for p,h in expected.items()
    )

def full_id(value):
    return (
        type(value) is str and
        re.fullmatch(r"[0-9a-f]{64}", value) is not None
    )

try:
    need(sys.platform == "win32", "WINDOWS_REQUIRED")

    rid = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    rid += "_" + uuid.uuid4().hex[:8]

    out = safe(ROOT / "Testing" / "Runs" / ("CJ_V11_D5B_" + rid))
    out.mkdir(parents=True, exist_ok=False)

    own = safe(pathlib.Path(__file__))
    raw = own.read_bytes()
    expected[own] = sha(raw)

    r.update(
        run_id=rid,
        source_path=str(own),
        source_sha256=sha(raw),
        source_size=len(raw)
    )

    write_new(out / "Runner" / own.name, raw)

    stage = "GIT_DOCUMENT_PRECHECK"
    print("[1/6] Checking Git and reviewed documents...")

    need(txt("branch", "--show-current") == "main",
         "NOT_ON_MAIN")
    need(txt("status", "--porcelain", "-uno") == "",
         "TRACKED_CHANGES_PRESENT")

    need(txt("remote", "get-url", "origin").lower() in (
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
            "7203cac2ef2bbbfae8c2b41430b3aa33ccef5852",
        "docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md":
            "8d0aab15f4c6c6bef19ee0c46e7ddfe0a65caeaf",
        "docs/LESSONS_LEARNED.md":
            "79e4ad0ef827d6b9353d6ebb88e8b9c4b19e0b06",
        "docs/BASELINE_REGISTRY.json":
            "309030be58b3e3a09e1421e0a138b26e180f7369",
        "docs/BTWN_Docker_Collector_V1_1_Layered_Baseline_Contract.md":
            "1e84db578908f5cbaee0cb9179a7b22b01a27e55"
    }

    for path,blob in docs.items():
        need(txt("rev-parse", MAIN + ":" + path) == blob,
             "DOCUMENT_BLOB_MISMATCH")

    reg = load(git(
        "cat-file", "blob", docs["docs/BASELINE_REGISTRY.json"]
    ))

    need(reg["registry_id"] == "CJ-BASELINE-001" and
         reg["version"] == "1.58", "REGISTRY_REVISION")

    policy = reg["docker_collector_v1_1"]

    need(policy["contract"] == "CJ-DOCKER-LAYERED-1.0" and
         policy["operational_baseline_approved"] is False,
         "POLICY_CONTRACT")

    records = reg["records"]

    r["document_blobs"] = "5/5 PASS"
    r["git_sync"] = "PASS"
    r["LL_PRECHECK"] = "PASS_SCOPED"

    def read_pin(key, allowed_types, path_override=None,
                 historical=False):
        rec = records[key]

        need(rec["type"] in allowed_types, "PIN_TYPE:" + key)

        statuses = {"REFERENCE_CURRENT_RECHECK_REQUIRED"}
        if historical:
            statuses.add("HISTORICAL_REFERENCE")

        need(rec["status"] in statuses, "PIN_STATUS:" + key)
        need(full_id(rec["value"]), "PIN_FORMAT:" + key)

        path = safe(ROOT / (
            path_override if path_override else rec["object"]
        ))
        data = path.read_bytes()

        need(sha(data) == rec["value"], "PIN_HASH:" + key)

        expected[path] = rec["value"]
        return path,data

    stage = "SOURCE_AND_EVIDENCE_VERIFICATION"
    print("[2/6] Verifying V1.0 and V1.1 source hashes...")

    old_keys = [
        "CJ_DOCKER_COLLECTOR_V1_CORE",
        "CJ_DOCKER_COLLECTOR_V1_TESTS",
        "CJ_DOCKER_COLLECTOR_V1_LAUNCHER",
        "CJ_DOCKER_COLLECTOR_V1_MANIFEST",
        "CJ_NET_VALIDATOR_V1_CORE"
    ]

    isolated_root = out / "VerifiedSources"
    local_copies = []

    for key in old_keys:
        path,data = read_pin(
            key, {"SCRIPT_SHA256", "MANIFEST_SHA256"}
        )

        rel = path.relative_to(ROOT)
        target = isolated_root / rel

        write_new(target, data)
        expected[target] = sha(data)

        local_copies.append({
            "key": key,
            "path": str(rel),
            "sha256": sha(data),
            "size": len(data)
        })

    r["v1_0_source_hashes"] = "5/5 PASS"

    new_keys = [
        item["source_key"]
        for item in policy["d4c"]["checkpoint_files"]
    ]

    need(len(new_keys) == len(set(new_keys)) == 11,
         "V11_SOURCE_COUNT")

    for key in new_keys:
        read_pin(key, {"SCRIPT_SHA256", "MANIFEST_SHA256"})

    r["v1_1_source_hashes"] = "11/11 PASS"

    d5a = policy["d5a"]

    read_pin(d5a["runner_key"], {"SCRIPT_SHA256"})

    prior_reports = {}

    for key in d5a["report_keys"]:
        path,data = read_pin(key, {"REPORT_SHA256"})
        prior_reports[path.name] = load(data)

    previous = prior_reports["FINAL_RESULTS.json"]

    need(previous["overall"] == "PASS_SCOPED_OFFLINE" and
         previous["windows_synthetic"] == "72/72 PASS" and
         previous["real_historical_adapter"] == "PASS_SCOPED",
         "D5A_REPORT_GATE")

    need(prior_reports["RESULTS.json"]["passed"] == 72,
         "D5A_INNER_REPORT")

    r["d5a_evidence"] = "3/3 PASS"
    r["v1_1_previous_tests"] = "72/72 VERIFIED_PRIOR_RESULT"

    save_json(out / "SOURCE_REFERENCES.json", local_copies)

    r["BASELINE_PRECHECK"] = "PASS_SCOPED_OFFLINE"

    stage = "V1_0_REPLAY_REGRESSION"
    print("[3/6] Running original V1.0 replay tests...")

    old_dir = isolated_root / "Testing/Scripts/CJ_Docker_Collector_v1.0"

    manifest = load(
        (old_dir / "SOURCE_SHA256.json").read_bytes()
    )

    manifest_expected = {
        "collector.py": records[old_keys[0]]["value"],
        "offline_tests.py": records[old_keys[1]]["value"],
        "run_offline.py": records[old_keys[2]]["value"],
        "network_validator.py": records[old_keys[4]]["value"]
    }

    need(manifest == manifest_expected, "V10_MANIFEST_MISMATCH")

    argv = [
        sys.executable, "-I", "-B",
        str(old_dir / "offline_tests.py"),
        str(out / "ActualV10")
    ]

    r["v1_0_argv"] = argv

    save_json(out / "EXECUTION.json", r)

    need(verify_sources(), "PRE_EXECUTION_SOURCE_DRIFT")

    z = subprocess.run(
        argv,
        cwd=str(old_dir),
        capture_output=True,
        timeout=120,
        check=False
    )

    r["v1_0_exit_code"] = z.returncode

    write_new(out / "v1_0_stdout.txt", z.stdout)
    write_new(out / "v1_0_stderr.txt", z.stderr)

    result_raw = safe(
        out / "ActualV10" / "RESULTS.json"
    ).read_bytes()

    result = load(result_raw)

    r["v1_0_result"] = result
    r["v1_0_result_sha256"] = sha(result_raw)

    need(
        z.returncode == 0 and
        result["tests"] == result["passed"] == 30 and
        result["failures"] == result["errors"] == result["skipped"] == 0,
        "V10_REPLAY_GATE"
    )

    need(verify_sources(), "POST_TEST_SOURCE_DRIFT")

    r["v1_0_regression"] = "30/30 PASS"

    stage = "HISTORICAL_ATTRIBUTE_MAPPING"
    print("[4/6] Reviewing exact historical attribute schema...")

    path,raw = read_pin(
        "R1_1_INSPECT_FIELDS_REPORT",
        {"REPORT_SHA256"}
    )

    doc = load(raw)
    rows = doc["CONTAINERS"]

    need(type(rows) is list and len(rows) == 14,
         "HISTORICAL_COUNT")

    ids = {row["id"] for row in rows}

    need(len(ids) == 14 and all(full_id(i) for i in ids),
         "HISTORICAL_IDS")

    need(doc["FIELD_ERRORS"] == [], "HISTORICAL_ERRORS")

    def port_schema(field):
        counts = Counter()
        for row in rows:
            need(type(row[field]) is list, "PORT_ARRAY")
            for item in row[field]:
                need(type(item) is dict, "PORT_ELEMENT")
                signature = tuple(sorted(
                    (k, type(v).__name__)
                    for k,v in item.items()
                ))
                counts[signature] += 1

        return [
            {
                "fields": dict(signature),
                "count": count
            }
            for signature,count in counts.items()
        ]

    mapping = {
        "configured_port_schema": port_schema("configured_ports"),
        "runtime_port_schema": port_schema("runtime_ports"),
        "network_count_values": {},
        "mount_type_formats": {},
        "mysql_tmpfs_boolean_count": 0
    }

    net_counts = Counter()
    mount_formats = Counter()
    normalized = []

    allowed_mount_tokens = {"bind", "volume", "tmpfs", "npipe", "cluster"}

    for row in rows:
        nc = row["network_count"]

        need(type(nc) is str and
             re.fullmatch(r"[0-9]+", nc) is not None,
             "NETWORK_COUNT_FORMAT")

        count = int(nc)
        net_counts[str(count)] += 1

        mt = row["mount_types"]
        need(type(mt) is str, "MOUNT_TYPE_FORMAT")

        # Diagnose representation; do not assert a semantic mapping.
        tokens = re.split(r"[,;\s]+", mt.strip()) if mt.strip() else []

        if mt == "":
            mount_formats["EMPTY_STRING"] += 1
        elif tokens and all(t in allowed_mount_tokens for t in tokens):
            mount_formats["RECOGNIZED_TOKEN_STRING"] += 1
        else:
            mount_formats["UNREVIEWED_STRING_FORMAT"] += 1

        need(type(row["mysql_tmpfs"]) is bool, "TMPFS_TYPE")
        mapping["mysql_tmpfs_boolean_count"] += 1

        normalized.append({
            "id": row["id"],
            "source_key": "R1_1_INSPECT_FIELDS_REPORT",
            "source_sha256": sha(raw),
            "network_count_decimal": count,
            "mysql_tmpfs": row["mysql_tmpfs"],
            "port_mapping": "REVIEW_REQUIRED",
            "mount_mapping": "REVIEW_REQUIRED"
        })

    mapping["network_count_values"] = dict(net_counts)
    mapping["mount_type_formats"] = dict(mount_formats)

    save_json(out / "HISTORICAL_ATTRIBUTE_CANDIDATE.json", normalized)
    save_json(out / "HISTORICAL_ATTRIBUTE_SCHEMA.json", mapping)

    r["historical_report_hash"] = "PASS"
    r["historical_mapping_diagnostic"] = mapping
    r["network_count_conversion"] = "14/14 PASS"
    r["historical_attribute_mapping"] = "PARTIAL_CANDIDATE_ONLY"

    stage = "EARLIER_PREFLIGHT_OBSERVATIONS"
    print("[5/6] Preserving separate PREFLIGHT observations...")

    preflight_path = (
        "Testing/Reports/"
        "RECOVERY_R1_1_PREFLIGHT_20261128_203351_c3414c7d.json"
    )

    p,preflight_raw = read_pin(
        "R1_1_PREFLIGHT_REPORT",
        {"REPORT_SHA256"},
        path_override=preflight_path,
        historical=True
    )

    preflight = load(preflight_raw)
    observations = []

    def walk(node, location=()):
        if type(node) is list:
            for index,item in enumerate(node):
                walk(item, location + (index,))

        elif type(node) is dict:
            ident = node.get("Id", node.get("id"))

            if full_id(ident) and ident in ids:
                state = node.get("State", node.get("state"))
                fields = []

                if type(state) is dict and type(state.get("Running")) is bool:
                    fields.append(("State.Running", state["Running"]))

                if type(node.get("running")) is bool:
                    fields.append(("running", node["running"]))

                for field,value in fields:
                    observations.append({
                        "id": ident,
                        "field": field,
                        "value": value,
                        "location": list(location),
                        "source_key": "R1_1_PREFLIGHT_REPORT",
                        "source_sha256": sha(preflight_raw),
                        "observation": "2026-11-28 PREFLIGHT",
                        "scope": "SEPARATE_EARLIER_OBSERVATION"
                    })

            for key,value in node.items():
                if type(value) in (dict,list):
                    walk(value, location + (key,))

    walk(preflight)

    grouped = {}

    for obs in observations:
        grouped.setdefault(obs["id"], set()).add(obs["value"])

    need(len(grouped) == 2, "PREFLIGHT_MATCHED_ID_COUNT")
    need(all(len(values) == 1 for values in grouped.values()),
         "PREFLIGHT_RUNNING_CONFLICT")

    save_json(
        out / "EARLIER_PREFLIGHT_OBSERVATIONS.json",
        observations
    )

    r["preflight_report_hash"] = "PASS"
    r["preflight_matched_ids"] = len(grouped)
    r["preflight_observation_entries"] = len(observations)
    r["preflight_running_distribution"] = dict(Counter(
        str(next(iter(values))) for values in grouped.values()
    ))
    r["preflight_observation_mapping"] = "PASS_SCOPED_SEPARATE"
    r["cross_timestamp_merge"] = "NO"

    stage = "FINAL_VERIFICATION"
    print("[6/6] Verifying sources and final evidence...")

    need(verify_sources(), "FINAL_SOURCE_OR_EVIDENCE_DRIFT")

    r["sources_and_inputs_unchanged"] = True

    r["unverified_gates"] = policy["d4c"]["unverified_gates"]

    r["LL_RETEST"] = "PASS_SCOPED"
    r["overall"] = "PASS_SCOPED_OFFLINE"

except Exception as exc:
    r["failed_stage"] = stage
    r["error_type"] = type(exc).__name__

    message = str(exc)

    r["error"] = (
        message
        if re.fullmatch(r"[A-Z0-9_:.-]+", message)
        else "DETAIL_REVIEW_REQUIRED"
    )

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
            r["LL_ERROR_RECORD"] = "PENDING_SYNC"
            r["overall"] = "REVIEW_REQUIRED"

    print("\n========== FINAL REPORT ==========")

    for key,value in r.items():
        if key not in ("git_audit", "v1_0_argv"):
            print(key + ": " + json.dumps(value))

    print("Report path:", report_path)
    print("Report SHA256:", report_hash)
    print("==================================")

sys.exit(0 if r["overall"] == "PASS_SCOPED_OFFLINE" else 1)