"""R19 synthetic SQLite backup/restore negative tests. NO original project DB."""
from __future__ import annotations
import json
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest

from sandbox import Refused, guarded_path, root_guard, assert_synthetic_source
from synthetic_backup import (
    MAGIC, TABLES, create_fixture, create_backup, verify_backup,
    restore_backup, inspect_sqlite, preflight, hash_file
)


class R19Contracts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="BTWN_R19_")
        self.root=Path(self.tmp.name)
        self.source=create_fixture(self.root)
    def tearDown(self):
        self.tmp.cleanup()
    def denied(self,fn,reason: str):
        with self.assertRaises(Refused) as x:
            fn()
        self.assertEqual(str(x.exception),reason)
    def test_initial_integrity(self):
        self.assertEqual(inspect_sqlite(self.root,self.source)["integrity"],"ok")
    def test_initial_tables(self):
        self.assertEqual(inspect_sqlite(self.root,self.source)["tables"],8)
    def test_initial_row_counts(self):
        self.assertTrue(all(v==8 for v in
            inspect_sqlite(self.root,self.source)["counts"].values()))
    def test_root_guard(self):
        self.assertEqual(root_guard(self.root),self.root)
    def test_temp_parent_refused(self):
        self.denied(lambda:root_guard(Path(tempfile.gettempdir())),
                    "R19_TEMP_ONLY_ROOT_REQUIRED")
    def test_missing_root_refused(self):
        self.denied(lambda:root_guard(self.root/"no"),
                    "R19_TEMP_ROOT_MISSING")
    def test_outside_target_refused(self):
        self.denied(lambda:guarded_path(self.root,self.root.parent/"outside.sqlite3"),
                    "R19_OUTSIDE_TEST_ROOT")
    def test_directory_component_missing_refused(self):
        self.denied(lambda:guarded_path(self.root,self.root/"no"/"foo.sqlite3"),
                    "R19_MISSING_PATH_COMPONENT")
    def test_hardlink_source_refused(self):
        alias=self.root/"active"/"hardlink.sqlite3"
        os.link(self.source,alias)
        self.denied(lambda:assert_synthetic_source(self.root),
                    "R19_HARDLINK_ALIAS_DENIED")
    def test_source_filename_fixed(self):
        self.assertEqual(self.source.name,"synthetic_active.sqlite3")
    def test_snapshot_without_source_change(self):
        before=inspect_sqlite(self.root,self.source)
        backup=create_backup(self.root)
        after=inspect_sqlite(self.root,self.source)
        self.assertEqual(before,after)
        self.assertEqual(verify_backup(self.root,backup),before)
    def test_two_backups_allowed_only_after_completion(self):
        a=create_backup(self.root)
        b=create_backup(self.root)
        self.assertNotEqual(a,b)
        self.assertEqual(verify_backup(self.root,a),verify_backup(self.root,b))
    def test_manifest_proves_hash(self):
        backup=create_backup(self.root)
        doc=json.loads((backup.parent/(backup.name+".verified.json")).read_text())
        self.assertEqual(doc["sha256"],hash_file(backup))
    def test_manifest_identifies_only_synthetic_source(self):
        backup=create_backup(self.root)
        doc=json.loads((backup.parent/(backup.name+".verified.json")).read_text())
        self.assertEqual(doc["source"],"synthetic_active.sqlite3")
        self.assertEqual(doc["mode"],"SYNTHETIC_ONLY")
    def test_completed_backup_has_no_partials(self):
        create_backup(self.root)
        self.assertFalse(list((self.root/"backups").glob("*.partial")))
    def test_completed_backup_has_no_intents(self):
        create_backup(self.root)
        self.assertFalse(list((self.root/"backups").glob("*.intent.json")))
    def test_preflight_with_clean_completed_snapshot(self):
        create_backup(self.root)
        self.assertEqual(preflight(self.root),self.root/"backups")
    def test_partial_blocks_new_backup(self):
        (self.root/"backups"/"unfinished.sqlite3.partial").write_text("unfinished")
        self.denied(lambda:create_backup(self.root),
                    "R19_UNFINISHED_BACKUP_REQUIRES_MANUAL_REVIEW")
    def test_intent_blocks_new_backup(self):
        (self.root/"backups"/"unfinished.sqlite3.intent.json").write_text("{}")
        self.denied(lambda:create_backup(self.root),
                    "R19_UNFINISHED_BACKUP_REQUIRES_MANUAL_REVIEW")
    def test_unknown_artifact_blocks_backup(self):
        (self.root/"backups"/"random.txt").write_text("unknown")
        self.denied(lambda:create_backup(self.root),"R19_UNKNOWN_BACKUP_ARTIFACT")
    def test_backup_id_invalid(self):
        self.denied(lambda:create_backup(self.root,backup_id="../evil"),
                    "R19_INVALID_ID")
    def test_backup_id_collision_refused(self):
        ident="a"*24
        a=create_backup(self.root,backup_id=ident)
        self.denied(lambda:create_backup(self.root,backup_id=ident),
                    "R19_BACKUP_ARTIFACT_COLLISION")
        self.assertTrue(a.exists())
    def test_backup_manifest_missing_refused(self):
        backup=create_backup(self.root)
        (backup.parent/(backup.name+".verified.json")).unlink()
        with self.assertRaises(Refused):
            verify_backup(self.root,backup)
    def test_manifest_corrupt_refused(self):
        backup=create_backup(self.root)
        (backup.parent/(backup.name+".verified.json")).write_text("invalid")
        self.denied(lambda:verify_backup(self.root,backup),
                    "R19_BACKUP_MANIFEST_MISSING_OR_CORRUPT")
    def test_manifest_forged_refused(self):
        backup=create_backup(self.root)
        file=backup.parent/(backup.name+".verified.json")
        doc=json.loads(file.read_text())
        doc["mode"]="PRODUCTION"
        file.write_text(json.dumps(doc))
        self.denied(lambda:verify_backup(self.root,backup),
                    "R19_UNTRUSTED_BACKUP_MANIFEST")
    def test_backup_hash_drift_refused(self):
        backup=create_backup(self.root)
        with backup.open("ab") as f:
            f.write(b"inject")
        self.denied(lambda:verify_backup(self.root,backup),
                    "R19_BACKUP_SHA256_DRIFT")
    def test_restore_to_new_target_and_validate(self):
        backup=create_backup(self.root)
        original=inspect_sqlite(self.root,self.source)
        restored=restore_backup(self.root,backup)
        self.assertEqual(inspect_sqlite(self.root,restored,immutable=True),original)
        self.assertEqual(inspect_sqlite(self.root,self.source),original)
        self.assertNotEqual(restored,self.source)
    def test_restore_does_not_overwrite(self):
        backup=create_backup(self.root)
        ident="b"*24
        restored=restore_backup(self.root,backup,restore_id=ident)
        before=hash_file(restored)
        self.denied(lambda:restore_backup(self.root,backup,restore_id=ident),
                    "R19_RESTORE_WOULD_OVERWRITE")
        self.assertEqual(hash_file(restored),before)
    def test_restore_refuses_corrupted_backup(self):
        backup=create_backup(self.root)
        with backup.open("ab") as f:f.write(b"bad")
        self.denied(lambda:restore_backup(self.root,backup),
                    "R19_BACKUP_SHA256_DRIFT")
    def test_restore_preserves_source(self):
        before=hash_file(self.source)
        backup=create_backup(self.root)
        restore_backup(self.root,backup)
        self.assertEqual(hash_file(self.source),before)
    def test_recovery_never_deletes_orphan_partial(self):
        class Interrupted(RuntimeError):pass
        def fail(name):
            if name=="after_reserve":raise Interrupted()
        with self.assertRaises(Interrupted):create_backup(self.root,failpoint=fail)
        partials=list((self.root/"backups").glob("*.partial"))
        self.assertEqual(len(partials),1)
        self.denied(lambda:create_backup(self.root),
                    "R19_UNFINISHED_BACKUP_REQUIRES_MANUAL_REVIEW")
        self.assertEqual(len(list((self.root/"backups").glob("*.partial"))),1)
    def test_after_copy_partial_must_be_manually_reviewed(self):
        class Interrupted(RuntimeError):pass
        def fail(name):
            if name=="after_copy":raise Interrupted()
        with self.assertRaises(Interrupted):create_backup(self.root,failpoint=fail)
        files=list((self.root/"backups").glob("*.partial"))
        self.assertEqual(len(files),1)
        # Even structurally valid incomplete snapshots must not be published.
        self.assertEqual(inspect_sqlite(self.root,files[0])["integrity"],"ok")
        self.denied(lambda:create_backup(self.root),
                    "R19_UNFINISHED_BACKUP_REQUIRES_MANUAL_REVIEW")
    def test_after_rename_without_manifest_blocks_next(self):
        class Interrupted(RuntimeError):pass
        def fail(name):
            if name=="after_rename":raise Interrupted()
        with self.assertRaises(Interrupted):create_backup(self.root,failpoint=fail)
        self.assertEqual(len(list((self.root/"backups").glob("*.intent.json"))),1)
        self.assertEqual(len(list((self.root/"backups").glob("*.sqlite3"))),1)
        self.denied(lambda:create_backup(self.root),
                    "R19_UNFINISHED_BACKUP_REQUIRES_MANUAL_REVIEW")
    def test_reject_broken_foreign_key(self):
        with closing(sqlite3.connect(self.source)) as db:
            db.execute("PRAGMA foreign_keys=OFF")
            db.execute("INSERT INTO couples(id,user_id,value) VALUES(999,999,'synthetic_bad')")
            db.commit()
        self.denied(lambda:inspect_sqlite(self.root,self.source),
                    "R19_SQLITE_FOREIGN_KEY_FAILURE")
    def test_reject_wrong_schema(self):
        with closing(sqlite3.connect(self.source)) as db:
            db.execute("CREATE TABLE synthetic_unexpected(id INTEGER)")
            db.commit()
        self.denied(lambda:inspect_sqlite(self.root,self.source),
                    "R19_SYNTHETIC_SCHEMA_MISMATCH")
    def test_no_real_user_data_fixture(self):
        with closing(sqlite3.connect(self.source)) as db:
            contents=[row[0] for row in db.execute("SELECT value FROM users")]
        self.assertTrue(all(x.startswith(MAGIC) for x in contents))
    def test_source_symlink_refused_if_available(self):
        original=self.source.with_name("preserved.sqlite3")
        self.source.rename(original)
        try:
            try:os.symlink(original,self.source)
            except (OSError,NotImplementedError) as exc:
                self.skipTest("symlink permission unavailable: "+type(exc).__name__)
            self.denied(lambda:create_backup(self.root),
                        "R19_REPARSE_OR_SYMLINK_DENIED")
        finally:
            if self.source.is_symlink():self.source.unlink()
            original.rename(self.source)
    def test_backup_dir_symlink_refused_if_available(self):
        backup=self.root/"backups"
        backup.rename(self.root/"backups_real")
        try:
            try:os.symlink(self.root/"backups_real",backup,target_is_directory=True)
            except (OSError,NotImplementedError) as exc:
                self.skipTest("symlink permission unavailable: "+type(exc).__name__)
            self.denied(lambda:create_backup(self.root),
                        "R19_REPARSE_OR_SYMLINK_DENIED")
        finally:
            if backup.is_symlink():backup.unlink()
            (self.root/"backups_real").rename(backup)

if __name__=="__main__":
    unittest.main()
