"""P1 production integration preflight: immutable Git object review only.

Never starts CoupleJudge, backup, migration, DB, Alembic or CLI. It does NOT
close release gates and does NOT claim local uncommitted G01 was inspected.
"""
from __future__ import annotations
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
DATA=Path(__file__).with_name("entrypoint_manifest.json")
PIN="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
G01="990e74c417698ce2e8f616a88c51a94f881d805f"
PATHS=frozenset((
    "backend/app/main.py",
    "backend/app/database.py",
    "backend/app/dependencies.py",
    "backend/backup-local-persistent.ps1",
    "backend/run-scheduled-backup.ps1",
    "backend/start-local-persistent.ps1",
    "backend/start-dev.ps1",
    "backend/Dockerfile",
    "backend/migrations/env.py",
    "backend/migrations_mysql/env.py",
    "backend/scripts/init_local_db.py",
    "backend/scripts/baseline_existing_db.py",
    "backend/scripts/upgrade_step12.py",
    "backend/scripts/upgrade_step13.py",
    "backend/scripts/upgrade_step14.py",
    "backend/scripts/upgrade_step15.py",
    "backend/scripts/upgrade_step18.py",
    "backend/scripts/upgrade_step22_8.py",
    "backend/scripts/upgrade_step22_9_7.py",
))
GATE_COUNT=9
ALLOWED_DIR="implementation/p1/"
ALLOWED_WORKFLOW=".github/workflows/p1-readonly-integration-preflight.yml"

class Refused(RuntimeError):pass

def require(ok,code):
    if ok is not True: raise Refused("P1_FAIL_CLOSED:"+code)

def git(*args):
    cp=subprocess.run(["git","-C",str(ROOT),*args],capture_output=True,
                      timeout=25,check=False)
    require(cp.returncode==0,"PINNED_GIT_QUERY_FAILED")
    return cp.stdout.decode("utf-8-sig").strip()

def load(path=DATA):
    try:doc=json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError,ValueError) as e:raise Refused("P1_MANIFEST_MISSING_OR_INVALID") from e
    require(type(doc) is dict,"MANIFEST_IS_NOT_OBJECT")
    return doc

def validate(doc):
    require(type(doc) is dict,"MANIFEST_IS_NOT_OBJECT")
    exact={
        "schema":"BTWN_P1_PRODUCTION_ENTRYPOINT_REVIEW_V1",
        "pinned_main":PIN,
        "pinned_g01_base":G01,
        "review_mode":"GIT_OBJECT_READ_ONLY",
        "production_execution_authorized":False,
        "g01_uncommitted_content_available":False,
        "g01_0009_authorized":False,
        "real_interlock_deployed":False,
        "original_entrypoints_unchanged":True,
        "release_status":"NO-GO",
        "open_release_gates":GATE_COUNT,
        "g01_0009_worktree_source_reviewed":False,
    }
    for k,expected in exact.items():
        require(type(doc.get(k)) is type(expected) and doc[k]==expected,"MANIFEST_"+k)
    surfaces=doc.get("source_surfaces")
    require(type(surfaces) is list and len(surfaces)==len(PATHS),"EXACT_ENTRYPOINT_COUNT")
    seen={}
    for item in surfaces:
        require(type(item) is dict,"ENTRYPOINT_NOT_OBJECT")
        path=item.get("path")
        require(type(path) is str and path in PATHS and path not in seen,
                "ENTRYPOINT_DUPLICATE_OR_UNKNOWN")
        require(type(item.get("sha")) is str and len(item["sha"])==40 and
                all(c in "0123456789abcdef" for c in item["sha"]),
                "GIT_SHA_MALFORMED")
        require(type(item.get("anchors")) is list and len(item["anchors"])>=1 and
                all(type(x) is str and len(x)>5 for x in item["anchors"]),
                "MISSING_SOURCE_ANCHORS")
        require(type(item.get("critical")) is list and len(item["critical"])>=1,
                "ENTRYPOINT_REQUIRED_WORK_MISSING")
        require(type(item.get("gate")) is list and len(item["gate"])>=1 and
                all(type(g) is int and 1<=g<=GATE_COUNT for g in item["gate"]),
                "ENTRYPOINT_GATE_INVALID")
        require(type(item.get("kind")) is str and bool(item["kind"]),
                "ENTRYPOINT_KIND_MISSING")
        seen[path]=item
    require(set(seen)==PATHS,"ENTRYPOINT_NOT_ALL_PRESENT")
    critical={
        "backend/app/database.py":{1,2},
        "backend/app/dependencies.py":{2,3},
        "backend/run-scheduled-backup.ps1":{4,7,8},
        "backend/migrations/env.py":{5,9},
        "backend/migrations_mysql/env.py":{5,9},
    }
    for path,gates in critical.items():
        require(gates.issubset(set(seen[path]["gate"])),"GATE_MISCLASSIFIED_"+path)
    return seen

def review_git(seen):
    require(git("rev-parse","refs/remotes/origin/main")==PIN,
            "ORIGIN_MAIN_DRIFT")
    require(git("rev-parse","HEAD")!=PIN,"NO_PREVIEW_BRANCH")
    for path,record in sorted(seen.items()):
        actual=git("rev-parse",PIN+":"+path)
        require(actual==record["sha"],"SOURCE_OBJECT_SHA_CHANGED:"+path)
        content=git("show",PIN+":"+path)
        require(all(anchor in content for anchor in record["anchors"]),
                "PINNED_SOURCE_ANCHORS_CHANGED:"+path)
    migrations=git("ls-tree","-r","--name-only",PIN,"--",
                   "backend/migrations/versions").splitlines()
    require(len(migrations)==8,"MAIN_MIGRATION_VERSION_COUNT_CHANGED")
    require([Path(x).name[:4] for x in sorted(migrations)]==
            [f"{n:04d}" for n in range(1,9)],"MAIN_MIGRATIONS_NOT_0001_TO_0008")
    diff=git("diff","--name-only",PIN,"HEAD").splitlines()
    require(diff and all(x.startswith(ALLOWED_DIR) or x==ALLOWED_WORKFLOW for x in diff),
            "PROTECTED_MAIN_SOURCE_CHANGED")
    require("implementation/p1/entrypoint_manifest.json" in diff,
            "PREVIEW_MANIFEST_MISSING")
    return {"main_git_pin":"PASS","main_entrypoints_verified":len(seen),
            "main_migration_versions":8,"main_source_modified":False,
            "g01_local_uncommitted_reviewed":False,
            "original_scripts_patched":False,"production_interlock_deployed":False,
            "open_release_gates":9,"release":"NO-GO"}

def main():
    report=review_git(validate(load()))
    print("P1_MAIN_PIN=UNCHANGED")
    print("P1_PINNED_SOURCE_ENTRYPOINTS="+str(report["main_entrypoints_verified"])+"/19 VERIFIED")
    print("P1_ORIGINAL_MAIN_CODE_MODIFIED=FALSE")
    print("P1_G01_LOCAL_WORKTREE_INSPECTED=FALSE")
    print("P1_G01_0009_AUTHORIZED=FALSE")
    print("P1_PRODUCTION_INTERLOCK_DEPLOYED=FALSE")
    print("P1_GATES_OPEN=9")
    print("P1_REVIEW_STATUS=SOURCE_PRECHECK_PASS_INTEGRATION_BLOCKED")
    print("P1_RELEASE=NO-GO")
    return 0

if __name__=="__main__":
    try:sys.exit(main())
    except (Refused,OSError,subprocess.TimeoutExpired) as exc:
        print("P1_RESULT=FAIL_CLOSED "+str(exc),file=sys.stderr)
        sys.exit(2)
