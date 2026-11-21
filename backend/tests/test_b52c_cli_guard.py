"""G01 B5.2C: fail-closed ordinary Alembic commands, no database access.

Checks a staged copy of the exact review-branch env.py. All Alembic script
folders are created under private TemporaryDirectory; no project database is
opened, created, or passed into command.* calls. No migration code is run.
"""
from __future__ import annotations

import ast
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from alembic import command
from alembic.config import Config

REL = Path('migrations') / 'env.py'
EXPECTED_NOTICE = 'STOP: BTWN G01 Alembic environment is disabled for ordinary CLI use'
REQUIRED_HEADER = 'BTWN G01 migration environment -- ordinary Alembic CLI is DISABLED.'


class G01AlembicCLIGuard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.file = Path(__file__).resolve().parents[1] / REL
        cls.source = cls.file.read_text(encoding='utf-8')
        assert REQUIRED_HEADER in cls.source, 'review-branch fail-closed env.py is not installed'
        cls.astree = ast.parse(cls.source)
        # Fail closed if implementation changes. First executable statement must
        # be a top-level raise, before *any* imports, path handling, or DB I/O.
        cls.assert_guard_placement()

    @classmethod
    def assert_guard_placement(cls):
        nodes = cls.astree.body
        if not nodes or not isinstance(nodes[0], ast.Expr) or not isinstance(nodes[0].value, ast.Constant):
            raise AssertionError('missing module docstring')
        if len(nodes) != 2 or not isinstance(nodes[1], ast.Raise):
            raise AssertionError('unconditional guard must be first and only executable operation')

    def test_guard_no_default_path_or_override(self):
        self.assertNotIn('DEFAULT_LOCAL_DB', self.source)
        self.assertNotIn('COUPLEJUDGE_MIGRATION_SQLITE_PATH', self.source)
        self.assertNotIn('create_engine(', self.source)
        self.assertNotIn('context.run_migrations(', self.source)

    def _invoke_ordinary_alembic_command(self, action, *args, offline=False):
        with tempfile.TemporaryDirectory(prefix='BTWN_G01_B52C_CLI_DENY_') as d:
            root = Path(d)
            script_folder = root / 'isolated_alembic_script'
            script_folder.mkdir()
            (script_folder / 'versions').mkdir()
            shutil.copyfile(self.file, script_folder / 'env.py')
            # Deliberately no sqlalchemy.url and no DB file anywhere in the
            # freshly created temp folder.
            cfg = Config()
            cfg.set_main_option('script_location', str(script_folder))
            nonexistent = root / 'DO_NOT_CREATE.sqlite3'
            env = os.environ.copy()
            env['COUPLEJUDGE_MIGRATION_SQLITE_PATH'] = str(nonexistent)
            with patch.dict(os.environ, env, clear=True):
                with self.assertRaisesRegex(RuntimeError, EXPECTED_NOTICE):
                    action(cfg, *args, **({"sql": True} if offline else {}))
            self.assertFalse(nonexistent.exists(), 'Alembic unexpectedly created a database')
            self.assertEqual(
                sorted(p.name for p in root.iterdir()),
                ['isolated_alembic_script'],
                'unexpected file created outside script folder',
            )

    def test_current_refused_without_opening_database(self):
        self._invoke_ordinary_alembic_command(command.current)

    def test_stamp_base_refused_without_opening_database(self):
        self._invoke_ordinary_alembic_command(command.stamp, 'base')

    def test_upgrade_head_refused_without_opening_database(self):
        self._invoke_ordinary_alembic_command(command.upgrade, 'head')

    def test_offline_stamp_refused_without_opening_database(self):
        self._invoke_ordinary_alembic_command(command.stamp, 'base', offline=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
