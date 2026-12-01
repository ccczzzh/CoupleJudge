import hashlib
import json
import threading
import time

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()

RUN = ROOT / "Testing/Runs" / (
    "B4_REGRESSION_R02_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + uuid4().hex[:8]
)

RUN.mkdir(parents=True, exist_ok=False)

YESTERDAY_FRONT = ROOT / (
    "Testing/Runs/"
    "B4_9B6D_WEAPP_REAL_R1_20261126_191944_db0b1619/"
    "frontend"
)

YESTERDAY_STAGE = ROOT / (
    "Development/Stage/"
    "B4_9B5_UNLINK_UI_R1_20261125_225009_f9078e24"
)

TODAY_STAGE = ROOT / (
    "Development/Stage/"
    "B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"
)

TODAY_SOURCE_RUN = ROOT / (
    "Testing/Runs/"
    "B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"
)

TODAY_BUILD = ROOT / (
    "Testing/Runs/"
    "B4_UNIFIED_U5C_R1_20261127_112603_133d302e/"
    "frontend"
)

TODAY_FREEZE_RUN = ROOT / (
    "Testing/Runs/"
    "B4_UNIFIED_U9A_R1_20261127_121749_886e3984"
)

TODAY_FROZEN = TODAY_FREEZE_RUN / "frozen_weapp"

TODAY_DEVTOOLS = ROOT / (
    "Testing/Runs/"
    "B4_UNIFIED_U10A_R1_20261127_135440_498e39b3/"
    "weapp_project"
)

START = time.monotonic()
STOP = threading.Event()

RESULTS = {}
EXIT = 1
STAGE = {"percent":0, "text":"Starting"}

def progress(percent, message):
    STAGE.update(percent=percent, text=message)

    n = int(percent * 30 / 100)
    bar = "#" * n + "-" * (30-n)

    print(
        f"[{bar}] {percent}% | {message} | "
        f"{time.monotonic()-START:.1f}s",
        flush=True
    )

def heartbeat():
    while not STOP.wait(5):
        progress(STAGE["percent"], STAGE["text"])

threading.Thread(
    target=heartbeat,
    daemon=True
).start()

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def load_manifest(path, count):
    data = read_json(path)

    need(
        isinstance(data,dict)
        and len(data) == count,
        "Unexpected manifest structure or count"
    )

    result = {}

    for name,digest in data.items():
        rel = name.replace("\\","/")
        p = Path(rel)

        need(
            not p.is_absolute()
            and ".." not in p.parts
            and ":" not in rel,
            "Unsafe manifest path"
        )

        need(
            isinstance(digest,str)
            and len(digest) == 64
            and all(c in "0123456789abcdef"
                    for c in digest.lower()),
            "Unexpected SHA256 field"
        )

        result[rel] = digest.lower()

    need(len(result)==count,"Duplicate paths")

    return result

def verify(root, manifest, exact=False):
    result = {
        "expected":len(manifest),
        "matched":0,
        "missing":[],
        "changed":[],
        "extra":[]
    }

    for rel,digest in manifest.items():
        path = root / rel

        if not path.is_file():
            result["missing"].append(rel)
        elif sha(path) == digest:
            result["matched"] += 1
        else:
            result["changed"].append(rel)

    if exact and root.is_dir():
        actual = {
            p.relative_to(root).as_posix()
            for p in root.rglob("*")
            if p.is_file()
        }

        result["extra"] = sorted(
            actual - set(manifest)
        )

    result["pass"] = (
        result["matched"] == len(manifest)
        and not result["extra"]
    )

    return result

def compare_old(manifest, prefix, old_root):
    result = {
        "old_root_exists":old_root.is_dir(),
        "compared":0,
        "identical":0,
        "changed":[],
        "missing_in_old":[],
        "critical_changes":[]
    }

    critical = (
        "auth", "login", "session",
        "privacy", "decision", "invite",
        "couple", "dependencies",
        "api-client", "api-config",
        "main.py", "config/"
    )

    for rel,digest in manifest.items():
        if not rel.startswith(prefix+"/"):
            continue

        local = rel[len(prefix)+1:]
        old = old_root / local

        if not old.is_file():
            result["missing_in_old"].append(local)
            continue

        result["compared"] += 1

        old_hash = sha(old)

        if old_hash == digest:
            result["identical"] += 1
        else:
            item = {
                "file":local,
                "yesterday_sha256":old_hash,
                "today_sha256":digest
            }

            result["changed"].append(item)

            if any(
                term in local.lower()
                for term in critical
            ):
                result["critical_changes"].append(local)

    return result

def config_summary(root):
    result = {}

    for name in (
        "project.config.json",
        "project.private.config.json"
    ):
        path = root / name

        if not path.is_file():
            result[name] = {"exists":False}
            continue

        data = read_json(path)
        setting = data.get("setting") or {}

        result[name] = {
            "exists":True,
            "urlCheck":setting.get("urlCheck"),
            "compileType":data.get("compileType"),
            "miniprogramRoot":
                data.get("miniprogramRoot"),
            "libVersion":data.get("libVersion"),
            "appid_present":bool(data.get("appid"))
        }

    return result

try:
    progress(5,"Locating historical candidates")

    for path in (
        YESTERDAY_FRONT,
        YESTERDAY_STAGE / "backend",
        TODAY_STAGE,
        TODAY_BUILD,
        TODAY_FROZEN,
        TODAY_DEVTOOLS / "dist"
    ):
        need(
            path.is_dir(),
            "Required directory missing: "
            + str(path.relative_to(ROOT))
        )

    manifest_paths = [
        TODAY_SOURCE_RUN /
        "SOURCE_INTEGRATED_SHA256.json",

        TODAY_STAGE /
        "SOURCE_INTEGRATED_SHA256.json"
    ]

    available = [
        p for p in manifest_paths if p.is_file()
    ]

    need(available,"Source manifest missing")

    source = load_manifest(available[0],139)

    for path in available[1:]:
        need(
            load_manifest(path,139) == source,
            "Conflicting source manifests"
        )

    dist = load_manifest(
        TODAY_FREEZE_RUN / "DIST_SHA256.json",
        56
    )

    front = {
        k[len("frontend/"):]:v
        for k,v in source.items()
        if k.startswith("frontend/")
    }

    back = {
        k:v for k,v in source.items()
        if k.startswith("backend/")
    }

    need(
        len(front)==47 and len(back)==92,
        "Unexpected source split"
    )

    progress(15,"Verifying today's 139 source files")

    RESULTS["TODAY_SOURCE_INTEGRITY"] = verify(
        TODAY_STAGE,source
    )

    need(
        RESULTS["TODAY_SOURCE_INTEGRITY"]["pass"],
        "Integrated source differs from its manifest"
    )

    progress(30,"Comparing yesterday's 47 frontend paths")

    RESULTS["YESTERDAY_REAL_FRONTEND_COMPARISON"] = (
        compare_old(source,"frontend",YESTERDAY_FRONT)
    )

    historical_front = YESTERDAY_STAGE / "frontend"

    if historical_front.is_dir():
        RESULTS["YESTERDAY_B5_FRONTEND_COMPARISON"] = (
            compare_old(
                source,"frontend",historical_front
            )
        )

    progress(45,"Comparing 92 backend source files")

    RESULTS["YESTERDAY_BACKEND_COMPARISON"] = (
        compare_old(
            source,"backend",
            YESTERDAY_STAGE / "backend"
        )
    )

    progress(60,"Checking today's build source")

    RESULTS["TODAY_BUILD_SOURCE_INTEGRITY"] = verify(
        TODAY_BUILD,front
    )

    progress(70,"Checking 56 frozen build files")

    RESULTS["TODAY_FROZEN_INTEGRITY"] = verify(
        TODAY_FROZEN,dist,exact=True
    )

    progress(80,"Checking 56 imported build files")

    RESULTS["TODAY_DEVTOOLS_INTEGRITY"] = verify(
        TODAY_DEVTOOLS / "dist",
        dist,
        exact=True
    )

    progress(90,"Comparing historical build and config")

    old_dist = YESTERDAY_FRONT / "dist"

    if old_dist.is_dir():
        RESULTS["YESTERDAY_DIST_COMPARISON"] = (
            verify(old_dist,dist,exact=True)
        )
    else:
        RESULTS["YESTERDAY_DIST_COMPARISON"] = (
            "OLD_DIST_NOT_FOUND"
        )

    RESULTS["YESTERDAY_PROJECT_CONFIG"] = (
        config_summary(YESTERDAY_FRONT)
    )

    RESULTS["TODAY_PROJECT_CONFIG"] = (
        config_summary(TODAY_DEVTOOLS)
    )

    yesterday_config = (
        YESTERDAY_FRONT / "project.config.json"
    )

    today_config = (
        TODAY_DEVTOOLS / "project.config.json"
    )

    if (
        yesterday_config.is_file()
        and today_config.is_file()
    ):
        old_appid = read_json(
            yesterday_config
        ).get("appid")

        new_appid = read_json(
            today_config
        ).get("appid")

        RESULTS["APPID_MATCH"] = (
            bool(old_appid)
            and old_appid == new_appid
        )

    expected_changes = {
        "src/pages/decision-recommendation/index.tsx",
        "config/index.ts"
    }

    old_front = RESULTS[
        "YESTERDAY_REAL_FRONTEND_COMPARISON"
    ]

    changed = {
        item["file"]
        for item in old_front["changed"]
    }

    RESULTS["EXPECTED_FRONTEND_CHANGES"] = sorted(
        expected_changes
    )

    RESULTS["UNEXPECTED_FRONTEND_CHANGES"] = sorted(
        changed - expected_changes
    )

    RESULTS["EXPECTED_CHANGES_NOT_OBSERVED"] = sorted(
        expected_changes - changed
    )

    RESULTS["BACKEND_ALL_92_IDENTICAL"] = (
        RESULTS[
            "YESTERDAY_BACKEND_COMPARISON"
        ]["identical"] == 92
    )

    RESULTS["CURRENT_ARTIFACT_INTEGRITY"] = all(
        RESULTS[key]["pass"]
        for key in (
            "TODAY_SOURCE_INTEGRITY",
            "TODAY_BUILD_SOURCE_INTEGRITY",
            "TODAY_FROZEN_INTEGRITY",
            "TODAY_DEVTOOLS_INTEGRITY"
        )
    )

    EXIT = (
        0 if RESULTS["CURRENT_ARTIFACT_INTEGRITY"]
        else 1
    )

except Exception as error:
    RESULTS["ERROR_TYPE"] = type(error).__name__

    if isinstance(error,RuntimeError):
        RESULTS["ERROR"] = str(error)

finally:
    STOP.set()

    RESULTS["SOURCE_MODIFIED"] = "NO"
    RESULTS["BUILD_MODIFIED"] = "NO"
    RESULTS["DATABASE_ACCESSED"] = "NO"
    RESULTS["CONTAINERS_MODIFIED"] = "NO"
    RESULTS["TAILSCALE_MODIFIED"] = "NO"
    RESULTS["SECRETS_EXPORTED"] = "NO"
    RESULTS["BUG001_STATUS"] = "OPEN"
    RESULTS["RELEASE_GATE"] = "V1_NO_GO"

    RESULTS["AUDIT_STATUS"] = (
        "PASS" if EXIT == 0 else "FAIL"
    )

    RESULTS["ELAPSED_SECONDS"] = round(
        time.monotonic()-START,2
    )

    RESULTS["EVIDENCE_PATH"] = str(RUN)
    RESULTS["EXIT_CODE"] = EXIT

    (RUN/"RESULTS.json").write_text(
        json.dumps(
            RESULTS,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    lines = [
        "===== B4 REGRESSION R02 FINAL REPORT ====="
    ]

    for key,value in RESULTS.items():
        lines.append(
            key+": "+json.dumps(
                value,ensure_ascii=False
            )
        )

    lines.append("===== END FINAL REPORT =====")

    report = "\n".join(lines)

    (RUN/"FINAL_REPORT.txt").write_text(
        report,encoding="utf-8"
    )

    progress(100,"Audit finished")

    print("\n"+report)

raise SystemExit(EXIT)
