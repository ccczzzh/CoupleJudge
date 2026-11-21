"""P1C-5 disposable SQLite actor: only a dedicated OS identity can open vault.

Exactly four fixed test operations; no SQL input, network, migration,
service installation, real database path or production admission. When a
different process runs this identical code under an ordinary app account,
the OS must deny its direct SQLite access. File paths are rooted at a newly
created BTWN_P1C5_* TEMP tree and a fixed 'vault/SERVICE_ONLY.sqlite3'.
"""
from __future__ import annotations

from contextlib import closing
import os
from pathlib import Path
import sqlite3
import stat
import sys
import tempfile

DB_NAME="SERVICE_ONLY.sqlite3"
PUBLIC_NAME="PUBLIC_MARKER.txt"

def fixture_root(arg):
    path=Path(os.path.abspath(str(arg)))
    try:
        resolved=path.resolve(strict=True)
        allowed={Path(tempfile.gettempdir()).resolve(strict=True)}
        # The different Windows logon accounts have different per-user TEMP
        # paths. The *only* common root permitted is Windows system TEMP,
        # and only on this exact ephemeral hosted test runner.
        if (os.name=="nt" and
            os.environ.get("GITHUB_ACTIONS")=="true" and
            os.environ.get("GITHUB_REPOSITORY")=="ccczzzh/CoupleJudge" and
            os.environ.get("RUNNER_OS")=="Windows"):
            allowed.add((Path(os.environ.get("SystemRoot",r"C:\Windows"))/
                         "Temp").resolve(strict=True))
        info=path.lstat()
    except (OSError,ValueError,RuntimeError) as exc:
        raise RuntimeError("P1C5_TEMP_ROOT_MISSING") from exc
    if (not path.name.startswith("BTWN_P1C5_")
        or resolved.parent not in allowed or
        path.is_symlink() or not stat.S_ISDIR(info.st_mode)):
        raise RuntimeError("P1C5_TEMP_ROOT_ONLY")
    return path

def safe_vault(root):
    vault=root/"vault"
    try:
        info=vault.lstat()
        if vault.is_symlink() or not stat.S_ISDIR(info.st_mode):
            raise RuntimeError("P1C5_VAULT_NOT_ORDINARY_DIRECTORY")
    except OSError as exc:
        raise RuntimeError("P1C5_VAULT_MISSING") from exc
    return vault

def safe_db(root,creating=False):
    database=safe_vault(root)/DB_NAME
    if creating:
        if database.exists() or database.is_symlink():
            raise RuntimeError("P1C5_DATABASE_ALREADY_EXISTS")
    else:
        try:
            st=database.lstat()
        except OSError as exc:
            raise RuntimeError("P1C5_DATABASE_MISSING") from exc
        if database.is_symlink() or not stat.S_ISREG(st.st_mode):
            raise RuntimeError("P1C5_DB_PATH_NOT_REGULAR")
    return database

def run(root,command):
    if command not in ("init","append","verify1","verify2","probe"):
        raise RuntimeError("P1C5_OPERATION_NOT_ALLOWLISTED")
    root=fixture_root(root)
    if command=="probe":
        # This must run under the ordinary app identity, not the service.
        with (root/PUBLIC_NAME).open("rb") as marker:
            if marker.read(4)!=b"P1C5":
                return 82
        try:
            fd=os.open(safe_vault(root)/DB_NAME,os.O_RDWR)
        except PermissionError:
            return 77  # Public marker is readable; protected DB is not.
        except OSError:
            return 83  # Unexpected missing/broken path is NOT a PASS.
        else:
            os.close(fd)
            return 84  # FAIL: app opened private database.
    if command=="init":
        target=safe_db(root,creating=True)
        previous=os.umask(0o077)
        try:
            with closing(sqlite3.connect(str(target),timeout=3)) as db:
                db.execute("PRAGMA journal_mode=DELETE")
                db.execute("CREATE TABLE events(id INTEGER PRIMARY KEY,note TEXT)")
                db.execute("INSERT INTO events(note) VALUES ('SERVICE_INIT')")
                db.commit()
        finally:
            os.umask(previous)
        return 0
    target=safe_db(root)
    # mode=rw must NEVER create a DB in case permissions or paths drift.
    with closing(sqlite3.connect(target.as_uri()+"?mode=rw",uri=True,timeout=3)) as db:
        if command=="append":
            db.execute("INSERT INTO events(note) VALUES ('SERVICE_ONLY_WRITE')")
            db.commit()
        count=db.execute("SELECT count(*) FROM events").fetchone()[0]
    expected={"append":2,"verify1":1,"verify2":2}[command]
    return 0 if count==expected else 86

def main():
    if len(sys.argv)!=3:
        return 91
    try:
        return run(sys.argv[1],sys.argv[2])
    except (RuntimeError,OSError,sqlite3.Error):
        # Denial signals are deliberately nonzero; never print database data.
        return 92

if __name__=="__main__":
    raise SystemExit(main())
