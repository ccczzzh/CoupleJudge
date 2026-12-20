"""Review-only regular-file adapter for an already approved directory FD."""
import os
import stat

from authorization import Hold, canonical, need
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


def stage_hosted_source_at(directory_fd, basename, *, lease, pins, dependency_lock, recipe):
    """Reuse the bounded FD reader with the consumed Hosted lock and recipe.
    
    An approved directory FD and independently reviewed commit/payload mapping
    are still prerequisites. No checkout, archive extraction or volume write.
    Return only the immutable verified payload for the future supervisor.
    """
    from hosted_engine_scope import _bound_runner_lock, _lease_record, _marker_check
    from mutation_recipe import HostedAllocationRecipe
    record = _lease_record(lease)
    lock = _bound_runner_lock(record, pins, dependency_lock)
    need(type(recipe) is HostedAllocationRecipe
         and recipe.sha256 == pins.get("mutation_recipe_sha256") == record.get("mutation_recipe_sha256")
         and canonical({k: v for k, v in pins.items() if k != "mutation_recipe_sha256"}) == recipe._pins,
         "hosted source recipe/lease mismatch")
    _marker_check(record)
    payload = stage_source_at(directory_fd, basename, expected_sha256=lock["source"]["sha256"], recipe=recipe)
    _marker_check(record)
    return payload
