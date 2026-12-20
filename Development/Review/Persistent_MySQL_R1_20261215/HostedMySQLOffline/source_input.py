"""Review-only regular-file adapter for an already approved directory FD."""
import os
import stat

from authorization import Hold, need
from source_staging import stage_source


def stage_source_at(directory_fd, basename, *, expected_sha256, recipe):
    """Snapshot one direct child without resolving a symlink or walking a path.

    The caller owns and keeps the approved directory FD open for the call.
    This adapter authenticates bytes through the existing reviewed source and
    recipe pins; it does not attest file ownership or authorize live staging.
    """
    need(type(directory_fd) is int and directory_fd >= 0
         and type(basename) is str and basename not in ("", ".", "..")
         and not any(char in basename for char in ("/", "\\", "\x00")),
         "source input requires an approved directory FD and single basename")
    need(os.open in os.supports_dir_fd
         and all(hasattr(os, flag) for flag in ("O_NOFOLLOW", "O_NONBLOCK", "O_CLOEXEC")),
         "safe source input unavailable")
    try:
        need(stat.S_ISDIR(os.fstat(directory_fd).st_mode),
             "source input FD is not a directory")
        fd = os.open(basename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                     dir_fd=directory_fd)
        try:
            need(stat.S_ISREG(os.fstat(fd).st_mode), "source input is not a regular file")
            with os.fdopen(fd, "rb", closefd=False) as stream:
                return stage_source(stream, expected_sha256=expected_sha256, recipe=recipe)
        finally:
            os.close(fd)
    except (OSError, ValueError, OverflowError) as exc:
        raise Hold("source input unavailable") from exc
