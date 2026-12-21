"""Only inert local Python fixtures. No real authorization or Runner."""
import hashlib
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from authorization import Hold, digest
import hosted_worker_launcher as launch


class LauncherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.python = str(Path(sys.executable).resolve())
        cls.sha = hashlib.sha256(Path(cls.python).read_bytes()).hexdigest()

    def setUp(self):
        self.read, self.write = os.pipe2(os.O_CLOEXEC)
        os.set_blocking(self.read, False)
        self.addCleanup(os.close, self.read)
        self.addCleanup(os.close, self.write)

    def run_fixture(self, source=b"print('fixture')", **override):
        argv = dict(interpreter=self.python, interpreter_sha256=self.sha,
                    entry=source, entry_sha256=digest(source), output_fd=self.write)
        return launch.run_pinned_worker(**(argv | override))

    def test_exact_pinned_fixture_has_isolated_flags_and_no_ambient_environment(self):
        source = b"import os,sys; print(int(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and set(os.environ) <= {'LC_CTYPE'}))"
        with patch.dict(os.environ, {"CJ_TEST_PARENT_ONLY": "present"}):
            deadline = self.run_fixture(source)
        self.assertGreater(deadline, 0)
        self.assertEqual(os.read(self.read, 8), b"1\n")

    def test_digest_mismatches_never_spawn(self):
        for key in ("entry_sha256", "interpreter_sha256"):
            with self.subTest(key=key), patch.object(launch.subprocess, "Popen") as popen:
                with self.assertRaisesRegex(Hold, "reviewed bytes"):
                    self.run_fixture(**{key: "0" * 64})
                popen.assert_not_called()

    def test_uses_original_deadline_for_owned_exit_gate(self):
        with patch.object(launch, "start_worker_budget", return_value=456) as clock, \
             patch.object(launch.subprocess, "Popen") as popen, \
             patch.object(launch, "await_worker_exit") as wait:
            self.assertEqual(self.run_fixture(), 456)
            clock.assert_called_once_with()
            wait.assert_called_once_with(popen.return_value, deadline_ns=456)
            self.assertRegex(popen.call_args.kwargs["executable"], r"^/proc/self/fd/[0-9]+$")
            self.assertEqual(len(popen.call_args.kwargs["pass_fds"]), 1)

    def test_nonzero_real_fixture_does_not_return_deadline(self):
        with self.assertRaisesRegex(Hold, "did not finish successfully"):
            self.run_fixture(b"raise SystemExit(3)")
