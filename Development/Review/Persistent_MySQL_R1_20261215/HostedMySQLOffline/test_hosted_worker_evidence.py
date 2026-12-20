"""Synthetic evidence only; local child / parent are real, authorization is mocked."""
import hashlib
import os
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from authorization import Hold, digest
from hosted_specialty_preflight import HostedInputEvidence
import hosted_worker_evidence as handoff


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.python = str(Path(sys.executable).resolve())
        cls.python_hash = hashlib.sha256(Path(cls.python).read_bytes()).hexdigest()

    def setUp(self):
        self.expected = HostedInputEvidence("21", 1, "a"*40, "b"*40, "c"*40,
                                            "d"*64, "e"*64, (("/usr/bin/mount", "f"*64),))

    def launch(self, source):
        return handoff.evaluate_pinned_worker(
            self.expected, interpreter=self.python, interpreter_sha256=self.python_hash,
            entry=source, entry_sha256=digest(source),
        )

    @staticmethod
    def emit(payload):
        return ("import os; os.write(1," + repr(payload) + ")").encode()

    def test_real_worker_adapter_calls_bootstrap_and_exact_private_frame_matches(self):
        here = str(Path(__file__).resolve().parent)
        value = repr(self.expected)
        source = (
            f"import sys; sys.path.insert(0,{here!r}); "
            "from unittest.mock import patch; from hosted_specialty_preflight import HostedInputEvidence; "
            "from hosted_worker_evidence import emit_specialty_evidence; "
            f"with_placeholder = {value}; "
            "stub = patch('hosted_worker_evidence.run_specialty_bootstrap', return_value=with_placeholder).start(); "
            "emit_specialty_evidence(b'fixture', {}, marker_root='fixture'); "
            "stub.assert_called_once_with(b'fixture', {}, marker_root='fixture')"
        ).encode()
        self.assertIs(self.launch(source), self.expected)

    def test_nonmatching_run_or_version_is_rejected(self):
        for field, value in (("run_id", "22"), ("execution_sha", "9"*40)):
            with self.subTest(field=field):
                frame = handoff._frame(replace(self.expected, **{field: value}))
                with self.assertRaisesRegex(Hold, "reviewed Run and pins"):
                    self.launch(self.emit(frame))

    def test_zero_exit_without_evidence_is_not_accepted(self):
        with self.assertRaisesRegex(Hold, "reviewed Run and pins"):
            self.launch(b"pass")

    def test_extra_or_oversize_data_is_rejected(self):
        with self.assertRaisesRegex(Hold, "reviewed Run and pins"):
            self.launch(self.emit(handoff._frame(self.expected)+b"\n"))
        with self.assertRaisesRegex(Hold, "too large"):
            self.launch(self.emit(b"x"*4097))

    def test_bad_status_is_rejected_before_launch(self):
        with patch.object(handoff, "run_pinned_worker") as spawn:
            with self.assertRaisesRegex(Hold, "invalid specialty evidence"):
                handoff.evaluate_pinned_worker(
                    replace(self.expected, execution_status="EXECUTED"),
                    interpreter=self.python, interpreter_sha256=self.python_hash,
                    entry=b"pass", entry_sha256=digest(b"pass"),
                )
            spawn.assert_not_called()

    def test_late_exit_or_open_writer_cannot_supply_evidence(self):
        with patch.object(handoff, "run_pinned_worker", return_value=1), \
             patch.object(handoff, "monotonic_ns", return_value=1):
            with self.assertRaisesRegex(Hold, "late specialty evidence"):
                self.launch(b"pass")
        r,w = os.pipe2(os.O_CLOEXEC | os.O_NONBLOCK)
        try:
            with patch.object(handoff, "monotonic_ns", return_value=1):
                with self.assertRaisesRegex(Hold, "writer remains open"):
                    handoff._read_private_frame(r, 2)
        finally:
            os.close(w)
            os.close(r)
