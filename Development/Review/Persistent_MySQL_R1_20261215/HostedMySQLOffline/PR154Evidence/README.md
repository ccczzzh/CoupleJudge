# PR #154 — evidence-only addendum

This side branch records evidence for the unchanged [draft PR #154](https://github.com/ccczzzh/CoupleJudge/pull/154). It does not change the draft or any of the nine downstream candidates; do not merge or advance an execution gate on this evidence.

- Candidate commit: `3e1970b66b7ac52b82363505535ffb0262b373fd`
- Candidate Tree: `67b7ad3edbd4b11e04a981f1f0f252a11dd6f6a8`
- [Runner](run_pr154_evidence.py) SHA-256: `7ffdfc25acdd3cd9425ad433bdbf9cd0a31c9869a767882627a488ff9d7a762c`
- [New complete output](PR154_REPRODUCTION_RESULTS.txt): Python 3.12.16, Git 2.56.1, 6/6, runner and unittest exit 0. This is a separate reproduction, not a cumulative count and not CI.
- Historical [initial 6 loader errors](../STEP01_INITIAL_RESULTS.txt), [original final 6/6](../STEP01_RESULTS.txt), and [CJ-LL-122](../../../../../docs/LESSONS_LEARNED.md#cj-ll-122--offline-test-loader-selected-stale-module-2026-12-20) are retained. No historical file was rewritten.

## Reproduce

On Linux with Python and pidfd support, use a local checkout of `https://github.com/ccczzzh/CoupleJudge` that contains the fixed candidate Git object. A fresh no-checkout clone of the PR branch is sufficient while it still points to that candidate. Save the exact linked runner as `run_pr154_evidence.py` in the checkout root (or supply its actual script path). From that root, the executed command was:

```sh
python3 -I -B ./run_pr154_evidence.py --repo .
```

Here `.` names the checkout root and is not an environment-specific path. The test process executes in a new temporary directory containing only seven Python files read as raw blobs from the exact candidate Tree. It verifies each Git object and verifies the expected **Git Blob / SHA-256** pairs of the changed source and test against the fixed GitHub candidate. The invocation excludes user and scratch paths and uses no inline copy of either subject file. It does not connect to Docker or MySQL or run unrelated tests.

## Review requested

Only the reproducibility and binding evidence is new. Please give an independent evidence-only `PASS_SCOPED` or `HOLD` for the exact candidate above. The main developer is not signing independent acceptance. Keep all ten PRs in Draft, with `CI_PASS=NOT_ESTABLISHED`, `RUNTIME_AUTHORIZATION=HOLD`, `G02=BLOCKED`, and `V1=NO-GO`.
