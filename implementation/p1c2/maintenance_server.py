"""P1C-2 OS-peer-authenticated maintenance laboratory, TEMP-ONLY.

This extends the P1B-4 native IPC (Linux SO_PEERCRED / Windows pipe client PID)
and its P1B-3 lease/physical-pool roster. A single supervised maintenance peer
may check and back up a brand-new disposable SQLite fixture ONLY after FENCE,
all ACKs, zero active/idle tracked connections, and LOCKOUT.

Nothing here makes original scripts runnable. The 16 P1C-1 original entrypoint
hard stops remain in force; neither this test broker nor an environment variable
may unlock them. A raw/unmanaged sqlite3 connection can still bypass the ledger.
NOT production authorization; NOT power-loss or TOCTOU proof.
"""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"p1b4"))
from native_ipc import Server, NativeRefused

MAINTENANCE_OWNER="maintenance-agent"
TARGET_NAME="P1C2_SYNTHETIC.sqlite3"
BACKUP_NAME="P1C2_BACKUP.sqlite3"
TEMP_PARTIAL="P1C2_BACKUP.partial.sqlite3"
OPS=frozenset(("maintenance_probe","maintenance_backup"))


def _is_reparse(info):
    return bool(getattr(info,"st_file_attributes",0) &
                getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0))


class MaintenanceServer(Server):
    """Tight operation boundary: preflight and backup of fixture, never migration."""

    def __init__(self,root,registry):
        if MAINTENANCE_OWNER not in registry:
            raise NativeRefused("MAINTENANCE_PEER_REQUIRED")
        super().__init__(root,registry)
        self.backup_performed=False
        self.operations=[]

    def _ready(self,owner):
        if owner != MAINTENANCE_OWNER:
            raise NativeRefused("MAINTENANCE_OWNER_OS_PEER_REQUIRED")
        snap=self.broker.snapshot()
        if (snap["mode"]!="LOCKOUT" or
            snap["leases"]!=0 or snap["checkedout"]!=0 or
            snap["physical_open"]!=0 or snap["unknown"] or
            snap["lost_os_generation"] or
            set(snap["registered"])!=set(self.registry)):
            raise NativeRefused("MAINTENANCE_REQUIRES_FULL_LOCKOUT_AND_DRAIN")
        return snap

    def _target(self,source):
        if type(source) is not str or len(source)>1024:
            raise NativeRefused("INVALID_MAINTENANCE_TARGET")
        try:
            provided=Path(source)
            info=provided.lstat()
            real=provided.resolve(strict=True)
            expected=self.root.resolve(strict=True)/TARGET_NAME
        except (OSError,ValueError,RuntimeError) as exc:
            raise NativeRefused("TARGET_NOT_PRESENT") from exc
        if (provided.is_symlink() or _is_reparse(info) or
            not stat.S_ISREG(info.st_mode) or
            real!=expected or provided.name!=TARGET_NAME or
            provided.parent.resolve(strict=True)!=self.root.resolve(strict=True)):
            raise NativeRefused("MAINTENANCE_TARGET_NOT_DISPOSABLE_TEMP")
        return real

    def _integrity(self,source):
        with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True,
                                        timeout=3)) as db:
            db.execute("PRAGMA query_only=ON")
            verdict=db.execute("PRAGMA integrity_check").fetchone()[0]
            if verdict!="ok":
                raise NativeRefused("SYNTHETIC_SOURCE_INTEGRITY_FAILURE")
            names=tuple(sorted(x[0] for x in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")))
            if names!=("events",):
                raise NativeRefused("UNKNOWN_SYNTHETIC_DATABASE_SCHEMA")
            count=db.execute("SELECT count(*) FROM events").fetchone()[0]
            return {"integrity":"ok","table":"events","rows":count}

    def _dispatch(self,owner,pid,secret,packet):
        op=packet.get("op")
        if op not in OPS:
            # The maintenance peer is not allowed to acquire API/Auth leases,
            # register arbitrary physical handles or call data/migration ops.
            if owner==MAINTENANCE_OWNER and op not in ("register","ack","snapshot"):
                raise NativeRefused("MAINTENANCE_PEER_OPERATION_DENIED")
            return super()._dispatch(owner,pid,secret,packet)
        args=packet.get("args",[])
        if type(args) is not list or len(args)!=1:
            raise NativeRefused("MAINTENANCE_TARGET_ARGUMENT_REQUIRED")
        self._ready(owner)
        src=self._target(args[0])
        proof=self._integrity(src)
        if op=="maintenance_probe":
            self.operations.append("probe")
            return {"decision":"TEMP_READ_ONLY_PREFLIGHT_PASS",
                    "integrity":proof["integrity"],
                    "rows":proof["rows"],
                    "release_authorized":False,
                    "migration_authorized":False}
        if self.backup_performed:
            raise NativeRefused("TEMP_BACKUP_ALREADY_PUBLISHED")
        dest=self.root/BACKUP_NAME
        partial=self.root/TEMP_PARTIAL
        if dest.exists() or dest.is_symlink() or partial.exists() or partial.is_symlink():
            raise NativeRefused("BACKUP_DESTINATION_NOT_FRESH")
        # This code is for brand-new TEMP fixtures only. TOCTOU-resistant
        # handle-anchored Windows production backup is a separate open gate.
        fd=os.open(partial,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        os.close(fd)
        try:
            with closing(sqlite3.connect(src.as_uri()+"?mode=ro",uri=True,timeout=3)) as read:
                with closing(sqlite3.connect(str(partial),timeout=3)) as write:
                    read.backup(write,pages=0)
                    write.commit()
            # _integrity is deliberately name-strict. Verify the backup by
            # immutable schema and data checks through a read-only SQLite URI.
            with closing(sqlite3.connect(partial.as_uri()+"?mode=ro",uri=True,timeout=3)) as verify:
                if verify.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
                    raise NativeRefused("BACKUP_INTEGRITY_FAILURE")
                rows=verify.execute("SELECT count(*) FROM events").fetchone()[0]
                if rows!=proof["rows"]:
                    raise NativeRefused("BACKUP_ROW_COUNT_CHANGED")
            with partial.open("r+b") as fp:
                os.fsync(fp.fileno())
            os.rename(partial,dest)
            self.backup_performed=True
            digest=hashlib.sha256(dest.read_bytes()).hexdigest()
            self.operations.append("backup")
            return {"decision":"TEMP_BACKUP_VALIDATED",
                    "filename":BACKUP_NAME,
                    "rows":proof["rows"],"sha256":digest,
                    "release_authorized":False,
                    "migration_authorized":False}
        except BaseException:
            # Deliberately preserve .partial on failure for inspection.
            raise


def main(root,registry,control):
    try:
        MaintenanceServer(root,registry).serve(control)
    finally:
        control.close()
