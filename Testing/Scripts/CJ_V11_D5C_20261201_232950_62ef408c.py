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
MAIN = "da6387678209c9eee3e07e8cebad82897e62c899"

r = {
    "stage": "D3.4-ADAPTER-D5-C",
    "standard": "1.6",
    "lessons_learned": "3.35",
    "registry": "1.59",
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
verified = {}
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
        if x.exists() or x.is_symlink():
            attrs = getattr(x.lstat(), "st_file_attributes", 0)
            need(not x.is_symlink() and not attrs & 1024,
                 "PATH_REDIRECTED")
    return p

def unique(pairs):
    d = {}
    for k,v in pairs:
        need(k not in d, "DUPLICATE_JSON_KEY")
        d[k] = v
    return d

def reject_constant(value):
    raise ValueError("NONFINITE_JSON")

def load(raw):
    return json.loads(
        raw.decode("utf-8-sig"),
        object_pairs_hook=unique,
        parse_constant=reject_constant
    )

def canonical(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=True,
        separators=(",", ":"), allow_nan=False
    )

def read(path, expected_hash=None):
    p = safe(path)
    need(p.is_file(), "EXPECTED_FILE_MISSING")
    need(p.stat().st_size <= 20*1024*1024, "FILE_SIZE_LIMIT")

    raw = p.read_bytes()
    h = sha(raw)

    if expected_hash is not None:
        need(h == expected_hash, "INPUT_HASH_MISMATCH")

    verified[p] = h
    return raw

def save(path, value):
    p = safe(path)
    with p.open("xb") as f:
        f.write(
            (json.dumps(value, indent=2) + "\n").encode("utf-8")
        )
    return sha(p.read_bytes())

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

def full_id(value):
    return (
        type(value) is str and
        re.fullmatch(r"[0-9a-f]{64}", value) is not None
    )

MOUNT_TYPES = {"bind", "volume", "tmpfs", "npipe", "cluster"}

def classify_mount(value):
    need(type(value) is str, "MOUNT_TYPE_FORMAT")

    if value == "":
        return "EMPTY_STRING", []

    try:
        decoded = load(value.encode("utf-8"))
    except ValueError:
        decoded = None

    if type(decoded) is list:
        if all(type(x) is str and x in MOUNT_TYPES for x in decoded):
            return "JSON_TYPE_ARRAY", decoded
        if all(
            type(x) is dict and
            type(x.get("Type")) is str and
            x["Type"] in MOUNT_TYPES
            for x in decoded
        ):
            return "JSON_OBJECT_ARRAY", [x["Type"] for x in decoded]
        return "JSON_ARRAY_UNREVIEWED", None

    if type(decoded) is str and decoded in MOUNT_TYPES:
        return "JSON_TYPE_STRING", [decoded]

    tokens = re.split(r"[,;\s]+", value.strip())

    if tokens and all(x in MOUNT_TYPES for x in tokens):
        return "TOKEN_STRING", tokens

    return "UNKNOWN_REPRESENTATION", None

def port_format(value, container):
    need(type(value) is str, "PORT_VALUE_TYPE")

    pattern = (
        r"([0-9]+)(?:/(tcp|udp|sctp))?"
        if container else r"([0-9]+)"
    )

    m = re.fullmatch(pattern, value)

    if not m or len(m.group(1)) > 5:
        return "UNKNOWN_FORMAT"

    if not 1 <= int(m.group(1)) <= 65535:
        return "OUT_OF_RANGE"

    if container and m.group(2):
        return "NUMBER_WITH_PROTOCOL_" + m.group(2).upper()

    return "DECIMAL_PORT"

try:
    need(sys.platform == "win32", "WINDOWS_REQUIRED")

    rid = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    rid += "_" + uuid.uuid4().hex[:8]

    out = safe(ROOT / "Testing" / "Runs" / ("CJ_V11_D5C_" + rid))
    out.mkdir(parents=True, exist_ok=False)

    own = safe(pathlib.Path(__file__))
    own_raw = read(own)

    r.update(
        run_id=rid,
        source_path=str(own),
        source_sha256=sha(own_raw),
        source_size=len(own_raw)
    )

    with (out / own.name).open("xb") as f:
        f.write(own_raw)

    stage = "DOCUMENT_PRECHECK"

    need(txt("branch", "--show-current") == "main", "NOT_ON_MAIN")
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
            "f5d348effc01fce90ea79137e12f6c924513e376",
        "docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md":
            "8d0aab15f4c6c6bef19ee0c46e7ddfe0a65caeaf",
        "docs/LESSONS_LEARNED.md":
            "26cd8f49609092e98b9320a96eb7ad89b7247cd5",
        "docs/BASELINE_REGISTRY.json":
            "8bcc9c7c4ea7f21f03a682940e682105b7a4b954",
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
         reg["version"] == "1.59", "REGISTRY_REVISION")

    policy = reg["docker_collector_v1_1"]

    need(policy["contract"] == "CJ-DOCKER-LAYERED-1.0" and
         policy["operational_baseline_approved"] is False,
         "POLICY_CONTRACT")

    records = reg["records"]
    previous = policy["d5b"]

    r["document_blobs"] = "5/5 PASS"
    r["git_sync"] = "PASS"
    r["LL_PRECHECK"] = "PASS_SCOPED"

    def pinned(key, kind, override=None, historical=False):
        rec = records[key]
        statuses = {"REFERENCE_CURRENT_RECHECK_REQUIRED"}

        if historical:
            statuses.add("HISTORICAL_REFERENCE")

        need(rec["type"] == kind, "PIN_TYPE:" + key)
        need(rec["status"] in statuses, "PIN_STATUS:" + key)
        need(full_id(rec["value"]), "PIN_FORMAT:" + key)

        return read(ROOT / (override or rec["object"]), rec["value"])

    stage = "ORIGINAL_EVIDENCE"

    pinned(previous["runner_key"], "SCRIPT_SHA256")

    prior = load(pinned(
        "CJ_DOCKER_COLLECTOR_V11_D5B_REPORT", "REPORT_SHA256"
    ))

    need(prior["overall"] == "PASS_SCOPED_OFFLINE" and
         prior["v1_0_regression"] == "30/30 PASS",
         "D5B_PRIOR_RESULT")

    inner = load(pinned(
        "CJ_DOCKER_COLLECTOR_V11_D5B_V10_INNER_REPORT",
        "REPORT_SHA256"
    ))

    need(inner["tests"] == inner["passed"] == 30,
         "D5B_INNER_RESULT")

    original_raw = pinned(
        "R1_1_INSPECT_FIELDS_REPORT", "REPORT_SHA256"
    )

    preflight_raw = pinned(
        "R1_1_PREFLIGHT_REPORT", "REPORT_SHA256",
        override=(
            "Testing/Reports/"
            "RECOVERY_R1_1_PREFLIGHT_20261128_203351_c3414c7d.json"
        ),
        historical=True
    )

    doc = load(original_raw)
    rows = doc["CONTAINERS"]

    need(type(rows) is list and len(rows) == 14,
         "HISTORICAL_COUNT")
    need(doc["FIELD_ERRORS"] == [], "HISTORICAL_ERRORS")

    ids = {row["id"] for row in rows}

    need(len(ids) == 14 and all(full_id(i) for i in ids),
         "HISTORICAL_IDS")

    r["original_historical_reports"] = "2/2 PASS"
    r["d5b_evidence"] = "3/3 PASS"
    r["BASELINE_PRECHECK"] = "PASS_HISTORICAL_REFERENCE_ONLY"

    stage = "FORMAT_DIAGNOSTICS"

    fixtures = [
        ("", ("EMPTY_STRING", [])),
        ('["volume","bind"]', ("JSON_TYPE_ARRAY", ["volume","bind"])),
        ('[{"Type":"tmpfs"}]', ("JSON_OBJECT_ARRAY", ["tmpfs"])),
        ("volume,bind", ("TOKEN_STRING", ["volume","bind"])),
        ("unrecognized", ("UNKNOWN_REPRESENTATION", None))
    ]

    for value,answer in fixtures:
        need(classify_mount(value) == answer, "MOUNT_FIXTURE")

    need(port_format("443/tcp", True) ==
         "NUMBER_WITH_PROTOCOL_TCP", "PORT_FIXTURE_PROTOCOL")
    need(port_format("65536", False) ==
         "OUT_OF_RANGE", "PORT_FIXTURE_RANGE")

    r["format_fixtures"] = "7/7 PASS"

    mount_formats = Counter()
    mount_tokens = Counter()
    old_mount_formats = Counter()
    network_counts = Counter()
    port_results = {}
    normalized = []

    for row in rows:
        mount = row["mount_types"]
        fmt,tokens = classify_mount(mount)
        mount_formats[fmt] += 1

        if tokens is not None:
            mount_tokens.update(tokens)

        if mount == "":
            old_mount_formats["EMPTY_STRING"] += 1
        elif mount.strip() and all(
            x in MOUNT_TYPES
            for x in re.split(r"[,;\s]+", mount.strip())
        ):
            old_mount_formats["RECOGNIZED_TOKEN_STRING"] += 1
        else:
            old_mount_formats["UNREVIEWED_STRING_FORMAT"] += 1

        nc = row["network_count"]

        need(type(nc) is str and
             re.fullmatch(r"[0-9]+", nc) is not None,
             "NETWORK_COUNT_FORMAT")

        need(type(row["mysql_tmpfs"]) is bool, "TMPFS_TYPE")

        network_counts[str(int(nc))] += 1

        normalized.append({
            "id": row["id"],
            "source_key": "R1_1_INSPECT_FIELDS_REPORT",
            "source_sha256": sha(original_raw),
            "network_count_decimal": int(nc),
            "mysql_tmpfs": row["mysql_tmpfs"],
            "port_mapping": "REVIEW_REQUIRED",
            "mount_mapping": "REVIEW_REQUIRED"
        })

    old_schema = {}

    for field in ("configured_ports", "runtime_ports"):
        signatures = Counter()
        cp = Counter()
        hp = Counter()
        loopback = Counter()

        for row in rows:
            need(type(row[field]) is list, "PORT_ARRAY")

            for item in row[field]:
                need(type(item) is dict and set(item) == {
                    "container_port", "host_port", "loopback_only"
                }, "PORT_OBJECT_SCHEMA")

                need(type(item["loopback_only"]) is bool,
                     "PORT_LOOPBACK_TYPE")

                cp[port_format(item["container_port"], True)] += 1
                hp[port_format(item["host_port"], False)] += 1
                loopback[str(item["loopback_only"])] += 1

                signature = tuple(sorted(
                    (k,type(v).__name__) for k,v in item.items()
                ))

                signatures[signature] += 1

        old_schema[field.replace("_ports", "_port_schema")] = [
            {"fields":dict(s), "count":c}
            for s,c in signatures.items()
        ]

        port_results[field] = {
            "container_port_formats":dict(cp),
            "host_port_formats":dict(hp),
            "loopback_distribution":dict(loopback)
        }

    r["mount_representation"] = dict(mount_formats)
    r["recognized_mount_type_tokens"] = dict(mount_tokens)
    r["port_value_formats"] = port_results
    r["network_count_distribution"] = dict(network_counts)

    old_schema.update({
        "network_count_values":dict(network_counts),
        "mount_type_formats":dict(old_mount_formats),
        "mysql_tmpfs_boolean_count":14
    })

    stage = "DERIVED_EVIDENCE_RECONCILIATION"

    observations = []

    def walk(node,location=()):
        if type(node) is list:
            for index,item in enumerate(node):
                walk(item,location+(index,))

        elif type(node) is dict:
            ident = node.get("Id",node.get("id"))

            if full_id(ident) and ident in ids:
                state = node.get("State",node.get("state"))
                fields = []

                if type(state) is dict and type(state.get("Running")) is bool:
                    fields.append(("State.Running",state["Running"]))

                if type(node.get("running")) is bool:
                    fields.append(("running",node["running"]))

                for field,value in fields:
                    observations.append({
                        "id":ident,
                        "field":field,
                        "value":value,
                        "location":list(location),
                        "source_key":"R1_1_PREFLIGHT_REPORT",
                        "source_sha256":sha(preflight_raw),
                        "observation":"2026-11-28 PREFLIGHT",
                        "scope":"SEPARATE_EARLIER_OBSERVATION"
                    })

            for key,value in node.items():
                if type(value) in (list,dict):
                    walk(value,location+(key,))

    walk(load(preflight_raw))

    need(len(observations) == 2 and
         len({x["id"] for x in observations}) == 2,
         "PREFLIGHT_OBSERVATION_COUNT")

    expected_files = {
        "HISTORICAL_ATTRIBUTE_CANDIDATE.json":normalized,
        "HISTORICAL_ATTRIBUTE_SCHEMA.json":old_schema,
        "EARLIER_PREFLIGHT_OBSERVATIONS.json":observations
    }

    artifacts = previous["additional_local_artifacts"]["paths"]
    need(len(artifacts) == 3, "DERIVED_FILE_COUNT")

    results = []
    seen = set()

    for relative in artifacts:
        p = safe(ROOT / relative)

        need(p.name in expected_files and p.name not in seen,
             "DERIVED_FILE_NAME")

        seen.add(p.name)

        raw = read(p)

        need(
            canonical(load(raw)) ==
            canonical(expected_files[p.name]),
            "DERIVED_CONTENT_MISMATCH"
        )

        results.append({
            "path":relative,
            "sha256":sha(raw),
            "size":len(raw),
            "content_reconciliation":"PASS"
        })

    r["derived_files"] = results
    r["derived_content_reconciliation"] = "3/3 PASS"
    r["preflight_observations"] = "2/2 PASS_SCOPED"
    r["cross_timestamp_merge"] = "NO"
    r["historical_attribute_mapping"] = "FORMAT_DIAGNOSTIC_ONLY"
    r["semantic_mapping_approved"] = "NO"

    stage = "FINAL_VERIFICATION"

    need(all(sha(safe(p).read_bytes()) == h
             for p,h in verified.items()),
         "SOURCE_OR_EVIDENCE_DRIFT")

    r["sources_and_inputs_unchanged"] = True
    r["previous_regression_tests_rerun"] = "NO"
    r["unverified_gates"] = policy["d4c"]["unverified_gates"]
    r["LL_RETEST"] = "PASS_SCOPED_DIAGNOSTIC"
    r["overall"] = "DIAGNOSTIC_COMPLETE_REVIEW_REQUIRED"

except Exception as exc:
    r["failed_stage"] = stage
    r["error_type"] = type(exc).__name__
    message = str(exc)

    r["error"] = (
        message if re.fullmatch(r"[A-Z0-9_:.-]+",message)
        else "DETAIL_REVIEW_REQUIRED"
    )

    r["LL_ERROR_RECORD"] = "PENDING_SYNC"
    r["overall"] = "REVIEW_REQUIRED"

finally:
    r["git_audit"] = audit
    r["verified_inputs"] = [
        {"path":str(p.relative_to(ROOT)),"sha256":h}
        for p,h in verified.items()
    ]

    report_path = "NOT_SAVED"
    report_hash = "NOT_SAVED"

    if out:
        try:
            p = out / "FINAL_RESULTS.json"
            report_hash = save(p,r)
            report_path = str(p)
        except Exception:
            r["report_error"] = "REPORT_SAVE_FAILED"
            r["overall"] = "REVIEW_REQUIRED"
            r["LL_ERROR_RECORD"] = "PENDING_SYNC"

    print("========== FINAL REPORT ==========")

    for key,value in r.items():
        if key not in ("git_audit","verified_inputs"):
            print(key + ": " + json.dumps(value))

    print("Report path:",report_path)
    print("Report SHA256:",report_hash)
    print("==================================")

sys.exit(
    0 if r["overall"] == "DIAGNOSTIC_COMPLETE_REVIEW_REQUIRED"
    else 1
)