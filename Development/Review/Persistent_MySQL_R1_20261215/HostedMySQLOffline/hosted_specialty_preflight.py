"""Unregistered read-only preflight for a future reviewed Hosted entry.

This module is not a workflow, CLI, authorization producer or launch adapter.
The trusted supervisor must provide the consumed lease and approved source FD.
"""
from dataclasses import dataclass
from os import lstat
from time import monotonic_ns

import hosted_engine_scope as scope
from authorization import Hold, digest, need
from source_input import stage_hosted_source_at


@dataclass(frozen=True, slots=True)
class HostedInputEvidence:
    run_id: str
    attempt: int
    workflow_sha: str
    execution_sha: str
    source_sha: str
    dependency_lock_sha256: str
    payload_sha256: str
    tools: tuple[tuple[str, str], ...]
    execution_status: str = "NOT_EXECUTED"


def verify_specialty_inputs(directory_fd, basename, *, lease, pins, dependency_lock, recipe):
    """Bind verified input evidence, not runner or actual process attestation."""
    need(type(lease) is dict and type(pins) is dict, "hosted preflight input shape")
    checked_lease, checked_pins = lease.copy(), pins.copy()
    record = scope._lease_record(checked_lease)

    def check_boundary():
        need(monotonic_ns() < record["deadline_ns"], "hosted preflight expired")
        scope._marker_check(record)
        need(monotonic_ns() < record["deadline_ns"], "hosted preflight expired")

    try:
        check_boundary()
        payload = stage_hosted_source_at(directory_fd, basename, lease=checked_lease,
                                         pins=checked_pins, dependency_lock=dependency_lock, recipe=recipe)
        tools = scope._bound_runner_tools(record, checked_pins, dependency_lock, payload)
        check_boundary()
        identities = {}
        for path, sha in tools.items():
            need(monotonic_ns() < record["deadline_ns"], "hosted preflight expired")
            identities[path] = scope._root_executable_identity(path, sha)
        for path, identity in identities.items():
            # Reuse the existing file-identity shape, not a second hashing policy.
            need(scope._file_signature(lstat(path)) == identity,
                 "hosted preflight tool drift")
        check_boundary()
        need(lease == checked_lease and pins == checked_pins, "hosted preflight pins drift")
        return HostedInputEvidence(
            record["run_id"], record["attempt"], record["workflow_sha"],
            record["execution_sha"], checked_pins["source_sha"],
            checked_pins["dependency_lock_sha256"], digest(payload),
            tuple(sorted(tools.items())),
        )
    except OSError:
        raise Hold("hosted preflight evidence unavailable") from None
