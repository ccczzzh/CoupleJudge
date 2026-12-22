"""Offline parent admission of input from a separately trusted caller.

This checks consistency before creating a worker. It authenticates nothing:
the existing child bootstrap alone verifies and consumes the authorization.
There is no acquisition, network callback, registration, or live entry here.
"""
import re
from time import time

import authorization as auth
from hosted_specialty_preflight import HostedInputEvidence
from hosted_worker_evidence import evaluate_pinned_worker


def evaluate_bound_input(raw, env, *, observed_pins, expected, interpreter,
                         interpreter_sha256, entry, entry_sha256):
    """Hand off exact bytes only for the trusted parent's Run and pins."""
    try:
        auth.need(type(raw) is bytes and 0 < len(raw) <= auth.MAX_GRANT
                  and type(env) is dict and type(observed_pins) is dict
                  and set(observed_pins) == auth.PINS | {"mutation_recipe_sha256"}
                  and type(expected) is HostedInputEvidence,
                  "private grant admission context missing")
        grant = auth.json_object(raw)
        auth.need(set(grant) == {"grant_id", "payload"} and type(grant["payload"]) is dict,
                  "private grant envelope invalid")
        payload = grant["payload"]
        rid = env.get("GITHUB_RUN_ID")
        auth.need(type(rid) is str and re.fullmatch(r"[1-9][0-9]{0,18}", rid)
                  and env.get("GITHUB_RUN_ATTEMPT") == "1"
                  and payload.get("run_id") == expected.run_id == rid
                  and type(payload.get("run_attempt")) is int
                  and type(expected.attempt) is int
                  and payload["run_attempt"] == expected.attempt == 1,
                  "private grant Run/Attempt mismatch")
        auth.need(type(payload.get("pins")) is dict
                  and auth.canonical(payload["pins"]) == auth.canonical(observed_pins)
                  and observed_pins["workflow_sha"] == env.get("GITHUB_WORKFLOW_SHA") == expected.workflow_sha
                  and observed_pins["execution_sha"] == env.get("GITHUB_SHA") == expected.execution_sha
                  and observed_pins["source_sha"] == expected.source_sha
                  and observed_pins["dependency_lock_sha256"] == expected.dependency_lock_sha256,
                  "private grant pin mismatch")
        expires = payload.get("expires")
        auth.need(type(expires) is int and int(time()) + auth.JOB_RESERVE < expires,
                  "private grant has insufficient remaining lifetime")
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError, RecursionError):
        raise auth.Hold("private grant admission failed") from None
    return evaluate_pinned_worker(expected, interpreter=interpreter,
                                  interpreter_sha256=interpreter_sha256,
                                  entry=entry, entry_sha256=entry_sha256,
                                  private_input=raw)
