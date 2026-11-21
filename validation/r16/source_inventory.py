"""Pinned Main entrypoint inventory: git object reads only; never import or run them."""
from __future__ import annotations
import subprocess
from pathlib import Path

PINNED = "527eb915b20258047a8a9d4bfec2f2ef3599db8d"
SOURCE = {
    "backend/backup-local-persistent.ps1":
        ("9fe7064b10b4fa5da85769f3b7ea58abf62adb8a",("sqlite3.connect(", "source.backup(dst)")),
    "backend/run-scheduled-backup.ps1":
        ("fae2662319b85d89dc32f64d88936cc3260fa2fb",("$expectedBackupHash", "& $backupScript -Backup")),
    "backend/start-dev.ps1":
        ("c0ba2ffdb1cfbe6926b1151649405b0e75403afd",("--reload","uvicorn")),
    "backend/start-local-persistent.ps1":
        ("3b9d2d7acced13b340ad8fb9e1aebc0fead46d8a",("sqlite3.connect(","-m uvicorn")),
    "backend/Dockerfile":
        ("26439fee5287575a7aa1c8e896fc91a6b0b0f596",('CMD ["sh", "-c"',"uvicorn")),
    "backend/scripts/init_local_db.py":
        ("98f62eaeb5ced74055ef4a892cd3e70256636d13",("create_all(engine)",)),
    "backend/scripts/baseline_existing_db.py":
        ("f911b1cdf4df142328c8f3ee07c49297a7588a00",("create_engine(","sqlite3.connect(")),
    "backend/scripts/upgrade_step12.py":
        ("b926597a917df187736925d44c78c779892cfb49",("command.upgrade(",)),
    "backend/scripts/upgrade_step13.py":
        ("c6f9cbd8fc339101753ec5c2b47113d3490aaaa0",("command.upgrade(",)),
    "backend/scripts/upgrade_step14.py":
        ("44e6938fdf5b7a0a641f249fad803e468ca867af",("command.upgrade(",)),
    "backend/scripts/upgrade_step15.py":
        ("fb0eb0b54886cc7ec54d2af68a789ca31c777e92",("command.upgrade(",)),
    "backend/scripts/upgrade_step18.py":
        ("f0132aa22e78765b5355e461ea0d40065b9e7a78",("command.upgrade(",)),
    "backend/scripts/upgrade_step22_8.py":
        ("bceafd6cde45fc79bf2de06fcaa4afbe03c5bee2",("command.upgrade(",)),
    "backend/scripts/upgrade_step22_9_7.py":
        ("91f9672c92c0b0f38da33f82cb9388c1642a25c1",("command.upgrade(",)),
    "backend/migrations/env.py":
        ("1af2bcd60f25571cb9d56c7f7e4c5015e1cc3cf5",("context.run_migrations()",)),
    "backend/migrations_mysql/env.py":
        ("1733c6a29a68cf0bf12ce71eb07945162c7f055a",("raise RuntimeError(", "Database connections and migrations are not permitted.")),
    "backend/alembic.ini":
        ("b227a906f8222b9b1247a7ca31f603b0bab51fac",("script_location",)),
    "backend/alembic-mysql.ini":
        ("141624f4eb1e304faf29fb3d35c4e6b43f57c6b6",("migrations_mysql",)),
    "backend/app/database.py":
        ("78f270b07d3e45aa616aeab1d1771ee4f6def4fd",("create_engine(","_session_factory")),
    "backend/app/dependencies.py":
        ("6cc5e8e88d775123de131ce6b627763729a6ff0e",("_session_factory",)),
}
APPROVED = (".github/workflows/r16-isolated.yml", "validation/r16/")

class Refused(RuntimeError):
    pass

def git(root,*args):
    p=subprocess.run(["git","-C",str(root),*args],capture_output=True,
                     timeout=20,check=False)
    if p.returncode:
        raise Refused("R16_GIT_PIN_UNAVAILABLE_OR_REFUSED")
    return p.stdout

def inspect(root):
    root=Path(root).resolve()
    results=[]
    for name,(sha,anchors) in SOURCE.items():
        found=git(root,"rev-parse",PINNED+":"+name).decode("ascii").strip()
        if found!=sha:
            raise Refused("R16_PINNED_SOURCE_OBJECT_MISMATCH:"+name)
        content=git(root,"show",PINNED+":"+name).decode("utf-8-sig")
        if any(needle not in content for needle in anchors):
            raise Refused("R16_SOURCE_ANCHOR_CHANGED:"+name)
        results.append(name)
    changed=git(root,"diff","--name-only",PINNED,"HEAD").decode().splitlines()
    if not changed or any(not (x.startswith(APPROVED[1]) or x==APPROVED[0])
                          for x in changed):
        raise Refused("R16_PROTECTED_FILE_DELTA_DENIED")
    if not any(x.startswith(APPROVED[1]) for x in changed):
        raise Refused("R16_EVIDENCE_ABSENT")
    return {"pinned_main_sources":len(results),
            "pinned_source_integrity":"PASS",
            "branch_delta_validation_only":True,
            "live_G01_uncommitted_worktree_inspected":False,
            "real_original_scripts_executed":False,
            "production_interlock_deployed":False,
            "release":"NO-GO"}
if __name__=="__main__":
    v=inspect(Path(__file__).resolve().parents[2])
    print("R16_PINNED_EXTERNAL_SOURCE_ANCHORS="+str(v["pinned_main_sources"])+" PASS")
    print("R16_SOURCE_BRANCH_DELTA_VALIDATION_ONLY=TRUE")
    print("R16_G01_WORKTREE_NOT_INSPECTED_IN_CI=TRUE")
    print("R16_RELEASE=NO-GO")
