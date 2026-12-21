import fcntl
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from authorization import Hold, MAX_GRANT
from hosted_specialty_preflight import HostedInputEvidence
from hosted_worker_evidence import (
    emit_specialty_evidence_from_private_input, evaluate_pinned_worker,
)
from hosted_worker_input import read_sealed_grant, sealed_grant_input


class PrivateInputTests(unittest.TestCase):
    def test_sealed_max_input_and_descriptor_ownership(self):
        raw = b"x" * MAX_GRANT
        with sealed_grant_input(raw) as fd:
            self.assertFalse(os.get_inheritable(fd))
            self.assertEqual(read_sealed_grant(fd), raw)
            with self.assertRaises(PermissionError):
                os.pwrite(fd, b"y", 0)
        with self.assertRaises(OSError):
            os.fstat(fd)

    def test_parent_rejects_missing_empty_oversized_and_mutable_input(self):
        for raw in (None, b"", b"x" * (MAX_GRANT + 1), bytearray(b"x")):
            with self.subTest(kind=type(raw)):
                with self.assertRaises(Hold):
                    with sealed_grant_input(raw):
                        self.fail("invalid staging succeeded")

    def test_child_rejects_pipe_regular_file_and_incomplete_seals(self):
        reader, writer = os.pipe()
        fd = os.memfd_create("test-unsealed", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
        try:
            os.write(fd, b"fixture")
            fcntl.fcntl(fd, fcntl.F_ADD_SEALS, fcntl.F_SEAL_GROW)
            with tempfile.TemporaryFile() as regular:
                for bad in (-1, reader, regular.fileno(), fd):
                    with self.subTest(fd=bad), self.assertRaises(Hold):
                        read_sealed_grant(bad)
        finally:
            for owned in (reader, writer, fd):
                os.close(owned)

    def test_worker_closes_input_before_dispatch_and_keeps_authorization_in_bootstrap(self):
        with patch("hosted_worker_evidence.read_sealed_grant", return_value=b"fixture") as read:
            with patch("hosted_worker_evidence.os.close") as close:
                def observe(raw, env, **kwargs):
                    close.assert_called_once_with(0)
                    self.assertEqual((raw, env, kwargs), (b"fixture", {"run": "test"}, {}))
                    raise Hold("fixture authorization rejected")
                with patch("hosted_worker_evidence.emit_specialty_evidence", side_effect=observe):
                    with self.assertRaisesRegex(Hold, "fixture authorization rejected"):
                        emit_specialty_evidence_from_private_input({"run": "test"})
        read.assert_called_once_with(0)

    def test_real_local_fd_and_private_receipt(self):
        root = str(Path(__file__).resolve().parent)
        interpreter = Path(sys.executable).resolve()
        raw = b"synthetic input passed only through stdin"
        entry = (f"import sys; sys.path.insert(0, {root!r})\n"
                 "import hashlib, os\n"
                 "from hosted_worker_preflight_fixture import run\n"
                 "run()\n").encode()
        receipt = HostedInputEvidence(
            execution_status="NOT_EXECUTED", run_id="123", attempt=1,
            workflow_sha="a"*40, execution_sha="b"*40, source_sha="c"*40,
            dependency_lock_sha256="d"*64, payload_sha256=hashlib.sha256(raw).hexdigest(),
            tools=(("/usr/bin/test", "e"*64),),
        )
        args = dict(interpreter=str(interpreter),
                    interpreter_sha256=hashlib.sha256(interpreter.read_bytes()).hexdigest(),
                    entry=entry, entry_sha256=hashlib.sha256(entry).hexdigest())
        self.assertIs(evaluate_pinned_worker(receipt, private_input=raw, **args), receipt)
        for invalid in (None, b"unmatched synthetic input"):
            with self.subTest(invalid=invalid), self.assertRaises(Hold):
                evaluate_pinned_worker(receipt, private_input=invalid, **args)
