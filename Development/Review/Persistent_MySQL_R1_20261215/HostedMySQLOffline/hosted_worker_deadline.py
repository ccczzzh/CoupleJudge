"""Review-only parent exit gate; not a launcher or evidence publisher.

The caller must exclusively own the one direct Linux worker it started after
pinning its executable and inputs. That policy and launch are not provided
here. No shell, network, credentials, stdout receipt, or descendant handling.
"""
import subprocess
import sys
from time import monotonic_ns

from authorization import Hold, need

_STAGE_BUDGET_NS = 30_000_000_000
_REAP_SECONDS = 0.5


def start_worker_budget():
    """Parent calls this once before its separately reviewed launch."""
    return monotonic_ns() + _STAGE_BUDGET_NS


def _stop_worker(child):
    # Only the owned direct child; never a PID from a worker message.
    try:
        child.kill()
        child.wait(timeout=_REAP_SECONDS)
    except (OSError, subprocess.TimeoutExpired):
        raise Hold("specialty worker termination unconfirmed; no evidence") from None


def await_worker_exit(child, *, deadline_ns):
    """Return None only for timely zero exit; does not validate a receipt.

    Sole ownership and no concurrent reaper are required. Never use a context
    manager or unbounded communicate() for timeout cleanup. If the child
    cannot be reaped, the outer job must stop; do not retry or publish.
    """
    need(sys.platform == "linux" and type(child) is subprocess.Popen,
         "specialty requires an owned Linux subprocess")
    try:
        need(type(deadline_ns) is int, "specialty worker deadline unavailable")
        remaining = deadline_ns - monotonic_ns()
        need(0 < remaining <= _STAGE_BUDGET_NS, "specialty worker deadline outside budget")
        status = child.wait(timeout=remaining / 1_000_000_000)
    except subprocess.TimeoutExpired:
        _stop_worker(child)
        raise Hold("specialty worker timed out; no evidence") from None
    except (Hold, OSError):
        _stop_worker(child)
        raise Hold("specialty worker wait rejected; no evidence") from None
    need(monotonic_ns() < deadline_ns and type(status) is int and status == 0,
         "specialty worker did not finish successfully within budget")
