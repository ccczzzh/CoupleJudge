"""Inactive local worker launcher. Expected digests come only from trusted review.

A reviewed immutable launch directory and interpreter installation remain
mandatory. This gates direct executable and entry bytes, not image/stdlib
provenance or process-tree containment. No registration or callable CLI.
"""
import hashlib
import os
import stat
import subprocess
import sys
from contextlib import nullcontext

from authorization import Hold, digest, hex64, need
from hosted_worker_deadline import await_worker_exit, start_worker_budget
from hosted_worker_input import sealed_grant_input

_MAX_EXECUTABLE = 64 * 1024 * 1024
_MAX_ENTRY = 32 * 1024


def _checked_interpreter(path, expected):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and 0 < before.st_size <= _MAX_EXECUTABLE
             and before.st_mode & 0o111 and not before.st_mode & 0o022,
             "unsupported specialty interpreter file")
        sha = hashlib.sha256()
        seen = 0
        while chunk := os.read(fd, 64 * 1024):
            seen += len(chunk)
            need(seen <= before.st_size, "specialty interpreter size changed")
            sha.update(chunk)
        after = os.fstat(fd)
        need((after.st_size, after.st_mode, after.st_mtime_ns, after.st_ctime_ns)
             == (before.st_size, before.st_mode, before.st_mtime_ns, before.st_ctime_ns)
             and seen == before.st_size and sha.hexdigest() == expected,
             "specialty interpreter does not match reviewed bytes")
        return fd
    except BaseException:
        os.close(fd)
        raise


def run_pinned_worker(*, interpreter, interpreter_sha256, entry, entry_sha256, output_fd,
                      private_input=None):
    """Run one pinned child and return its original deadline, not evidence.

    Entry is an already admitted immutable byte string. It must not spawn
    descendants. The actual trusted caller and origin of the two expected
    digests are deployment prerequisites, never derived from child output.
    """
    need(sys.platform == "linux" and type(interpreter) is str and os.path.isabs(interpreter)
         and type(entry) is bytes and 0 < len(entry) <= _MAX_ENTRY
         and hex64(interpreter_sha256) and hex64(entry_sha256)
         and type(output_fd) is int and output_fd >= 3,
         "specialty launcher requires reviewed Linux inputs")
    need(digest(entry) == entry_sha256, "specialty entry does not match reviewed bytes")
    try:
        need(stat.S_ISFIFO(os.fstat(output_fd).st_mode), "specialty output must use a pipe")
        source = entry.decode("utf-8", errors="strict")
        need("\0" not in source, "invalid specialty entry source")
        fd = _checked_interpreter(interpreter, interpreter_sha256)
        try:
            # Actual exec uses the verified open descriptor instead of reopening
            # the incoming path. Python also receives the original absolute argv[0].
            with (nullcontext(subprocess.DEVNULL) if private_input is None
                  else sealed_grant_input(private_input)) as stdin:
                deadline = start_worker_budget()
                child = subprocess.Popen(
                    [interpreter, "-I", "-S", "-B", "-c", source],
                    executable=f"/proc/self/fd/{fd}", stdin=stdin,
                    stdout=output_fd, stderr=subprocess.DEVNULL, cwd="/",
                    env={}, close_fds=True, pass_fds=(fd,),
                )
        finally:
            os.close(fd)
        await_worker_exit(child, deadline_ns=deadline)
        return deadline
    except (OSError, ValueError):
        raise Hold("specialty worker launch unavailable") from None
