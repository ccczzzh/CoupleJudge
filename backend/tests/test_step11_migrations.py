"""Step 11: fresh Alembic migration and safe baseline for existing SQLite."""
import os
from contextlib import closing
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session

from app.models import Base, User
from scripts.init_local_db import initialize_local_database

BACKEND = Path(__file__).resolve().parents[1]


class TestStep11Migrations(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.sqlite_file = Path(self.tmp.name) / "sample.sqlite3"

    def _run(self, *args):
        env = dict(os.environ)
        env["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = str(self.sqlite_file)
        # Force UTF-8 for subprocess stdout/stderr on Windows as well as Linux.
        # Without this, legacy Windows code pages can escape Chinese diagnostics
        # and make successful baseline commands fail after stamping.
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        return subprocess.run([sys.executable, *args], cwd=BACKEND, env=env,
                              text=True, capture_output=True, encoding="utf-8")

    def _db_rows(self):
        engine = create_engine(f"sqlite+pysqlite:///{self.sqlite_file.as_posix()}")
        try:
            with Session(engine) as session:
                return [row[0] for row in session.query(User.user_name).order_by(User.user_name)]
        finally:
            engine.dispose()

    def test_fresh_database_upgrade_creates_all_tables_and_version(self):
        result = self._run("-m", "alembic", "-c", "alembic.ini", "upgrade", "head")
        self.assertEqual(result.returncode, 0, result.stderr)
        engine = create_engine(f"sqlite+pysqlite:///{self.sqlite_file.as_posix()}")
        try:
            with engine.connect() as conn:
                self.assertEqual(set(inspect(conn).get_table_names()), set(Base.metadata.tables) | {"alembic_version"})
                rev = conn.exec_driver_sql("SELECT version_num FROM alembic_version").scalar()
                self.assertEqual(rev, "0007_decision_invitations")
        finally:
            engine.dispose()
        result = self._run("-m", "alembic", "-c", "alembic.ini", "check")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_existing_db_baseline_preserves_data_and_creates_backup(self):
        self.assertEqual(self._run("-m", "alembic", "-c", "alembic.ini", "upgrade", "0001_initial").returncode, 0)
        # Remove only the version marker to simulate the original Step 10 database.
        with closing(sqlite3.connect(self.sqlite_file)) as conn:
            conn.execute("DROP TABLE alembic_version")
        engine = create_engine(f"sqlite+pysqlite:///{self.sqlite_file.as_posix()}")
        try:
            with Session(engine) as session:
                session.add(User(user_name="留存测试", user_id=uuid4()))
                session.commit()
        finally:
            engine.dispose()
        before = self._db_rows()
        result = self._run("-m", "scripts.baseline_existing_db")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self._db_rows(), before)
        backup_files = list((self.sqlite_file.parent / "backups").glob("*.sqlite3"))
        self.assertEqual(len(backup_files), 1)
        with closing(sqlite3.connect(backup_files[0])) as conn:
            self.assertEqual(conn.execute("SELECT user_name FROM users").fetchone()[0], "留存测试")
        result = self._run("-m", "alembic", "-c", "alembic.ini", "current")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0001_initial", result.stdout)
        result = self._run("-m", "alembic", "-c", "alembic.ini", "upgrade", "head")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self._db_rows(), before)
        result = self._run("-m", "alembic", "-c", "alembic.ini", "check")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_incomplete_schema_without_stamping(self):
        with closing(sqlite3.connect(self.sqlite_file)) as conn:
            conn.execute("CREATE TABLE hello (id INTEGER)")
        result = self._run("-m", "scripts.baseline_existing_db")
        self.assertNotEqual(result.returncode, 0)
        with closing(sqlite3.connect(self.sqlite_file)) as conn:
            self.assertNotIn("alembic_version", {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")})

    def test_rejects_column_drift_without_stamping(self):
        self.assertEqual(self._run("-m", "alembic", "-c", "alembic.ini", "upgrade", "0001_initial").returncode, 0)
        # Remove only the version marker to simulate the original Step 10 database.
        with closing(sqlite3.connect(self.sqlite_file)) as conn:
            conn.execute("DROP TABLE alembic_version")
        with closing(sqlite3.connect(self.sqlite_file)) as conn:
            conn.execute("ALTER TABLE users ADD COLUMN unexpected TEXT")
        result = self._run("-m", "scripts.baseline_existing_db")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("列不一致", result.stderr)

    def test_rejects_repeat_baseline(self):
        self.assertEqual(self._run("-m", "alembic", "-c", "alembic.ini", "upgrade", "0001_initial").returncode, 0)
        # Remove only the version marker to simulate the original Step 10 database.
        with closing(sqlite3.connect(self.sqlite_file)) as conn:
            conn.execute("DROP TABLE alembic_version")
        self.assertEqual(self._run("-m", "scripts.baseline_existing_db").returncode, 0)
        result = self._run("-m", "scripts.baseline_existing_db")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("alembic_version", result.stderr)

    def test_baseline_downgrade_is_disabled(self):
        self.assertEqual(self._run("-m", "alembic", "-c", "alembic.ini", "upgrade", "head").returncode, 0)
        result = self._run("-m", "alembic", "-c", "alembic.ini", "downgrade", "base")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("禁止自动丢弃邀请回应记录", result.stderr)
        with closing(sqlite3.connect(self.sqlite_file)) as conn:
            self.assertEqual(conn.execute("SELECT version_num FROM alembic_version").fetchone()[0], "0007_decision_invitations")


if __name__ == "__main__":
    unittest.main()
