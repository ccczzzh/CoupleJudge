import hashlib
import json
import re
import threading
import time
import zipfile

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd().resolve()
PATCHES = ROOT / "Development/Patches"

PREVIOUS = ROOT / (
    "Testing/Runs/"
    "B4_UNIFIED_U13B_20261127_161330_7a38d33a"
)

STAMP = (
    datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + uuid4().hex[:8]
)

RUN = ROOT / "Testing/Runs" / (
    "B4_UNIFIED_U13C_" + STAMP
)

REVIEW = ROOT / "Development/Review" / (
    "B4_UNIFIED_U13C_" + STAMP
)

RUN.mkdir(parents=True,exist_ok=False)

START = time.monotonic()
STOP = threading.Event()
stage = {"p":0,"message":"Starting"}
results = {}
exit_code = 1

SELECTED = [
    "b4_regression_r02_20261127_150334_1037ed18.py",
    "b4_unified_u5c_r1_20261127_112602_dc141966.py",
    "b4_unified_u6d_r1_20261127_112416_e28cee7f.py",
    "b4_unified_u7a_r1_20261127_115246_821686f5.py",
    "b4_unified_u7b_r3_probe_20261127_120316_3dba7411.py",
    "b4_unified_u8_r1_20261127_121059_b596286b.py",
    "b4_unified_u9b1_r1_20261127_122111_dcaefa13.py",
    "b4_unified_u9b2a_r2_20261127_131809_322d6f65.py",
    "b4_unified_u9b4_r1_20261127_135310_89f463d4.py",
    "b4_unified_u10a_r1_20261127_135440_6012dd87.py",
    "b4_unified_u11i_r11_20261127_155828_42d5dcff.py",
    "b4_unified_u12a_20261127_160206_fbd6e4e0.py",
    "b4_unified_u12bc_20261127_160345_c231b376.py",
    "b4_unified_u12d_r2_20261127_160630_30ba34a5.py",
    "b4_unified_u12de_20261127_160844_fbf92803.py",
    "b4_unified_u12f_r2_20261127_161149_dc4dfef9.py"
]

PATTERNS = {
    "PRIVATE_KEY":rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
    "GITHUB_TOKEN":rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})",
    "WECHAT_SECRET":rb"(?i)(?:wechat_app_secret|appsecret)\s*[:=]\s*['\"]?[a-f0-9]{32}",
    "DB_CREDENTIAL_URL":rb"(?i)(?:mysql(?:\+pymysql)?|postgresql(?:\+psycopg2)?)://[^/\s:'\"{}<>]+:[^@\s'\"{}<>]+@",
    "PRIVATE_HOST":rb"[A-Za-z0-9.-]+\.ts\.net",
    "LOCAL_USER_PATH":rb"(?i)[a-z]:[\\/]+users[\\/]+[^\\/\s]+",
    "WECHAT_APPID":rb"\bwx[a-f0-9]{16}\b",
    "AWS_KEY":rb"AKIA[0-9A-Z]{16}",
    "LITERAL_BEARER":rb"(?i)Bearer\s+[A-Za-z0-9._-]{32,}"
}

def sha(data):
    return hashlib.sha256(data).hexdigest()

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

try:
    progress(5,"Checking U13B inventory")

    inventory = (
        PREVIOUS/"LOCAL_ASSET_INVENTORY.json"
    ).read_bytes()

    need(
        sha(inventory) ==
        "4ff1037a7ecfd13955d356748ab8c5ee46"
        "de3161e01172ea11511650475351e6",
        "U13B manifest changed"
    )

    rows = json.loads(inventory)

    need(
        len(rows) == 66,
        "Unexpected inventory count"
    )

    lookup = {
        Path(r["path"]).name:r
        for r in rows
    }

    included = []
    excluded = []
    contents = {}

    for i,name in enumerate(SELECTED,1):
        need(name in lookup,"Missing asset: "+name)

        row = lookup[name]
        p = PATCHES/name

        need(
            p.is_file()
            and not p.is_symlink()
            and p.resolve().is_relative_to(
                PATCHES.resolve()
            ),
            "Unsafe asset path"
        )

        raw = p.read_bytes()

        need(
            sha(raw) == row["sha256"],
            "Source hash mismatch: "+name
        )

        flags = set(
            row["sensitive_pattern_flags"]
        )

        flags.update(
            label for label,pattern
            in PATTERNS.items()
            if re.search(pattern,raw)
        )

        try:
            compile(raw,name,"exec")
        except Exception:
            flags.add("SYNTAX_REVIEW")

        metadata = {
            "name":name,
            "source_path":row["path"],
            "sha256":sha(raw),
            "category":row["category"],
            "status":"PROJECT_SPECIFIC_CANDIDATE"
        }

        if flags:
            excluded.append({
                "name":name,
                "flags":sorted(flags)
            })
        else:
            included.append(metadata)
            contents["scripts/"+name] = raw

        progress(
            10+int(65*i/len(SELECTED)),
            f"Inspecting selected asset {i}/{len(SELECTED)}"
        )

    need(included,"No assets eligible for review package")

    progress(80,"Creating source review package")

    REVIEW.mkdir(parents=True,exist_ok=False)

    manifest = {
        "source_project":"ccczzzh/CoupleJudge",
        "source_commit":
            "2629a28217bb3ff14bc64809ac3908a7afe1f718",
        "purpose":"Manual content review before reusable archival",
        "approval":"NOT_APPROVED_FOR_GITHUB_UPLOAD",
        "included":included,
        "excluded":excluded
    }

    contents["REVIEW_MANIFEST.json"] = json.dumps(
        manifest,indent=2,ensure_ascii=True
    ).encode("utf-8")

    output = REVIEW/"B4_U13C_SOURCE_REVIEW.zip"

    with zipfile.ZipFile(
        output,"x",
        compression=zipfile.ZIP_DEFLATED
    ) as z:
        for name,raw in sorted(contents.items()):
            z.writestr(name,raw)

    progress(90,"Verifying ZIP members and hashes")

    with zipfile.ZipFile(output,"r") as z:
        need(
            set(z.namelist()) == set(contents)
            and len(z.namelist()) == len(contents)
            and z.testzip() is None,
            "Unexpected archive members"
        )

        need(
            all(
                z.read(name) == raw
                for name,raw in contents.items()
            ),
            "Archive integrity mismatch"
        )

    results["INVENTORY_FILES"] = len(rows)
    results["SELECTED_ASSETS"] = len(SELECTED)
    results["PACKAGED_ASSETS"] = len(included)
    results["EXCLUDED_ASSETS"] = excluded
    results["ORIGINAL_ASSETS_RETAINED"] = True
    results["PACKAGE_SHA256"] = sha(
        output.read_bytes()
    )
    results["PACKAGE_PATH"] = str(output)
    results["PACKAGE_INTEGRITY"] = "PASS"
    results["MANUAL_CONTENT_REVIEW"] = "PENDING"
    results["U13C_PACKAGE_GATE"] = "PASS"

    exit_code = 0

except Exception as error:
    results["ERROR_TYPE"] = type(error).__name__
    results["ERROR"] = (
        str(error)
        if isinstance(error,RuntimeError)
        else "Unexpected packaging error"
    )

finally:
    STOP.set()

    results["HISTORICAL_SCRIPTS_EXECUTED"] = "NO"
    results["ORIGINAL_SCRIPTS_MODIFIED"] = "NO"
    results["GITHUB_UPLOAD_EXECUTED"] = "NO"
    results["DATABASE_ACCESSED"] = "NO"
    results["CONTAINERS_MODIFIED"] = "NO"
    results["RELEASE_GATE"] = "V1_NO_GO"
    results["STATUS"] = "PASS" if exit_code == 0 else "FAIL"
    results["ELAPSED_SECONDS"] = round(
        time.monotonic()-START,2
    )
    results["EVIDENCE_PATH"] = str(RUN)
    results["EXIT_CODE"] = exit_code

    report = "\n".join(
        ["===== B4 UNIFIED U13C FINAL REPORT ====="]
        + [
            k+": "+json.dumps(v,ensure_ascii=True)
            for k,v in results.items()
        ]
        + ["===== END FINAL REPORT ====="]
    )

    (RUN/"FINAL_REPORT.txt").write_text(
        report,encoding="utf-8"
    )

    (RUN/"RESULTS.json").write_text(
        json.dumps(results,indent=2),
        encoding="utf-8"
    )

    progress(100,"Review package preparation finished")
    print("\n"+report)

raise SystemExit(exit_code)
