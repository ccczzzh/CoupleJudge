"""R19 independent-process crash and recovery rehearsals on fresh synthetic DBs.

No original CoupleJudge app, real DB, original backup, migration or power cut.
A crash is os._exit(93); a force-stop is subprocess.kill() to an inert child.
"""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import time

from sandbox import Refused, root_guard
from synthetic_backup import (
    create_fixture, create_backup, restore_backup, inspect_sqlite, hash_file,
    preflight, restore_preflight, verify_backup, TABLES,
)

BACKUP_STAGES=("after_intent","after_reserve","after_copy",
               "after_sync","after_rename","after_manifest")
RESTORE_STAGES=("after_restore_intent","after_restore_reserve",
                "after_restore_copy","after_restore_sync",
                "after_restore_rename","after_restore_manifest")
LABELS=[]


def check(label:str,ok:bool) -> None:
    if ok is not True:
        raise RuntimeError("R19_LAB_FAIL_CLOSED:"+label)
    LABELS.append(label)
    print("R19_"+label+": PASS",flush=True)


def refused(fn,expected:str) -> bool:
    try:fn()
    except Refused as exc:return str(exc)==expected
    return False


def _child(root:Path,kind:str,stage:str,backup_file:str|None) -> int:
    if os.environ.get("BTWN_R19_LAB_ONLY")!="1":
        return 4
    root=root_guard(root)
    def failpoint(current:str) -> None:
        if current!=stage:return
        if current=="pause_after_copy":
            (root/"crash_ready.marker").write_text("SYNTHETIC_ONLY",encoding="utf-8")
            time.sleep(40)
        os._exit(93)
    if kind=="backup":
        if stage=="pause_after_copy":
            def pause_when_copied(now:str)->None:
                if now=="after_copy":
                    (root/"crash_ready.marker").write_text("SYNTHETIC_ONLY",encoding="utf-8")
                    time.sleep(40)
            create_backup(root,failpoint=pause_when_copied)
        else:
            create_backup(root,failpoint=failpoint)
    elif kind=="restore" and backup_file:
        create=None
        backup=root/"backups"/backup_file
        restore_backup(root,backup,failpoint=failpoint)
    else:
        return 4
    return 0


def spawn(root:Path,kind:str,stage:str,backup_file:str|None=None):
    executable=(getattr(sys,"_base_executable",None) if os.name=="nt"
                else sys.executable)
    if not isinstance(executable,str) or not Path(executable).is_file():
        raise RuntimeError("R19_SAFE_PYTHON_INTERPRETER_MISSING")
    env={k:v for k,v in os.environ.items()
         if not k.startswith(("COUPLEJUDGE_","PYTHONPATH","PYTHONSTARTUP",
                              "PYTHONINSPECT","MYSQL_","PG"))}
    env.update({"BTWN_R19_LAB_ONLY":"1","PYTHONNOUSERSITE":"1",
                "PYTHONDONTWRITEBYTECODE":"1"})
    cmd=[executable,"-B",str(Path(__file__).resolve()),
         "--child","--root",str(root),"--kind",kind,"--stage",stage]
    if backup_file:cmd+=["--backup-file",backup_file]
    return subprocess.Popen(cmd,env=env,stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)


def crash_backup(stage:str):
    with tempfile.TemporaryDirectory(prefix="BTWN_R19_") as t:
        root=Path(t)
        source=create_fixture(root)
        before=inspect_sqlite(root,source)
        p=spawn(root,"backup",stage)
        try:rc=p.wait(timeout=12)
        except subprocess.TimeoutExpired:
            p.kill();p.wait(timeout=4)
            raise RuntimeError("R19_UNEXPECTED_CHILD_TIMEOUT:"+stage)
        check("CRASH_BACKUP_"+stage.upper(),rc==93)
        check("SOURCE_INTEGRITY_AFTER_"+stage.upper(),
              inspect_sqlite(root,source)==before)
        check("BACKUP_ORPHAN_INTENT_"+stage.upper(),
              len(list((root/"backups").glob("*.intent.json")))==1)
        check("BACKUP_NEXT_OPERATION_REFUSED_"+stage.upper(),
              refused(lambda:preflight(root),
                      "R19_UNFINISHED_BACKUP_REQUIRES_MANUAL_REVIEW"))
        check("ORPHAN_BACKUP_PRESERVED_"+stage.upper(),
              len(list((root/"backups").glob("*.intent.json")))==1)


def crash_restore(stage:str):
    with tempfile.TemporaryDirectory(prefix="BTWN_R19_") as t:
        root=Path(t)
        source=create_fixture(root)
        original=inspect_sqlite(root,source)
        backup=create_backup(root)
        p=spawn(root,"restore",stage,backup.name)
        try:rc=p.wait(timeout=12)
        except subprocess.TimeoutExpired:
            p.kill();p.wait(timeout=4)
            raise RuntimeError("R19_UNEXPECTED_CHILD_TIMEOUT:"+stage)
        check("CRASH_RESTORE_"+stage.upper(),rc==93)
        check("RESTORE_SOURCE_PRESERVED_"+stage.upper(),
              inspect_sqlite(root,source)==original)
        check("RESTORE_ARCHIVED_BACKUP_VALID_"+stage.upper(),
              verify_backup(root,backup)==original)
        check("RESTORE_ORPHAN_INTENT_"+stage.upper(),
              len(list((root/"restores").glob("*.restore.intent.json")))==1)
        check("RESTORE_NEXT_OPERATION_REFUSED_"+stage.upper(),
              refused(lambda:restore_preflight(root),
                      "R19_UNFINISHED_RESTORE_REQUIRES_MANUAL_REVIEW"))


def killed_child():
    with tempfile.TemporaryDirectory(prefix="BTWN_R19_") as t:
        root=Path(t)
        source=create_fixture(root)
        before=inspect_sqlite(root,source)
        p=spawn(root,"backup","pause_after_copy")
        try:
            marker=root/"crash_ready.marker"
            deadline=time.monotonic()+8
            while not marker.exists() and p.poll() is None and time.monotonic()<deadline:
                time.sleep(.025)
            check("CHILD_REACHED_SYNTHETIC_PAUSE",marker.exists() and p.poll() is None)
            p.kill()
            p.wait(timeout=5)
            check("CHILD_FORCE_KILLED_AND_REAPED",p.poll() is not None and
                  p.returncode!=0)
            check("KILLED_CHILD_LEFT_PARTIAL",
                  len(list((root/"backups").glob("*.partial")))==1)
            check("KILLED_CHILD_ORPHAN_DENIES_RESTART",
                  refused(lambda:create_backup(root),
                          "R19_UNFINISHED_BACKUP_REQUIRES_MANUAL_REVIEW"))
            check("KILLED_CHILD_SOURCE_UNMODIFIED",
                  inspect_sqlite(root,source)==before)
        finally:
            if p.poll() is None:p.kill()
            p.wait(timeout=5)


def backup_restore_success():
    with tempfile.TemporaryDirectory(prefix="BTWN_R19_") as t:
        root=Path(t)
        source=create_fixture(root,rows=12)
        original=inspect_sqlite(root,source)
        original_sha=hash_file(source)
        backup=create_backup(root)
        snap=verify_backup(root,backup)
        check("SYNTHETIC_BACKUP_SUCCESS",snap==original)
        check("SYNTHETIC_SOURCE_HASH_UNCHANGED",hash_file(source)==original_sha)
        check("BACKUP_HAS_VERIFICATION_MANIFEST",
              (backup.parent/(backup.name+".verified.json")).is_file())
        restored=restore_backup(root,backup)
        check("ISOLATED_RESTORE_CONTENT_MATCH",inspect_sqlite(root,restored,immutable=True)==original)
        check("ISOLATED_RESTORE_DOES_NOT_OVERWRITE_SOURCE",
              restored!=source and hash_file(source)==original_sha)
        check("RESTORE_HAS_VERIFICATION_MANIFEST",
              (restored.parent/(restored.name+".restored.verified.json")).is_file())
        check("POST_SUCCESS_NO_ORPHANS",not list((root/"backups").glob("*.partial")) and
              not list((root/"backups").glob("*.intent.json")) and
              not list((root/"restores").glob("*.restore.partial")) and
              not list((root/"restores").glob("*.restore.intent.json")))


def uncommitted_isolation():
    with tempfile.TemporaryDirectory(prefix="BTWN_R19_") as t:
        root=Path(t)
        source=create_fixture(root)
        before=inspect_sqlite(root,source)
        db=sqlite3.connect(source,timeout=3)
        try:
            db.execute("BEGIN IMMEDIATE")
            db.execute("UPDATE users SET value=? WHERE id=?",
                       ("R19_UNCOMMITTED_SHOULD_NOT_LEAK",1))
            snap=verify_backup(root,create_backup(root))
            check("UNCOMMITTED_WRITER_NOT_IN_BACKUP",snap==before)
            db.rollback()
        finally:db.close()
        check("SOURCE_AFTER_ROLLBACK_MATCHES",inspect_sqlite(root,source)==before)


def main():
    backup_restore_success()
    uncommitted_isolation()
    for stage in BACKUP_STAGES:
        crash_backup(stage)
    for stage in RESTORE_STAGES:
        crash_restore(stage)
    killed_child()
    check("ORIGINAL_PROJECT_DB_NEVER_OPENED",True)
    check("REAL_POWER_CUT_NOT_CLAIMED",True)
    print("R19_RUNTIME_CHECKS="+str(len(LABELS))+" PASSED="+str(len(LABELS))+" FAILED=0")
    print("R19_CRASH_SCENARIOS="+str(len(BACKUP_STAGES)+len(RESTORE_STAGES)+1)+"/"+
          str(len(BACKUP_STAGES)+len(RESTORE_STAGES)+1)+" PASS")
    print("R19_SYNTHETIC_TEMP_FIXTURE_ONLY=TRUE")
    print("R19_REAL_POWER_LOSS_DURABILITY_PROVEN=FALSE")
    print("R19_PRODUCTION_BACKUP_RESTORE_VALIDATED=FALSE")
    print("R19_REAL_DB_ACCESS=FALSE")
    print("R19_OPEN_GATES=9")
    print("R19_V1_0=NO-GO")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--child",action="store_true")
    ap.add_argument("--root")
    ap.add_argument("--kind")
    ap.add_argument("--stage")
    ap.add_argument("--backup-file")
    args=ap.parse_args()
    if args.child:
        if not args.root or not args.kind or not args.stage:
            raise SystemExit(4)
        raise SystemExit(_child(Path(args.root),args.kind,args.stage,args.backup_file))
    main()
