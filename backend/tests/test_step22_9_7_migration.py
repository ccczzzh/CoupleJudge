"""Offline SQLite migration regression: backup, preserved rows and bad-version refusal."""
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from uuid import uuid4

BACKEND = Path(__file__).resolve().parents[1]


class TestAuthSessionsMigration(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix="cj_wechat_login_")
        self.path = Path(self.folder.name) / "case.sqlite3"

    def tearDown(self):
        self.folder.cleanup()

    def command(self, *args):
        env = os.environ.copy()
        env["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = str(self.path)
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, *args], cwd=BACKEND, env=env,
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90,
        )

    def test_upgrade_preserves_user_and_decision_and_creates_backup(self):
        init = self.command("-m", "alembic", "-c", "alembic.ini", "upgrade", "0007_decision_invitations")
        self.assertEqual(init.returncode, 0, init.stderr)
        uid = uuid4().hex
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("INSERT INTO users (user_id,user_name,role,is_couple_linked,long_distance) VALUES (?,?,'user',0,0)", (uid, "before-login"))
            db.commit()
        upgraded = self.command("-m", "scripts.upgrade_step22_9_7")
        self.assertEqual(upgraded.returncode, 0, upgraded.stderr)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT version_num FROM alembic_version").fetchone()[0], "0008_wechat_auth_sessions")
            self.assertEqual(db.execute("SELECT user_name FROM users WHERE user_id=?", (uid,)).fetchone()[0], "before-login")
            self.assertEqual(db.execute("SELECT count(*) FROM auth_sessions").fetchone()[0], 0)
        backups = list((self.path.parent / "backups").glob("*_before_step22_9_7_*.sqlite3"))
        self.assertEqual(len(backups), 1)
        with closing(sqlite3.connect(backups[0])) as backup:
            self.assertNotIn("auth_sessions", {r[0] for r in backup.execute("SELECT name FROM sqlite_master WHERE type='table'")})
        self.assertEqual(self.command("-m", "alembic", "-c", "alembic.ini", "check").returncode, 0)
        self.assertNotEqual(self.command("-m", "scripts.upgrade_step22_9_7").returncode, 0)

    def test_wrong_version_does_not_modify_or_create_backup(self):
        self.assertEqual(self.command("-m", "alembic", "-c", "alembic.ini", "upgrade", "0006_decision_constraints").returncode, 0)
        self.assertNotEqual(self.command("-m", "scripts.upgrade_step22_9_7").returncode, 0)
        self.assertFalse((self.path.parent / "backups").exists())
