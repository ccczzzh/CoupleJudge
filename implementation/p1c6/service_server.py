"""P1C-6 long-lived dedicated OS-account SQLite service (TEMP LAB ONLY).

A separate service-account process is the only unprivileged principal that
can open its private vault/SERVICE_ONLY.sqlite3. Other app-account processes
may perform ONLY fixed read/count and append-test-marker operations over
native Linux SO_PEERCRED or Windows SID-impersonated named-pipe JSON IPC.
No raw SQL, no arbitrary paths, no schema changes, no migration/backup.
Supervisor identity is distinct from app SID/UID and alone may FENCE, ACK,
query status and shutdown. All operations serialized in ONE service process.
Restart with any existing state file conservatively enters LOCKOUT.
"""
from __future__ import annotations
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import stat
import sys
from native_transport import ServerTransport,PeerError,temp_root

DB_NAME="SERVICE_ONLY.sqlite3"
STATE_NAME="mode.json"
class Refused(RuntimeError):pass

class Service:
    def __init__(self,root,app_id,supervisor_id,service_id=None):
        self.root=temp_root(root)
        self.vault=self.root/"vault"
        st=self.vault.lstat()
        if self.vault.is_symlink() or not stat.S_ISDIR(st.st_mode):
            raise Refused("PRIVATE_VAULT_REQUIRED")
        self.db=self.vault/DB_NAME
        self.state=self.vault/STATE_NAME
        self.app_id=app_id
        self.supervisor_id=supervisor_id
        if app_id==supervisor_id:
            raise Refused("OS_APP_AND_SUPERVISOR_MUST_DIFFER")
        self.transport=ServerTransport(self.root,app_id,supervisor_id,service_id)
        self.ops=0
        self.mode="LOCKOUT"
        self.stopped=False
        self._initialize()

    def _persist(self):
        temp=self.vault/(".p1c6-"+str(os.getpid())+".tmp")
        with temp.open("x",encoding="utf8") as writer:
            json.dump({"mode":self.mode,"production":False,
                       "migration_authorized":False,
                       "generation":os.getpid()},writer)
            writer.write("\n")
            writer.flush()
            os.fsync(writer.fileno())
        os.replace(temp,self.state)

    def _initialize(self):
        if self.state.exists() or self.db.exists():
            # Persisted state cannot be resumed OPEN by merely restarting
            # or crashing the service, even when prior mode was OPEN.
            if not self.db.is_file() or self.db.is_symlink():
                raise Refused("PERSISTENT_DB_NOT_REGULAR")
            self.mode="LOCKOUT"
            self._persist()
        else:
            if not self.state.parent.is_dir():
                raise Refused("MISSING_VAULT")
            old=os.umask(0o077)
            try:
                with closing(sqlite3.connect(self.db,timeout=4)) as db:
                    db.execute("PRAGMA journal_mode=DELETE")
                    db.execute("CREATE TABLE events(id INTEGER PRIMARY KEY,"
                               "note TEXT NOT NULL)")
                    db.execute("INSERT INTO events(note) VALUES('P1C6_INIT')")
                    db.commit()
            finally:os.umask(old)
            self.mode="OPEN"
            self._persist()
        # Only the service identity can read this path. Do not return it via IPC.
        if not self.db.is_file():
            raise Refused("DB_INIT_FAILED")

    def _count(self):
        # No user-supplied DB URL or SQL. mode=rw prohibits DB recreation.
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=rw",
                                     uri=True,timeout=4)) as db:
            if db.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
                raise Refused("DB_INTEGRITY_FAILED")
            names=tuple(x[0] for x in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"))
            if names!=("events",):
                raise Refused("UNRECOGNIZED_SCHEMA")
            return db.execute("SELECT count(*) FROM events").fetchone()[0]

    def _append(self):
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=rw",
                                     uri=True,timeout=4)) as db:
            db.execute("INSERT INTO events(note) VALUES ('P1C6_NATIVE_IPC')")
            db.commit()
        return self._count()

    def dispatch(self,identity,pid,packet,generation):
        # Signed OS target PID generation is read in the transport for
        # evidence, NOT accepted from a client-provided claim.
        if generation<=0 or pid<=0:
            raise Refused("KERNEL_PEER_GENERATION_UNREADABLE")
        op=packet["op"]
        if op not in ("count","append","status","fence","ack","stop"):
            raise Refused("UNKNOWN_OPERATION_NO_ARBITRARY_SQL")
        if "sql" in packet:
            raise Refused("SQL_PAYLOAD_NEVER_ALLOWED")
        if identity==self.app_id:
            if op not in ("count","append"):
                raise Refused("APP_CANNOT_CONTROL_MAINTENANCE")
            if self.mode!="OPEN":
                raise Refused("APP_DB_OPERATION_FENCED")
            self.ops+=1
            value=self._count() if op=="count" else self._append()
            return {"ok":True,"value":value}
        if identity!=self.supervisor_id:
            raise Refused("UNKNOWN_OS_PEER_IDENTITY")
        if op not in ("status","fence","ack","stop"):
            raise Refused("SUPERVISOR_MUST_NOT_BYPASS_APP_DB_ROLE")
        if op=="status":
            return {"ok":True,"value":{
                "mode":self.mode,"approved":False,
                "migration_authorized":False,"db_count":self._count(),
                "native_peer_os_identity_checked":True,
                "serialized_service_requests":self.ops,
                "db_owned_by_dedicated_os_identity":True}}
        if op=="fence":
            if self.mode!="OPEN":
                raise Refused("FENCE_REQUIRES_OPEN")
            self.mode="FENCED"
            self._persist()
            return {"ok":True,"value":"FENCED"}
        if op=="ack":
            if self.mode!="FENCED":
                raise Refused("ACK_REQUIRES_FENCED")
            # There is only one connection-serving thread and all SQLite
            # connections use a context-managed explicit close. No active
            # worker requests can be simultaneously in critical section.
            self.mode="LOCKOUT"
            self._persist()
            return {"ok":True,"value":"LOCKOUT"}
        if op=="stop":
            self.stopped=True
            return {"ok":True,"value":"STOPPING"}
        raise Refused("DEFAULT_DENY")

    def serve(self):
        try:
            while not self.stopped:
                try:
                    self.transport.once(self._handle)
                except (PeerError,OSError,EOFError):
                    # A broken single client connection is no basis for
                    # relaxing mode. Preserve current mode and continue;
                    # not a production request/connection exhaustion policy.
                    continue
        finally:self.transport.close()

    def _handle(self,identity,pid,packet,generation):
        try:return self.dispatch(identity,pid,packet,generation)
        except (Refused,PeerError,ValueError,sqlite3.Error) as exc:
            return {"ok":False,"error":str(exc)[:100]}

def run(argv):
    if len(argv) != 5:
        raise Refused("EXACT_FIVE_TEST_ARGUMENTS_REQUIRED")
    root,app,supervisor,service=argv[1:]
    if sys.platform.startswith("linux"):
        app,supervisor=int(app),int(supervisor)
        service=None
    elif sys.platform!="win32":
        raise Refused("UNSUPPORTED_OS")
    svc=Service(root,app,supervisor,service)
    svc.serve()
    return 0

if __name__=="__main__":
    try:raise SystemExit(run(sys.argv))
    except (Refused,PeerError,OSError,sqlite3.Error,ValueError) as exc:
        print("P1C6_SERVICE_FAILURE="+str(exc)[:120],file=sys.stderr,flush=True)
        raise SystemExit(92)
