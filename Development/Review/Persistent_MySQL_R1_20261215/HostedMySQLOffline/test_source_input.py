"""Local synthetic-file tests for the offline source input boundary."""
import os
from pathlib import Path
import tempfile
import unittest

from authorization import Hold, digest
from source_input import stage_source_at
from test_mutation_recipe import BODY, fixture, run


class SourceInputTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        (self.path / "payload").write_bytes(BODY)
        self.fd = os.open(self.path, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, self.fd)

    def stage(self, basename="payload", recipe=None, sha=None):
        return stage_source_at(self.fd, basename, expected_sha256=sha or digest(BODY),
                               recipe=fixture()[1] if recipe is None else recipe)

    def test_frozen_snapshot_external_fixture_entry(self):
        scenario, recipe = fixture()
        result = self.stage(recipe=recipe)
        (self.path / "payload").write_bytes(b"changed after reading")
        self.assertEqual(run(scenario, recipe, source=result)["runtime_authorization"], "HOLD")
        self.assertGreater(os.fstat(self.fd).st_ino, 0)

    def test_requires_direct_basename_and_directory_fd(self):
        for name in ("", ".", "..", "./payload", "other\\payload", "/payload", "bad\0name"):
            with self.subTest(name=name), self.assertRaises(Hold):
                self.stage(name)
        with (self.path / "payload").open("rb") as regular, self.assertRaisesRegex(Hold, "not a directory"):
            stage_source_at(regular.fileno(), "payload", expected_sha256=digest(BODY), recipe=fixture()[1])

    def test_rejects_symlink_directory_and_fifo(self):
        (self.path / "link").symlink_to("payload")
        (self.path / "directory").mkdir()
        os.mkfifo(self.path / "fifo")
        for name in ("link", "directory", "fifo"):
            with self.subTest(name=name), self.assertRaises(Hold):
                self.stage(name)

    def test_pin_failure_closes_child_but_not_owner_fd(self):
        (self.path / "payload").write_bytes(b"changed")
        live = set(os.listdir("/proc/self/fd"))
        with self.assertRaisesRegex(Hold, "recipe source drift"):
            self.stage(sha=digest(b"changed"))
        self.assertEqual(set(os.listdir("/proc/self/fd")), live)
        self.assertGreater(os.fstat(self.fd).st_ino, 0)
