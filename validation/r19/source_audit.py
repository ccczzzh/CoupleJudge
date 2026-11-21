"""R19 immutable Main provenance check — Git blob reads only, never executes source."""
from __future__ import annotations
from pathlib import Path
import subprocess

PIN="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
SOURCES={
 "backend/backup-local-persistent.ps1":(
     "9fe7064b10b4fa5da85769f3b7ea58abf62adb8a",
     ("src.backup(dst, pages=0)","PRAGMA integrity_check",
      "PRAGMA foreign_key_check",'".partial"',"os.fsync(f.fileno())",
      "os.rename(partial, final)","SOURCE_CONNECTION: READ_ONLY")),
 "backend/run-scheduled-backup.ps1":(
     "fae2662319b85d89dc32f64d88936cc3260fa2fb",
     ("Assert-NotReparsePoint","& $backupScript -Backup",
      "EXCLUSIVE_LOCK","Get-FileHash","*.partial")),
 "backend/start-local-persistent.ps1":(
     "3b9d2d7acced13b340ad8fb9e1aebc0fead46d8a",
     ("sqlite3.connect(uri, uri=True, timeout=10)",
      "PRAGMA integrity_check","-m uvicorn")),
 "backend/migrations/env.py":(
     "1af2bcd60f25571cb9d56c7f7e4c5015e1cc3cf5",
     ("context.run_migrations()","db_path.parent.mkdir(")),
 "backend/migrations_mysql/env.py":(
     "1733c6a29a68cf0bf12ce71eb07945162c7f055a",
     ("raise RuntimeError(","Database connections and migrations are not permitted.")),
 "backend/scripts/init_local_db.py":(
     "98f62eaeb5ced74055ef4a892cd3e70256636d13",
     ("Base.metadata.create_all(engine)","path.parent.mkdir(")),
}
class Refused(RuntimeError):pass
def git(root,*args):
    cp=subprocess.run(["git","-C",str(root),*args],stdout=subprocess.PIPE,
                      stderr=subprocess.PIPE,timeout=20,check=False)
    if cp.returncode:raise Refused("R19_GIT_PIN_MISSING_OR_REFUSED")
    return cp.stdout
def audit(root):
    root=Path(root).resolve()
    seen=[]
    for path,(sha,anchors) in SOURCES.items():
        actual=git(root,"rev-parse",PIN+":"+path).decode("ascii").strip()
        if actual!=sha:raise Refused("R19_SOURCE_HASH_MISMATCH:"+path)
        content=git(root,"show",PIN+":"+path).decode("utf-8-sig")
        if any(s not in content for s in anchors):
            raise Refused("R19_SOURCE_ANCHOR_MISMATCH:"+path)
        seen.append(path)
    delta=git(root,"diff","--name-only",PIN,"HEAD").decode().splitlines()
    if not delta or any(not (x.startswith("validation/r19/") or
                             x==".github/workflows/r19-isolated.yml")
                        for x in delta):
        raise Refused("R19_PROTECTED_MAIN_DELTA_DETECTED")
    return {"pinned_source_files":len(seen),"release":"NO-GO","open_gates":9,
            "real_database_access":False,"production_backup_executed":False,
            "g01_uncommitted_tree_rechecked":False,
            "os_power_cut_durability_tested":False,
            "branch_changes_validation_only":True}
if __name__=="__main__":
    result=audit(Path(__file__).resolve().parents[2])
    print("R19_PINNED_MAIN_BACKUP_RESTORE_SOURCE_ANCHORS="+str(result["pinned_source_files"])+" PASS")
    print("R19_SOURCE_DIFF=VALIDATION_ONLY")
    print("R19_G01_UNCOMMITTED_WORKTREE_RECHECKED=FALSE")
    print("R19_REAL_DB_ACCESS=FALSE")
    print("R19_V1_0=NO-GO")
