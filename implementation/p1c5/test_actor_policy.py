"""P1C-5 fixed-operation SQLite actor rejects unsafe inputs.

These tests use separate disposable TEMP databases. They are NOT
evidence of a secure production SQLite access service or IPC policy.
"""
from __future__ import annotations

from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest

from service_actor import DB_NAME,fixture_root,run

class FixedServiceActor(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="BTWN_P1C5_")
        self.root=Path(self.tmp.name)
        (self.root/"vault").mkdir()
        (self.root/"PUBLIC_MARKER.txt").write_bytes(b"P1C5 TEST MARKER")
    def tearDown(self):
        self.tmp.cleanup()
    def test_01_disposable_db_create_and_query(self):
        self.assertEqual(run(self.root,"init"),0)
        self.assertEqual(run(self.root,"verify1"),0)
    def test_02_allowlisted_service_append(self):
        self.assertEqual(run(self.root,"init"),0)
        self.assertEqual(run(self.root,"append"),0)
        self.assertEqual(run(self.root,"verify2"),0)
    def test_03_duplicate_init_denied(self):
        self.assertEqual(run(self.root,"init"),0)
        with self.assertRaises(RuntimeError):
            run(self.root,"init")
    def test_04_unknown_operation_denied(self):
        for action in ("migrate","alembic_upgrade","arbitrary_sql","exec","DROP"):
            with self.subTest(action=action),self.assertRaises(RuntimeError):
                run(self.root,action)
    def test_05_production_temp_root_denied(self):
        with self.assertRaises(RuntimeError):
            fixture_root(Path(tempfile.gettempdir()))
    def test_06_missing_vault_denied(self):
        (self.root/"vault").rmdir()
        with self.assertRaises(RuntimeError):
            run(self.root,"init")
    def test_07_missing_database_cannot_be_implicitly_created(self):
        with self.assertRaises(RuntimeError):
            run(self.root,"append")
        self.assertFalse((self.root/"vault"/DB_NAME).exists())
    def test_08_unexpected_schema_is_not_accepted(self):
        path=self.root/"vault"/DB_NAME
        with closing(sqlite3.connect(path)) as db:
            db.execute("CREATE TABLE unrelated(k TEXT)")
            db.commit()
        with self.assertRaises(sqlite3.Error):
            run(self.root,"append")
    def test_09_owner_probe_can_open_disposable_db(self):
        self.assertEqual(run(self.root,"init"),0)
        self.assertEqual(run(self.root,"probe"),84)
    def test_10_probe_requires_public_marker_read(self):
        self.assertEqual(run(self.root,"init"),0)
        (self.root/"PUBLIC_MARKER.txt").write_bytes(b"WRONG")
        self.assertEqual(run(self.root,"probe"),82)
    def test_11_symlink_alias_root_denied(self):
        # Probe with existing ordinary nested directories instead of
        # requiring Windows symlink privileges on a hosted runner.
        nested=self.root/"nested"
        nested.mkdir()
        with self.assertRaises(RuntimeError):
            fixture_root(nested)
    def test_12_no_unrestricted_maintenance_permission(self):
        from service_actor import run
        with self.assertRaises(RuntimeError):
            run(self.root,"backup_production")
        with self.assertRaises(RuntimeError):
            run(self.root,"0009")
        self.assertFalse((self.root/"vault"/DB_NAME).exists())

if __name__=="__main__":unittest.main()
