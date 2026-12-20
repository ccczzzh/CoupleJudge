"""Inert P0-26 entry contract for a separately reviewed, dedicated Linux worker.

No CLI, Workflow registration, credential discovery, or process launcher.
The worker's provenance, API reader and private marker root must be established
by its deployment boundary; none can come from the grant or untrusted job data.
"""
import os
import signal
import sys
from threading import current_thread, main_thread
from time import monotonic_ns, time

import authorization as auth
from hosted_specialty_preflight import HostedInputEvidence
from hosted_specialty_workflow_step import post_consumption_specialty_step

_BUDGET_NS = 30_000_000_000  # Review candidate for this read-only stage, not a Runner SLA.
_started = False


def _arm_terminal_deadline(deadline_ns):
    # SIG_DFL terminates the worker even if Python is waiting on network I/O.
    # Do not use a Python handler or disarm on return: the one-shot worker exits.
    auth.need(sys.platform == "linux" and current_thread() is main_thread(),
              "specialty requires dedicated Linux worker")
    auth.need(len(os.listdir("/proc/self/task")) == 1
              and signal.getsignal(signal.SIGALRM) == signal.SIG_DFL
              and signal.SIGALRM not in signal.pthread_sigmask(signal.SIG_BLOCK, set())
              and signal.SIGALRM not in signal.sigpending()
              and signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0),
              "specialty deadline signal unavailable")
    remaining = deadline_ns - monotonic_ns()
    auth.need(remaining >= 1_000, "specialty bootstrap deadline expired")
    signal.setitimer(signal.ITIMER_REAL, (remaining // 1_000) / 1_000_000)


def _check_deadline(deadline_ns):
    active, interval = signal.getitimer(signal.ITIMER_REAL)
    auth.need(monotonic_ns() < deadline_ns and active > 0 and interval == 0
              and signal.getsignal(signal.SIGALRM) == signal.SIG_DFL
              and signal.SIGALRM not in signal.pthread_sigmask(signal.SIG_BLOCK, set()),
              "specialty bootstrap deadline unavailable or expired")


def run_specialty_bootstrap(raw, env, *, observed_pins, review_pr, read_api,
                            marker_root, directory_fd, basename, dependency_lock, recipe):
    """Authorize, consume and call #178 in one terminal worker, returning evidence only.

    A caller cannot provide an already-consumed lease or select the next operation.
    Any failure is terminal for the worker; no retry, fallback or further stage.
    """
    global _started
    start = monotonic_ns()
    deadline = start + _BUDGET_NS
    auth.need(not _started, "specialty bootstrap already used")
    _started = True
    try:
        _arm_terminal_deadline(deadline)
        auth.need(type(env) is dict and type(observed_pins) is dict
                  and set(observed_pins) == auth.PINS | {"mutation_recipe_sha256"},
                  "specialty bootstrap requires reviewed context")
        context, pins = env.copy(), observed_pins.copy()
        record = auth.authorize(raw, context, observed_pins=pins, review_pr=review_pr,
                                api=read_api, now=int(time()), monotonic_ns=start)
        _check_deadline(deadline)
        # Reject rather than extend the worker clock or publish a late result.
        auth.need(type(record.get("deadline_ns")) is int and deadline < record["deadline_ns"],
                  "specialty bootstrap deadline exceeds grant budget")
        lease = auth.consume_verified(record, marker_root, now=int(time()),
                                      monotonic_ns=monotonic_ns())
        _check_deadline(deadline)
        evidence = post_consumption_specialty_step(
            context, observed_pins=pins, lease=lease, directory_fd=directory_fd,
            basename=basename, dependency_lock=dependency_lock, recipe=recipe,
        )
        auth.need(type(evidence) is HostedInputEvidence and evidence.execution_status == "NOT_EXECUTED",
                  "specialty bootstrap rejects non-preflight result")
        _check_deadline(deadline)
        return evidence
    except (OSError, KeyError, TypeError, AttributeError, ValueError):
        raise auth.Hold("specialty bootstrap evidence unavailable") from None
