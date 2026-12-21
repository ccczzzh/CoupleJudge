"""Synthetic worker only. No GitHub, actual authorization, or backend access."""
import hashlib
import os
from unittest.mock import patch

from hosted_specialty_preflight import HostedInputEvidence
from hosted_worker_evidence import emit_specialty_evidence_from_private_input


def run():
    def fixture(raw, env, **kwargs):
        try:
            os.fstat(0)
        except OSError:
            pass
        else:
            raise AssertionError("private stdin was not closed before the fixture")
        return HostedInputEvidence(
            execution_status="NOT_EXECUTED", run_id="123", attempt=1,
            workflow_sha="a"*40, execution_sha="b"*40, source_sha="c"*40,
            dependency_lock_sha256="d"*64, payload_sha256=hashlib.sha256(raw).hexdigest(),
            tools=(("/usr/bin/test", "e"*64),),
        )

    with patch("hosted_worker_evidence.run_specialty_bootstrap", side_effect=fixture):
        emit_specialty_evidence_from_private_input({})
