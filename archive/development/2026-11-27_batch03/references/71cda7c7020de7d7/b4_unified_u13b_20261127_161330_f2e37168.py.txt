import ast
import hashlib
import json
import re
import threading
import time
import tokenize

from pathlib import Path
from datetime import datetime
from uuid import uuid4
from collections import Counter

ROOT = Path.cwd().resolve()
PATCHES = ROOT / "Development/Patches"

RUN = ROOT / "Testing/Runs" / (
    "B4_UNIFIED_U13B_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + uuid4().hex[:8]
)

RUN.mkdir(parents=True,exist_ok=False)

START = time.monotonic()
STOP = threading.Event()

stage = {"p":0,"message":"Starting"}
results = {}
exit_code = 1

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

PATTERNS = {
    "PRIVATE_KEY":re.compile(
        rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?"
        rb"PRIVATE KEY-----"
    ),
    "GITHUB_TOKEN":re.compile(
        rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|"
        rb"github_pat_[A-Za-z0-9_]{30,})"
    ),
    "WECHAT_SECRET_LITERAL":re.compile(
        rb"(?i)(?:wechat_app_secret|appsecret)"
        rb"\s*[:=]\s*['\"]?"
        rb"[a-f0-9]{32}(?![a-f0-9])"
    ),
    "DATABASE_CREDENTIAL_URL":re.compile(
        rb"(?i)(?:mysql(?:\+pymysql)?|"
        rb"postgresql(?:\+psycopg2)?)://"
        rb"[^/\s:'\"{}<>]+:"
        rb"[^@\s'\"{}<>]+@"
    ),
    "PRIVATE_NETWORK_HOSTNAME":re.compile(
        rb"[A-Za-z0-9.-]+\.ts\.net"
    ),
    "LOCAL_USER_PATH":re.compile(
        rb"(?i)[a-z]:[\\/]+users[\\/]+"
        rb"[^\\/\s]+"
    ),
    "WECHAT_APPID_LITERAL":re.compile(
        rb"\bwx[a-f0-9]{16}\b"
    )
}

def category(name):
    name = name.lower()

    if "u12" in name:
        return "file-integrity"

    if "u11i" in name or "u10" in name:
        return "testing"

    if "u9b" in name:
        return "deployment"

    if "u9a" in name or "u8" in name:
        return "environment"

    if "u7b" in name or "u7c" in name:
        return "security"

    if "u6" in name or "u7a" in name:
        return "testing"

    if "u5" in name:
        return "environment"

    return "file-integrity"

try:
    progress(5,"Locating today's development scripts")

    files = sorted(
        p for p in PATCHES.glob("*.py")
        if "20261127" in p.name
        and p.name.lower().startswith((
            "b4_unified_",
            "b4_regression_",
            "b4_u11_",
            "u10_bug001_"
        ))
        and "u13" not in p.name.lower()
    )

    if not files:
        raise RuntimeError(
            "No matching development scripts found"
        )

    rows = []

    for i,p in enumerate(files,1):

        raw = p.read_bytes()
        name = p.name

        syntax_ok = False
        embedded_checks = []

        try:
            with tokenize.open(p) as f:
                source = f.read()

            tree = ast.parse(source)
            compile(source,name,"exec")
            syntax_ok = True

            for node in tree.body:

                if not isinstance(node,ast.Assign):
                    continue

                names = [
                    t.id for t in node.targets
                    if isinstance(t,ast.Name)
                ]

                if not set(names).intersection({
                    "PROBE","MAIN"
                }):
                    continue

                try:
                    value = ast.literal_eval(
                        node.value
                    )
                except Exception:
                    continue

                if isinstance(value,str):
                    try:
                        compile(
                            value,
                            name+":embedded",
                            "exec"
                        )
                        ok = True
                    except Exception:
                        ok = False

                    embedded_checks.append({
                        "names":names,
                        "syntax_ok":ok
                    })

        except Exception:
            syntax_ok = False

        findings = [
            label for label,pattern
            in PATTERNS.items()
            if pattern.search(raw)
        ]

        rows.append({
            "path":p.relative_to(ROOT).as_posix(),
            "sha256":sha(raw),
            "size_bytes":len(raw),
            "category":category(name),
            "outer_syntax_pass":syntax_ok,
            "embedded_syntax":embedded_checks,
            "sensitive_pattern_flags":findings,
            "review_status":"PENDING_CONTENT_REVIEW"
        })

        progress(
            10+int(75*i/len(files)),
            f"Inspecting script {i}/{len(files)}"
        )

    progress(90,"Building asset inventory")

    by_sha = {}

    for row in rows:
        by_sha.setdefault(
            row["sha256"],[]
        ).append(row["path"])

    duplicates = [
        group for group in by_sha.values()
        if len(group)>1
    ]

    known_verified = {
        "U7B_R3":
        "2885a67b04292f68383bb87e0c0cae7a68"
        "d4fbf7de86db60436756668959f517",

        "U7C_R2":
        "2f19f5f3bbac33a94273f3627540abd302"
        "1183f3789e78f0dda7d39d74e72b11",

        "U11I_R11":
        "d1d8e100b080e8a33514b07aa9634f1b"
        "0909ad07449151702da0aaec690a7578"
    }

    verified_locations = {
        key:by_sha.get(value,[])
        for key,value in known_verified.items()
    }

    manifest = RUN/"LOCAL_ASSET_INVENTORY.json"

    manifest.write_text(
        json.dumps(
            rows,indent=2,
            ensure_ascii=True
        ),
        encoding="utf-8"
    )

    results["TOTAL_LOCAL_SCRIPTS"] = len(rows)

    results["UNIQUE_SCRIPT_CONTENTS"] = len(by_sha)

    results["CATEGORY_COUNTS"] = dict(
        Counter(row["category"] for row in rows)
    )

    results["OUTER_SYNTAX_FAILURES"] = [
        row["path"] for row in rows
        if not row["outer_syntax_pass"]
    ]

    results["EMBEDDED_SYNTAX_FAILURES"] = [
        row["path"] for row in rows
        if any(
            not item["syntax_ok"]
            for item in row["embedded_syntax"]
        )
    ]

    results["SENSITIVE_PATTERN_REVIEW_COUNT"] = sum(
        bool(row["sensitive_pattern_flags"])
        for row in rows
    )

    results["FILES_REQUIRING_SENSITIVE_REVIEW"] = [
        {
            "path":row["path"],
            "flags":row["sensitive_pattern_flags"]
        }
        for row in rows
        if row["sensitive_pattern_flags"]
    ]

    results["DUPLICATE_CONTENT_GROUPS"] = duplicates

    results["KNOWN_VERIFIED_RUNNER_LOCATIONS"] = (
        verified_locations
    )

    results["SCRIPT_INVENTORY"] = [
        {
            "path":row["path"],
            "sha256":row["sha256"],
            "category":row["category"]
        }
        for row in rows
    ]

    results["MANIFEST_SHA256"] = sha(
        manifest.read_bytes()
    )

    results["U13B_INVENTORY_GATE"] = "PASS"
    results["UPLOAD_APPROVAL"] = "NOT_EVALUATED"

    exit_code = 0

except Exception as error:
    results["ERROR_TYPE"] = type(error).__name__

    results["ERROR"] = (
        str(error)
        if isinstance(error,RuntimeError)
        else "Unexpected inventory error"
    )

finally:
    STOP.set()

    results["HISTORICAL_SCRIPTS_EXECUTED"] = "NO"
    results["ORIGINAL_SCRIPTS_MODIFIED"] = "NO"
    results["SOURCE_FILES_UPLOADED"] = "NO"
    results["MATCHED_SECRET_VALUES_EXPORTED"] = "NO"
    results["GIT_COMMIT_OR_PUSH"] = "NO"
    results["DATABASE_ACCESSED"] = "NO"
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
        "===== B4 UNIFIED U13B FINAL REPORT ====="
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

    progress(100,"Asset inventory finished")

    print("\n"+report)

raise SystemExit(exit_code)
