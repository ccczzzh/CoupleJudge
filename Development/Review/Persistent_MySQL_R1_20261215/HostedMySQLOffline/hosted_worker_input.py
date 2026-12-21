"""Offline Linux-only grant byte handoff, not a source of trust or authorization."""
import fcntl
import os
import stat
from contextlib import contextmanager

from authorization import Hold, MAX_GRANT, need


def _full_seals():
    return (fcntl.F_SEAL_WRITE | fcntl.F_SEAL_GROW |
            fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_SEAL)


@contextmanager
def sealed_grant_input(raw):
    """Own the anonymous descriptor; only the launched worker receives it as stdin."""
    need(type(raw) is bytes and 0 < len(raw) <= MAX_GRANT,
         "invalid private grant input size")
    try:
        fd = os.memfd_create("cj-specialty-input", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
        try:
            need(not os.get_inheritable(fd), "private grant descriptor is inheritable")
            need(os.write(fd, raw) == len(raw), "incomplete private grant staging")
            fcntl.fcntl(fd, fcntl.F_ADD_SEALS, _full_seals())
            yield fd
        finally:
            os.close(fd)
    except (AttributeError, OSError):
        raise Hold("sealed private grant input unavailable") from None


def read_sealed_grant(fd):
    """Read only the sealed, bounded input. The bootstrap still authenticates it."""
    try:
        before = os.fstat(fd)
        need(stat.S_ISREG(before.st_mode), "private grant input is not regular")
        seals = fcntl.fcntl(fd, fcntl.F_GET_SEALS)
        required = _full_seals()
        need(seals & required == required, "private grant input is not fully sealed")
        size = os.fstat(fd).st_size
        need(0 < size <= MAX_GRANT, "invalid sealed grant input size")
        raw = os.pread(fd, size + 1, 0)
        need(len(raw) == size, "incomplete sealed grant input")
        return raw
    except (AttributeError, OSError):
        raise Hold("sealed private grant input unavailable") from None
