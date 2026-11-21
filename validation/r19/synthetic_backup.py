"""R19 independent synthetic SQLite backup and restore reference engine.

NOT a production implementation. It only accepts a freshly created
BTWN_R19_* operating-system TEMP root and a fixed synthetic SQLite filename.
Never imports/runs original CoupleJudge backup, migrations, or application.
"""
from __future__ import annotations
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import stat
from typing import Callable

from sandbox import (
    Refused, root_guard, guarded_path, assert_synthetic_source,
    assert_backup_dir, assert_restore_dir,
)

TABLES = (
    "users", "couples", "decisions", "outcome_reviews",
    "outcome_review_archives", "outcome_revisions",
    "compromise_records", "auth_sessions",
)
BACKUP_NAME = re.compile(r"^synthetic_snapshot_([0-9a-f]{24})\.sqlite3$")
MAGIC = "R19_SYNTHETIC_TEST_ONLY_V1"

def sync_file(path: Path) -> None:
    # Windows FlushFileBuffers may reject a read-only handle.
    # This only opens a freshly created synthetic R19 test file.
    with path.open("rb+") as stream:
        stream.flush()
        os.fsync(stream.fileno())


def sync_parent_if_supported(path: Path) -> bool:
    """POSIX directory fsync only; Windows durability deliberately unproven."""
    if os.name == "nt":
        return False
    fd=os.open(str(path.parent),os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return True


def json_exclusive(path: Path, document: dict) -> None:
    # Caller already guards parent, leaf; creation is exclusive.
    with path.open("x",encoding="utf-8") as stream:
        json.dump(document,stream,sort_keys=True,separators=(",",":"))
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    sync_parent_if_supported(path)


def hash_file(path: Path) -> str:
    digest=sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(65536),b""):
            digest.update(chunk)
    return digest.hexdigest()


def _connection(source: Path, *, immutable: bool=False):
    # This function must only be called after a path has passed sandbox guards.
    uri=source.as_uri()+"?mode=ro"
    if immutable:
        uri+="&immutable=1"
    db=sqlite3.connect(uri,uri=True,timeout=4)
    db.execute("PRAGMA query_only=ON")
    return db


def _inspect_open(db: sqlite3.Connection) -> dict:
    if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
        raise Refused("R19_SQLITE_INTEGRITY_FAILURE")
    if db.execute("PRAGMA foreign_key_check").fetchall():
        raise Refused("R19_SQLITE_FOREIGN_KEY_FAILURE")
    found={str(r[0]) for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    if found != set(TABLES):
        raise Refused("R19_SYNTHETIC_SCHEMA_MISMATCH")
    rows={}
    for name in TABLES:
        # Table names are compile-time constants, not untrusted strings.
        rows[name]=db.execute("SELECT * FROM "+name+" ORDER BY id").fetchall()
    canonical=json.dumps(rows,sort_keys=True,ensure_ascii=True,
                         separators=(",",":")).encode("ascii")
    digest=sha256(canonical).hexdigest()
    return {"row_digest":digest,"counts":{k:len(v) for k,v in rows.items()},
            "tables":len(found),"foreign_key_errors":0,"integrity":"ok"}


def inspect_sqlite(root: Path, path: Path, *, immutable: bool=False) -> dict:
    path=guarded_path(root,path)
    if not path.is_file():
        raise Refused("R19_NON_REGULAR_SQLITE")
    try:
        with closing(_connection(path,immutable=immutable)) as db:
            return _inspect_open(db)
    except (sqlite3.DatabaseError,sqlite3.OperationalError) as exc:
        raise Refused("R19_SQLITE_UNREADABLE_OR_CORRUPT") from exc


def create_fixture(root: Path, *, rows: int=8) -> Path:
    root=root_guard(root)
    if not isinstance(rows,int) or not 1<=rows<=64:
        raise Refused("R19_BAD_SYNTHETIC_ROW_COUNT")
    for sub in ("active","backups","restores"):
        candidate=root/sub
        if candidate.exists() or candidate.is_symlink():
            raise Refused("R19_SANDBOX_ALREADY_INITIALIZED")
        candidate.mkdir()
    path=guarded_path(root,root/"active"/"synthetic_active.sqlite3",
                      allow_missing_leaf=True)
    with closing(sqlite3.connect(path,timeout=4)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript("""
            CREATE TABLE users(id INTEGER PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE couples(id INTEGER PRIMARY KEY,
              user_id INTEGER NOT NULL REFERENCES users(id), value TEXT NOT NULL);
            CREATE TABLE decisions(id INTEGER PRIMARY KEY,
              couple_id INTEGER NOT NULL REFERENCES couples(id), value TEXT NOT NULL);
            CREATE TABLE outcome_reviews(id INTEGER PRIMARY KEY,
              decision_id INTEGER NOT NULL REFERENCES decisions(id), value TEXT NOT NULL);
            CREATE TABLE outcome_review_archives(id INTEGER PRIMARY KEY,
              decision_id INTEGER NOT NULL REFERENCES decisions(id), value TEXT NOT NULL);
            CREATE TABLE outcome_revisions(id INTEGER PRIMARY KEY,
              decision_id INTEGER NOT NULL REFERENCES decisions(id), value TEXT NOT NULL);
            CREATE TABLE compromise_records(id INTEGER PRIMARY KEY,
              decision_id INTEGER NOT NULL REFERENCES decisions(id), value TEXT NOT NULL);
            CREATE TABLE auth_sessions(id INTEGER PRIMARY KEY,
              user_id INTEGER NOT NULL REFERENCES users(id), value TEXT NOT NULL);
        """)
        with db:
            for i in range(1,rows+1):
                token=f"{MAGIC}_RECORD_{i}"
                for name in TABLES:
                    if name=="users":
                        db.execute("INSERT INTO users(id,value) VALUES (?,?)",(i,token))
                    elif name=="couples":
                        db.execute("INSERT INTO couples(id,user_id,value) VALUES (?,?,?)",
                                   (i,i,token))
                    elif name=="decisions":
                        db.execute("INSERT INTO decisions(id,couple_id,value) VALUES (?,?,?)",
                                   (i,i,token))
                    elif name=="auth_sessions":
                        db.execute("INSERT INTO auth_sessions(id,user_id,value) VALUES (?,?,?)",
                                   (i,i,token))
                    else:
                        db.execute("INSERT INTO "+name+
                                   "(id,decision_id,value) VALUES (?,?,?)",
                                   (i,i,token))
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    assert_synthetic_source(root)
    snap=inspect_sqlite(root,path)
    if snap["counts"] != {name:rows for name in TABLES}:
        raise Refused("R19_FIXTURE_MISMATCH")
    return path


def _backup_name(backup_id: str) -> str:
    if not re.fullmatch(r"[0-9a-f]{24}",backup_id):
        raise Refused("R19_INVALID_ID")
    return "synthetic_snapshot_"+backup_id+".sqlite3"


def preflight(root: Path) -> Path:
    folder=assert_backup_dir(root)
    for file in folder.iterdir():
        guarded_path(root,file)
        if file.name.endswith((".partial",".intent.json")):
            raise Refused("R19_UNFINISHED_BACKUP_REQUIRES_MANUAL_REVIEW")
        # Fail-closed for any nonstandard file type/name in synthetic archive.
        if not (BACKUP_NAME.fullmatch(file.name) or
                (file.name.endswith(".verified.json") and
                 BACKUP_NAME.fullmatch(file.name[:-len(".verified.json")]))):
            raise Refused("R19_UNKNOWN_BACKUP_ARTIFACT")
        if not file.is_file():
            raise Refused("R19_NON_REGULAR_BACKUP_ARTIFACT")
    return folder


def create_backup(root: Path, *, failpoint: Callable[[str],None] | None=None,
                  backup_id: str | None=None) -> Path:
    """Synthetic snapshot with explicit crash windows and audit artifacts.

    Stages: after_intent, after_reserve, after_copy, after_sync, after_rename,
    after_manifest. Do not automatically clean orphan partial or intents.
    """
    root=root_guard(root)
    source=assert_synthetic_source(root)
    folder=preflight(root)
    name=_backup_name(backup_id or secrets.token_hex(12))
    final=guarded_path(root,folder/name,allow_missing_leaf=True)
    partial=guarded_path(root,folder/(name+".partial"),allow_missing_leaf=True)
    intent=guarded_path(root,folder/(name+".intent.json"),allow_missing_leaf=True)
    manifest=guarded_path(root,folder/(name+".verified.json"),allow_missing_leaf=True)
    if any(p.exists() or p.is_symlink() for p in (final,partial,intent,manifest)):
        raise Refused("R19_BACKUP_ARTIFACT_COLLISION")
    baseline=inspect_sqlite(root,source)
    def stage(name):
        if failpoint is not None:failpoint(name)
    json_exclusive(intent,{"kind":"synthetic_backup_intent","id":name,
                           "mode":"SYNTHETIC_ONLY","baseline_digest":baseline["row_digest"]})
    stage("after_intent")
    with partial.open("xb"):
        pass
    stage("after_reserve")
    try:
        with closing(_connection(source)) as src:
            with closing(sqlite3.connect(partial,timeout=4)) as dst:
                src.backup(dst,pages=0)
                dst.commit()
    except sqlite3.DatabaseError as exc:
        raise Refused("R19_BACKUP_API_FAILED") from exc
    stage("after_copy")
    sync_file(partial)
    stage("after_sync")
    verified=inspect_sqlite(root,partial,immutable=True)
    # Atomic SQLite backup may reflect a consistent newer commit than preflight;
    # do not assume byte equivalence with a WAL-mode source database.
    if verified["integrity"]!="ok" or verified["foreign_key_errors"]!=0:
        raise Refused("R19_BACKUP_NOT_CONSISTENT")
    if final.exists():
        raise Refused("R19_BACKUP_DESTINATION_EXISTS")
    os.rename(partial,final)
    sync_parent_if_supported(final)
    stage("after_rename")
    final_verified=inspect_sqlite(root,final,immutable=True)
    if final_verified!=verified:
        raise Refused("R19_PUBLISHED_BACKUP_CHANGED")
    manifest_data={
        "kind":"synthetic_verified_backup","id":name,"source":"synthetic_active.sqlite3",
        "mode":"SYNTHETIC_ONLY","snapshot":final_verified,"sha256":hash_file(final),
    }
    json_exclusive(manifest,manifest_data)
    stage("after_manifest")
    intent.unlink()
    sync_parent_if_supported(intent)
    return final


def verify_backup(root: Path, backup: Path) -> dict:
    root=root_guard(root)
    folder=preflight(root)
    path=guarded_path(root,backup)
    if path.parent != folder or not BACKUP_NAME.fullmatch(path.name):
        raise Refused("R19_UNEXPECTED_BACKUP_PATH")
    manifest=guarded_path(root,folder/(path.name+".verified.json"))
    try:
        document=json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError,ValueError) as exc:
        raise Refused("R19_BACKUP_MANIFEST_MISSING_OR_CORRUPT") from exc
    if (not isinstance(document,dict) or
        document.get("kind")!="synthetic_verified_backup" or
        document.get("id")!=path.name or
        document.get("source")!="synthetic_active.sqlite3" or
        document.get("mode")!="SYNTHETIC_ONLY"):
        raise Refused("R19_UNTRUSTED_BACKUP_MANIFEST")
    actual_hash=hash_file(path)
    if actual_hash!=document.get("sha256"):
        raise Refused("R19_BACKUP_SHA256_DRIFT")
    actual=inspect_sqlite(root,path,immutable=True)
    if actual!=document.get("snapshot"):
        raise Refused("R19_BACKUP_CONTENT_DRIFT")
    return actual


RESTORED_NAME = re.compile(r"^synthetic_restored_synthetic_snapshot_([0-9a-f]{24})\.sqlite3$")


def restore_preflight(root: Path) -> Path:
    folder=assert_restore_dir(root)
    for file in folder.iterdir():
        guarded_path(root,file)
        if file.name.endswith((".restore.partial",".restore.intent.json")):
            raise Refused("R19_UNFINISHED_RESTORE_REQUIRES_MANUAL_REVIEW")
        if not (RESTORED_NAME.fullmatch(file.name) or
                (file.name.endswith(".restored.verified.json") and
                 RESTORED_NAME.fullmatch(file.name[:-len(".restored.verified.json")]))):
            raise Refused("R19_UNKNOWN_RESTORE_ARTIFACT")
        if not file.is_file():
            raise Refused("R19_NON_REGULAR_RESTORE_ARTIFACT")
    return folder


def restore_backup(root: Path, backup: Path, *, restore_id: str|None=None,
                   failpoint: Callable[[str],None]|None=None) -> Path:
    """Restore into a separate new synthetic file; never overwrite active DB.

    Intent stays on a crash, including after rename but before verification.
    """
    root=root_guard(root)
    expected=verify_backup(root,backup)
    folder=restore_preflight(root)
    ident=restore_id or secrets.token_hex(12)
    name="synthetic_restored_"+_backup_name(ident)
    final=guarded_path(root,folder/name,allow_missing_leaf=True)
    partial=guarded_path(root,folder/(name+".restore.partial"),allow_missing_leaf=True)
    intent=guarded_path(root,folder/(name+".restore.intent.json"),allow_missing_leaf=True)
    stamp=guarded_path(root,folder/(name+".restored.verified.json"),
                       allow_missing_leaf=True)
    if any(p.exists() or p.is_symlink() for p in (final,partial,intent,stamp)):
        raise Refused("R19_RESTORE_WOULD_OVERWRITE")
    def stage(name):
        if failpoint is not None: failpoint(name)
    json_exclusive(intent,{"kind":"synthetic_restore_intent",
                           "id":name,"mode":"SYNTHETIC_ONLY",
                           "expected_digest":expected["row_digest"]})
    stage("after_restore_intent")
    with partial.open("xb"):pass
    stage("after_restore_reserve")
    try:
        with closing(_connection(backup,immutable=True)) as src:
            with closing(sqlite3.connect(partial,timeout=4)) as dst:
                src.backup(dst,pages=0)
                dst.commit()
    except sqlite3.DatabaseError as exc:
        raise Refused("R19_RESTORE_API_FAILED") from exc
    stage("after_restore_copy")
    sync_file(partial)
    stage("after_restore_sync")
    if inspect_sqlite(root,partial,immutable=True)!=expected:
        raise Refused("R19_RESTORED_CONTENT_MISMATCH")
    if final.exists():
        raise Refused("R19_RESTORE_WOULD_OVERWRITE")
    os.rename(partial,final)
    sync_parent_if_supported(final)
    stage("after_restore_rename")
    if inspect_sqlite(root,final,immutable=True)!=expected:
        raise Refused("R19_RESTORED_FINAL_MISMATCH")
    json_exclusive(stamp,{"kind":"synthetic_verified_restore",
                          "id":name,"mode":"SYNTHETIC_ONLY",
                          "sha256":hash_file(final),
                          "row_digest":expected["row_digest"]})
    stage("after_restore_manifest")
    intent.unlink()
    sync_parent_if_supported(intent)
    return final
