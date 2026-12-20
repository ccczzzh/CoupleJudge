"""Inert post-consumption workflow step. Never registered in GitHub Actions."""
import re
from time import monotonic_ns
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

import authorization as auth
from hosted_engine_scope import _lease_record
from hosted_specialty_entry import run_hosted_specialty_preflight


_API_ORIGIN = "https://api.github.com"
_API_REPO = f"{_API_ORIGIN}/repos/{auth.REPO}"
_MAX_RESPONSE = 512 * 1024


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _github_metadata_reader(workflow_sha, run_id, deadline_ns):
    auth.need(auth.gitsha(workflow_sha)
              and type(run_id) is str and re.fullmatch(r"[1-9][0-9]{0,18}", run_id)
              and type(deadline_ns) is int, "invalid specialty metadata reader scope")
    paths = frozenset((f"/contents/{auth.WORKFLOW_PATH}?ref={workflow_sha}", f"/actions/runs/{run_id}"))
    # TLS verification remains the Python default. No credentials, ambient proxy,
    # redirect, second origin, extra endpoint or retries are accepted here.
    opener = build_opener(ProxyHandler({}), _NoRedirect())

    def read(path):
        auth.need(type(path) is str and path in paths, "specialty metadata path outside read scope")
        remaining = (deadline_ns - monotonic_ns()) / 1_000_000_000
        auth.need(remaining > 0, "specialty metadata lease expired")
        url = _API_REPO + path
        request = Request(url, method="GET", headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "CoupleJudge-readonly-specialty",
        })
        try:
            with opener.open(request, timeout=min(5.0, remaining)) as response:
                auth.need(response.status == 200 and response.geturl() == url,
                          "specialty metadata response identity")
                body = response.read(_MAX_RESPONSE + 1)
            auth.need(len(body) <= _MAX_RESPONSE and monotonic_ns() < deadline_ns,
                      "specialty metadata response bounds")
            return auth.json_object(body)
        except (OSError, URLError, ValueError, RecursionError):
            raise auth.Hold("specialty metadata unavailable") from None

    return read


def post_consumption_specialty_step(env, *, observed_pins, lease, directory_fd,
                                   basename, dependency_lock, recipe):
    """Call #177 with scoped GETs from the same reviewed supervisor process.

    The caller still owns approval, source FD, bootstrap identity and overall
    job deadline. This step does not grant, dispatch, launch, or enable writes.
    """
    record = _lease_record(lease)
    reader = _github_metadata_reader(
        record.get("workflow_sha"), record["run_id"], record["deadline_ns"],
    )
    return run_hosted_specialty_preflight(
        env, read_api=reader, observed_pins=observed_pins, lease=lease,
        directory_fd=directory_fd, basename=basename, dependency_lock=dependency_lock, recipe=recipe,
    )
