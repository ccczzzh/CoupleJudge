"""Bounded in-memory staging of pinned bytes for the offline recipe only."""
from authorization import digest, hex64, need
from mutation_recipe import HostedAllocationRecipe, MutationRecipe

_CHUNK = 64 * 1024
MAX_SOURCE_BYTES = 64 * 1024 * 1024


def stage_source(stream, *, expected_sha256, recipe):
    """Read once, verify both pins, and hand off immutable bytes, not a path.

    The caller must supply the expected SHA-256 from the reviewed identity.
    This neither trusts a filesystem pathname nor opens or extracts an archive.
    """
    need(type(recipe) in (MutationRecipe, HostedAllocationRecipe) and hex64(expected_sha256),
         "invalid source staging identity")
    payload = bytearray()
    while True:
        count = min(_CHUNK, MAX_SOURCE_BYTES + 1 - len(payload))
        try:
            chunk = stream.read(count)
        except (OSError, ValueError) as exc:
            from authorization import Hold
            raise Hold("source staging read failed") from exc
        need(type(chunk) is bytes and len(chunk) <= count, "invalid source read")
        if not chunk:
            break
        payload.extend(chunk)
        need(len(payload) <= MAX_SOURCE_BYTES, "source staging size limit")
    result = bytes(payload)
    need(bool(result) and digest(result) == expected_sha256,
         "source staging SHA-256 mismatch")
    recipe.check_source(result)
    return result
