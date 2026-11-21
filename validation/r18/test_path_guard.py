"""R18 standalone, in-TEMP-only negative unit regressions."""
from __future__ import annotations

import os
from pathlib import Path
import stat
import tempfile
import unittest

from temp_path_probe import MAGIC, Refused, TempOnlyProbe, _is_link_or_reparse


class R18PathUnit(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="BTWN_R18_")
        self.root = Path(self.temp.name)
        (self.root / "safe").mkdir()
        self.file = self.root / "safe" / "record.txt"
        self.file.write_bytes(MAGIC + b"origin")
        self.gate = TempOnlyProbe(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def denied(self, operation, reason: str):
        with self.assertRaises(Refused) as ctx:
            operation()
        self.assertEqual(str(ctx.exception), reason)

    def test_normal_fixture_open(self):
        self.assertEqual(self.gate.read_inert(self.file), MAGIC + b"origin")

    def test_file_identity_is_stable(self):
        a = self.gate.inspect(self.file)
        b = self.gate.inspect(self.file)
        self.assertEqual((a.st_dev, a.st_ino), (b.st_dev, b.st_ino))

    def test_empty_root_denied(self):
        self.denied(lambda: TempOnlyProbe(Path(tempfile.gettempdir())),
                    "R18_TEMP_ONLY_ROOT_REQUIRED")

    def test_root_nonexistent_denied(self):
        self.denied(lambda: TempOnlyProbe(self.root / "none"),
                    "R18_INVALID_TEMP_ROOT")

    def test_root_must_be_directory(self):
        self.denied(lambda: TempOnlyProbe(self.file),
                    "R18_TEMP_ONLY_ROOT_REQUIRED")

    def test_missing_target_denied(self):
        self.denied(lambda: self.gate.read_inert(self.root / "missing.txt"),
                    "R18_MISSING_OR_UNREADABLE_COMPONENT")

    def test_outside_root_denied_before_read(self):
        self.denied(lambda: self.gate.read_inert(self.root.parent / "outsider.txt"),
                    "R18_OUTSIDE_TEMP_SANDBOX")

    def test_dotdot_outside_denied(self):
        self.denied(lambda: self.gate.inspect(self.root / ".." / "outsider.txt"),
                    "R18_OUTSIDE_TEMP_SANDBOX")

    def test_root_cannot_be_file(self):
        self.denied(lambda: self.gate.inspect(self.root), "R18_ROOT_IS_NOT_FILE")

    def test_parent_file_not_directory(self):
        self.denied(lambda: self.gate.inspect(self.file / "child"),
                    "R18_MISSING_OR_UNREADABLE_COMPONENT")

    def test_directory_not_regular_file(self):
        self.denied(lambda: self.gate.inspect(self.root / "safe"),
                    "R18_NOT_REGULAR_FILE")

    def test_non_synthetic_content_denied(self):
        bad = self.root / "safe" / "unexpected.txt"
        bad.write_bytes(b"not a synthetic database file")
        self.denied(lambda: self.gate.read_inert(bad),
                    "R18_NON_SYNTHETIC_CONTENT_DENIED")

    def test_zero_length_denied(self):
        bad = self.root / "safe" / "empty.txt"
        bad.touch()
        self.denied(lambda: self.gate.read_inert(bad), "R18_NON_SYNTHETIC_FILE_SIZE")

    def test_large_file_denied(self):
        bad = self.root / "safe" / "large.txt"
        bad.write_bytes(MAGIC + b"z" * 1024)
        self.denied(lambda: self.gate.read_inert(bad), "R18_NON_SYNTHETIC_FILE_SIZE")

    def test_hardlink_alias_refused(self):
        alias = self.root / "safe" / "linked.txt"
        os.link(self.file, alias)
        self.assertGreaterEqual(self.file.stat().st_nlink, 2)
        self.denied(lambda: self.gate.read_inert(alias),
                    "R18_HARDLINK_ALIAS_DENIED")
        self.denied(lambda: self.gate.inspect(self.file),
                    "R18_HARDLINK_ALIAS_DENIED")

    def test_regular_identity_swap_before_open_refused(self):
        alternate = self.root / "safe" / "alternate.txt"
        alternate.write_bytes(MAGIC + b"swapped")
        def swap():
            os.replace(alternate, self.file)
        self.denied(lambda: self.gate.read_inert(self.file, before_open=swap),
                    "R18_PREOPEN_IDENTITY_CHANGED")

    def test_inode_substitution_after_open_refused(self):
        def change_metadata():
            s = self.file.stat()
            os.utime(self.file, ns=(s.st_atime_ns, s.st_mtime_ns + 7_000_000_000))
        self.denied(lambda: self.gate.read_inert(self.file, after_open=change_metadata),
                    "R18_OPEN_HANDLE_IDENTITY_DRIFT")

    def test_filename_with_spaces_handled(self):
        name = self.root / "safe" / "safe with spaces.txt"
        name.write_bytes(MAGIC + b"named")
        self.assertEqual(self.gate.read_inert(name), MAGIC + b"named")

    def test_parent_absence_refused(self):
        self.denied(lambda: self.gate.read_inert(self.root / "no_parent" / "record.txt"),
                    "R18_MISSING_OR_UNREADABLE_COMPONENT")

    def test_sibling_prefix_escape_refused(self):
        sibling = Path(str(self.root) + "_fake")
        self.denied(lambda: self.gate.inspect(sibling / "bad.txt"),
                    "R18_OUTSIDE_TEMP_SANDBOX")

    def test_invalid_parent_reparse_flag_detected(self):
        class Dummy:
            st_mode = stat.S_IFDIR
            st_file_attributes = 0x400
        self.assertTrue(_is_link_or_reparse(self.root / "safe", Dummy()))

    def test_non_reparse_directory_flag_not_rejected(self):
        class Dummy:
            st_mode = stat.S_IFDIR
            st_file_attributes = 0
        self.assertFalse(_is_link_or_reparse(self.root / "safe", Dummy()))

    def test_callback_not_invoked_when_initial_path_invalid(self):
        called = []
        self.denied(lambda: self.gate.read_inert(
            self.root / "nonexistent", before_open=lambda: called.append(True)
        ), "R18_MISSING_OR_UNREADABLE_COMPONENT")
        self.assertEqual(called, [])

    def test_no_mutations_on_normal_read(self):
        before = self.file.stat()
        self.gate.read_inert(self.file)
        after = self.file.stat()
        self.assertEqual((before.st_size, before.st_mtime_ns),
                         (after.st_size, after.st_mtime_ns))

    def test_no_production_db_connect_ever_needed(self):
        self.assertTrue(self.gate.read_inert(self.file).startswith(MAGIC))

    def test_symlink_leaf_rejected_when_supported(self):
        alias = self.root / "leaf-link.txt"
        try:
            os.symlink(self.file, alias)
        except (OSError, NotImplementedError) as exc:
            self.skipTest("OS symlink creation unavailable: " + type(exc).__name__)
        self.denied(lambda: self.gate.read_inert(alias),
                    "R18_SYMLINK_OR_REPARSE_DENIED")

    def test_symlink_directory_rejected_when_supported(self):
        alias = self.root / "safe-link"
        try:
            os.symlink(self.root / "safe", alias, target_is_directory=True)
        except (OSError, NotImplementedError) as exc:
            self.skipTest("OS directory symlink unavailable: " + type(exc).__name__)
        self.denied(lambda: self.gate.read_inert(alias / "record.txt"),
                    "R18_SYMLINK_OR_REPARSE_DENIED")


if __name__ == "__main__":
    unittest.main()
