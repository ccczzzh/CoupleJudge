"""P1C-2 TEMP maintenance policy tests (not OS peer tests).

Native peer identity and process isolation are verified by run_lab.py. Here
the MaintenanceServer policy is exercised directly to prove LOCKOUT, target
confinement, backup immutability and denial of all real migration actions.
"""
from __future__ import annotations
from contextlib import closing
import hashlib
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"p1b4"))
from native_ipc import NativeRefused
from maintenance_server import (MaintenanceServer,MAINTENANCE_OWNER,
                                 TARGET_NAME,BACKUP_NAME)


class MaintenancePolicy(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="BTWN_P1B4_P1C2_")
        self.root=Path(self.tmp.name)
        self.db=self.root/TARGET_NAME
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("CREATE TABLE events (id INTEGER PRIMARY KEY, note TEXT NOT NULL)")
            db.execute("INSERT INTO events(note) VALUES ('SYNTHETIC')")
            db.commit()
        self.pid=os.getpid()
        self.server=MaintenanceServer(self.root,{
            "api-worker":self.pid,
            MAINTENANCE_OWNER:self.pid,
        })
        self.b=self.server.broker
        for name in ("api-worker",MAINTENANCE_OWNER):
            self.b.register(name,self.pid,self.server.secret_registry[name][1])

    def tearDown(self):self.tmp.cleanup()

    def invoke(self,operation,target=None,owner=MAINTENANCE_OWNER):
        return self.server._dispatch(
            owner,self.pid,self.server.secret_registry[owner][1],
            {"op":operation,"args":[str(target or self.db)]})

    def lockout(self):
        self.b.fence()
        self.b.ack("api-worker",self.pid,
                   self.server.secret_registry["api-worker"][1])
        self.b.ack(MAINTENANCE_OWNER,self.pid,
                   self.server.secret_registry[MAINTENANCE_OWNER][1])
        self.assertEqual(self.b.snapshot()["mode"],"LOCKOUT")

    def deny(self,action,expected=None):
        with self.assertRaises(NativeRefused) as caught:action()
        if expected:self.assertEqual(str(caught.exception),expected)

    def test_01_requires_full_lockout(self):
        self.deny(lambda:self.invoke("maintenance_probe"),
                  "MAINTENANCE_REQUIRES_FULL_LOCKOUT_AND_DRAIN")

    def test_02_unknown_migration_not_in_whitelist(self):
        self.deny(lambda:self.invoke("migrate"),
                  "MAINTENANCE_PEER_OPERATION_DENIED")

    def test_03_maintenance_agent_cannot_acquire_business_session(self):
        self.deny(lambda:self.server._dispatch(
            MAINTENANCE_OWNER,self.pid,
            self.server.secret_registry[MAINTENANCE_OWNER][1],
            {"op":"acquire","args":["api"]}),
            "MAINTENANCE_PEER_OPERATION_DENIED")

    def test_04_lockout_authorizes_temp_integrity_probe(self):
        self.lockout()
        result=self.invoke("maintenance_probe")
        self.assertEqual(result["rows"],1)
        self.assertEqual(result["decision"],"TEMP_READ_ONLY_PREFLIGHT_PASS")
        self.assertIs(result["migration_authorized"],False)
        self.assertIs(result["release_authorized"],False)

    def test_05_non_maintenance_worker_never_gets_probe(self):
        self.lockout()
        self.deny(lambda:self.invoke("maintenance_probe",owner="api-worker"),
                  "MAINTENANCE_OWNER_OS_PEER_REQUIRED")

    def test_06_external_path_denied(self):
        self.lockout()
        self.deny(lambda:self.invoke("maintenance_probe",self.root.parent/"outside.sqlite3"))

    def test_07_unknown_filename_denied(self):
        self.lockout()
        other=self.root/"unknown.sqlite3"
        other.write_bytes(self.db.read_bytes())
        self.deny(lambda:self.invoke("maintenance_probe",other),
                  "MAINTENANCE_TARGET_NOT_DISPOSABLE_TEMP")

    def test_08_actual_disposable_sqlite_backup(self):
        self.lockout()
        result=self.invoke("maintenance_backup")
        backup=self.root/BACKUP_NAME
        self.assertTrue(backup.is_file())
        self.assertEqual(result["rows"],1)
        self.assertEqual(result["sha256"],hashlib.sha256(backup.read_bytes()).hexdigest())
        self.assertIs(result["release_authorized"],False)
        with closing(sqlite3.connect(backup)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM events").fetchone()[0],1)

    def test_09_backup_replay_denied(self):
        self.lockout()
        self.invoke("maintenance_backup")
        self.deny(lambda:self.invoke("maintenance_backup"),
                  "TEMP_BACKUP_ALREADY_PUBLISHED")

    def test_10_existing_destination_never_overwritten(self):
        self.lockout()
        backup=self.root/BACKUP_NAME
        backup.write_bytes(b"PRESERVE_OLD_BACKUP")
        self.deny(lambda:self.invoke("maintenance_backup"),
                  "BACKUP_DESTINATION_NOT_FRESH")
        self.assertEqual(backup.read_bytes(),b"PRESERVE_OLD_BACKUP")

    def test_11_fence_but_outstanding_lease_prevents_lockout(self):
        grant=self.b.acquire("api-worker",self.pid,
                             self.server.secret_registry["api-worker"][1],"api")
        self.b.fence()
        with self.assertRaises(Exception):
            self.b.ack("api-worker",self.pid,
                       self.server.secret_registry["api-worker"][1])
        self.deny(lambda:self.invoke("maintenance_backup"),
                  "MAINTENANCE_REQUIRES_FULL_LOCKOUT_AND_DRAIN")
        self.b.release("api-worker",self.pid,
                       self.server.secret_registry["api-worker"][1],grant)

    def test_12_extra_schema_rejected(self):
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("CREATE TABLE unapproved_data (id INTEGER)")
        self.lockout()
        self.deny(lambda:self.invoke("maintenance_probe"),
                  "UNKNOWN_SYNTHETIC_DATABASE_SCHEMA")

    def test_13_missing_maintenance_peer_is_denied(self):
        with tempfile.TemporaryDirectory(prefix="BTWN_P1B4_P1C2_") as other:
            with self.assertRaises(NativeRefused):
                MaintenanceServer(other,{"api-worker":self.pid})

    def test_14_original_python_gate_cannot_become_enabled(self):
        backend=HERE.parents[1]/"backend"
        sys.path.insert(0,str(backend))
        try:
            from p1c_gate import require_entrypoint,EntrypointDenied
            with self.assertRaises(EntrypointDenied):
                require_entrypoint("sqlite_alembic_env")
            with self.assertRaises(EntrypointDenied):
                require_entrypoint("baseline_existing_db")
        finally:
            sys.path.remove(str(backend))

    def test_15_g01_migration_is_never_an_operation(self):
        self.lockout()
        self.deny(lambda:self.invoke("upgrade_0009"),
                  "MAINTENANCE_PEER_OPERATION_DENIED")


if __name__=="__main__":unittest.main()
