"""Inactive #179/#180 private handoff; never publishes to GitHub or opens a job."""
import os
import stat
from dataclasses import asdict
from time import monotonic_ns

from authorization import Hold, canonical, gitsha, hex64, need
from hosted_specialty_bootstrap import run_specialty_bootstrap
from hosted_specialty_preflight import HostedInputEvidence
from hosted_worker_launcher import run_pinned_worker
from hosted_worker_input import read_sealed_grant

# Linux PIPE_BUF is at least 4096 bytes for this stage's anonymous pipe.
_MAX_FRAME = 4096


def _frame(value):
    need(type(value) is HostedInputEvidence and value.execution_status == "NOT_EXECUTED"
         and type(value.run_id) is str and 0 < len(value.run_id) <= 19
         and value.run_id.isascii() and value.run_id.isdecimal() and not value.run_id.startswith("0")
         and type(value.attempt) is int and value.attempt == 1
         and all(gitsha(x) for x in (value.workflow_sha, value.execution_sha, value.source_sha))
         and all(hex64(x) for x in (value.dependency_lock_sha256, value.payload_sha256)),
         "invalid specialty evidence identity")
    tools = value.tools
    need(type(tools) is tuple and 0 < len(tools) <= 16
         and all(type(row) is tuple and len(row) == 2 and type(row[0]) is str
                 and 0 < len(row[0]) <= 160 and row[0].isascii() and row[0].isprintable()
                 and row[0].startswith("/") and hex64(row[1]) for row in tools)
         and len({row[0] for row in tools}) == len(tools)
         and tuple(sorted(tools)) == tools, "invalid specialty tool evidence")
    payload = canonical(asdict(value))
    need(0 < len(payload) <= _MAX_FRAME, "specialty evidence frame too large")
    return payload


def emit_specialty_evidence(raw, env, **bootstrap_kwargs):
    """Worker-side handoff. Existing #179 still owns all authorization checks."""
    try:
        need(stat.S_ISFIFO(os.fstat(1).st_mode), "missing private worker pipe")
        value = run_specialty_bootstrap(raw, env, **bootstrap_kwargs)
        payload = _frame(value)
        need(os.write(1, payload) == len(payload), "short specialty evidence write")
    except OSError:
        raise Hold("specialty child evidence unavailable") from None


def emit_specialty_evidence_from_private_input(env, **bootstrap_kwargs):
    """Fixed worker-side route; the trusted installation supplies all other inputs."""
    try:
        raw = read_sealed_grant(0)
        os.close(0)
    except OSError:
        raise Hold("private grant input close unavailable") from None
    emit_specialty_evidence(raw, env, **bootstrap_kwargs)


def _read_private_frame(fd, deadline_ns):
    data = bytearray()
    while True:
        need(monotonic_ns() < deadline_ns, "late specialty evidence")
        try:
            chunk = os.read(fd, _MAX_FRAME + 1 - len(data))
        except OSError:
            raise Hold("specialty evidence pipe unavailable or writer remains open") from None
        need(len(data) + len(chunk) <= _MAX_FRAME, "specialty evidence frame too large")
        if not chunk:
            return bytes(data)
        data.extend(chunk)


def evaluate_pinned_worker(expected, *, interpreter, interpreter_sha256, entry, entry_sha256,
                           private_input=None):
    """Return only the immutable expected receipt after exact private matching.

    Expected must come from independent parent-side pins, never worker output.
    Byte equality against one canonical frame rejects duplicates, trailing bytes,
    unexpected fields and partial receipts without parsing worker-controlled JSON.
    """
    expected_bytes = _frame(expected)
    try:
        reader, writer = os.pipe2(os.O_CLOEXEC)
    except OSError:
        raise Hold("specialty evidence pipe unavailable") from None
    try:
        try:
            os.set_blocking(reader, False)
            deadline = run_pinned_worker(
                interpreter=interpreter, interpreter_sha256=interpreter_sha256,
                entry=entry, entry_sha256=entry_sha256, output_fd=writer,
                **({} if private_input is None else {"private_input": private_input}),
            )
        finally:
            os.close(writer)
        received = _read_private_frame(reader, deadline)
        need(received == expected_bytes, "specialty evidence does not match reviewed Run and pins")
        need(monotonic_ns() < deadline, "late specialty evidence")
        return expected
    except OSError:
        raise Hold("specialty evidence handoff unavailable") from None
    finally:
        os.close(reader)
