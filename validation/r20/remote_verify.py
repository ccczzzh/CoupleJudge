"""R20 strictly read-only GitHub Actions CI provenance verification.

Reads only GitHub /actions/runs and /jobs endpoints for the five pinned,
successfully completed validation workflows. No mutations, deployments,
production DB, migration, secrets in output, or release approval.
"""
from __future__ import annotations

import json
import os
import sys
from typing import Callable
import urllib.error
import urllib.request

from decision import REPO, STAGES, Refused, check, read_manifest, validate_manifest


def github_json(api_path: str, token: str) -> dict:
    check(api_path.startswith("/repos/" + REPO + "/actions/runs/"),
          "UNEXPECTED_NETWORK_ENDPOINT")
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "BTWN-R20-READONLY-EVIDENCE-REVIEW",
        "X-GitHub-Api-Version": "2022-11-28",
        "Authorization": "Bearer " + token,
    }
    url = "https://api.github.com" + api_path
    request = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            if response.status != 200:
                raise Refused("R20_GITHUB_API_NOT_200")
            body = response.read(512_000)
            check(len(body) < 512_000, "OVERSIZED_API_RESPONSE")
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
        # No token or URL body printed.
        raise Refused("R20_READONLY_GITHUB_ACTIONS_API_UNAVAILABLE") from exc
    try:
        data = json.loads(body)
    except ValueError as exc:
        raise Refused("R20_UNREADABLE_ACTIONS_API_RESPONSE") from exc
    check(type(data) is dict, "R20_GITHUB_RESPONSE_NOT_OBJECT")
    return data


def validate_run_and_jobs(stage: str, run_id: int, sha: str, branch: str,
                          run: dict, jobs: dict) -> dict:
    """No success claim unless the exact commit and BOTH OS jobs passed."""
    check(type(run) is dict and run.get("id") == run_id
          and type(run.get("id")) is int, "WRONG_RUN_ID_" + stage)
    check(run.get("head_sha") == sha, "RUN_HEAD_SHA_DRIFT_" + stage)
    check(run.get("head_branch") == branch, "RUN_BRANCH_DRIFT_" + stage)
    check(run.get("status") == "completed"
          and run.get("conclusion") == "success", "RUN_NOT_SUCCESS_" + stage)
    check(run.get("event") == "push", "RUN_NOT_BRANCH_PUSH_" + stage)
    check(run.get("path") == f".github/workflows/{stage.lower()}-isolated.yml",
          "RUN_WRONG_WORKFLOW_" + stage)
    repository = run.get("repository")
    check(type(repository) is dict and repository.get("full_name") == REPO,
          "RUN_WRONG_REPOSITORY_" + stage)
    check(type(jobs) is dict and jobs.get("total_count") == 2,
          "RUN_NOT_EXACTLY_TWO_OS_JOBS_" + stage)
    items = jobs.get("jobs")
    check(type(items) is list and len(items) == 2,
          "RUN_JOB_PAGE_MISSING_" + stage)
    os_seen = set()
    for item in items:
        check(type(item) is dict and item.get("run_id") == run_id
              and item.get("status") == "completed"
              and item.get("conclusion") == "success",
              "RUN_JOB_NOT_SUCCESS_" + stage)
        name = item.get("name")
        check(type(name) is str, "RUN_JOB_NAME_MISSING_" + stage)
        labels = [os for os in ("windows-latest", "ubuntu-latest") if os in name]
        check(len(labels) == 1, "RUN_JOB_OS_AMBIGUOUS_" + stage)
        os_seen.add(labels[0])
        steps = item.get("steps")
        check(type(steps) is list and len(steps) >= 3,
              "RUN_STEPS_MISSING_" + stage)
        check(all(type(step) is dict
                  and step.get("conclusion") in ("success", "skipped")
                  for step in steps),
              "RUN_HAS_FAILED_OR_UNVERIFIED_STEP_" + stage)
    check(os_seen == {"windows-latest", "ubuntu-latest"},
          "RUN_NOT_BOTH_OPERATING_SYSTEMS_" + stage)
    return {
        "stage": stage,
        "run_id": run_id,
        "head_sha": sha,
        "windows": "SUCCESS",
        "ubuntu": "SUCCESS",
        "claim_scope": "ISOLATED_VALIDATION_ONLY",
        "release_authority": False,
    }


def verify_online_runs(
    document: dict,
    fetch: Callable[[str], dict],
) -> list[dict]:
    validate_manifest(document)
    evidence = []
    for stage, run_id, sha, branch in STAGES:
        path = f"/repos/{REPO}/actions/runs/{run_id}"
        run = fetch(path)
        jobs = fetch(path + "/jobs?per_page=100")
        evidence.append(validate_run_and_jobs(stage, run_id, sha, branch,
                                              run, jobs))
    check(len(evidence) == 5, "MISSING_GITHUB_RUNS")
    return evidence


def main():
    token = os.environ.get("R20_GH_READ_TOKEN", "").strip()
    check(len(token) > 12, "READONLY_GITHUB_TOKEN_MISSING")
    document = read_manifest()
    evidence = verify_online_runs(document, lambda path: github_json(path, token))
    for item in evidence:
        print(f"R20_GITHUB_{item['stage']}_RUN_{item['run_id']}="
              "WINDOWS_SUCCESS_UBUNTU_SUCCESS_PINNED_SHA_MATCH")
    print("R20_GITHUB_ONLINE_RUNS=5/5 PASS")
    print("R20_GITHUB_ONLINE_OS_JOBS=10/10 SUCCESS")
    print("R20_PRODUCTION_INTERLOCK_DEPLOYED=FALSE")
    print("R20_RELEASE_DECISION=NO-GO")


if __name__ == "__main__":
    try:
        main()
    except Refused as exc:
        print("R20_GITHUB_REMOTE_EVIDENCE=FAIL_CLOSED: " + str(exc),
              file=sys.stderr)
        raise SystemExit(2)
