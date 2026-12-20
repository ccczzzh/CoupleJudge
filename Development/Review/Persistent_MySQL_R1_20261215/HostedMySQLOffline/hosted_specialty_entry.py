"""Inactive adapter for a future reviewed Hosted specialty workflow.

Trusted workflow code must supply immutable expected inputs, a read-only API
reader, a previously consumed lease and an approved directory descriptor.
No registration, grant consumption, Engine operation or network client here.
"""
import re
from time import monotonic_ns

import authorization as auth
import hosted_engine_scope as scope
from hosted_specialty_preflight import HostedInputEvidence, verify_specialty_inputs


def run_hosted_specialty_preflight(env, *, read_api, observed_pins, lease,
                                  directory_fd, basename, dependency_lock, recipe):
    """Bind the verified run and existing input preflight without launching."""
    auth.need(type(observed_pins) is dict and type(lease) is dict, "specialty entry argument shape")
    pins = observed_pins.copy()
    consumed = lease.copy()
    record = scope._lease_record(consumed)
    try:
        auth.need(type(env) is dict and set(pins) == auth.PINS | {"mutation_recipe_sha256"},
                  "specialty entry requires complete reviewed pins")
        current = env.copy()
        rid = current.get("GITHUB_RUN_ID")
        auth.need(type(rid) is str and re.fullmatch(r"[1-9][0-9]{0,18}", rid)
                  and rid == record["run_id"] and current.get("GITHUB_RUN_ATTEMPT") == "1"
                  and current.get("RUNNER_ENVIRONMENT") == "github-hosted"
                  and current.get("RUNNER_OS") == "Linux",
                  "specialty runner context mismatch")
        auth.need(auth.digest(auth.canonical(pins)) == record["pins_hash"]
                  and all(pins[k] == record.get(k) for k in
                          ("workflow_sha", "execution_sha", "stage", "plan_sha256", "mutation_recipe_sha256")),
                  "specialty entry lease pins mismatch")

        def check_lease():
            auth.need(monotonic_ns() < record["deadline_ns"], "specialty entry lease expired")
            scope._marker_check(record)
            auth.need(monotonic_ns() < record["deadline_ns"], "specialty entry lease expired")

        check_lease()
        recomputed = auth.runtime_pins(
            current, api=read_api, business_sha=pins["source_sha"],
            image_manifest=pins["image_manifest"], image_config=pins["image_config"],
            helper_manifest=pins["helper_manifest"], helper_config=pins["helper_config"],
            dependency_lock_sha256=pins["dependency_lock_sha256"], plan_sha256=pins["plan_sha256"],
            mutation_recipe_sha256=pins["mutation_recipe_sha256"],
        )
        auth.need(recomputed == pins, "specialty entry run pins mismatch")
        endpoint = "/actions/runs/" + rid
        auth.verify_run(read_api(endpoint), rid, pins["execution_sha"], ("in_progress",))
        check_lease()
        evidence = verify_specialty_inputs(
            directory_fd, basename, lease=consumed, pins=pins,
            dependency_lock=dependency_lock, recipe=recipe,
        )
        auth.need(type(evidence) is HostedInputEvidence and evidence.execution_status == "NOT_EXECUTED"
                  and evidence.run_id == rid and evidence.attempt == 1
                  and all(getattr(evidence, k) == pins[k] for k in
                          ("workflow_sha", "execution_sha", "source_sha", "dependency_lock_sha256")),
                  "specialty entry preflight result mismatch")
        auth.verify_run(read_api(endpoint), rid, pins["execution_sha"], ("in_progress",))
        check_lease()
        auth.need(env == current and observed_pins == pins and lease == consumed,
                  "specialty entry inputs drift")
        return evidence
    except (OSError, KeyError, TypeError, ValueError, RecursionError):
        raise auth.Hold("specialty entry evidence unavailable") from None
