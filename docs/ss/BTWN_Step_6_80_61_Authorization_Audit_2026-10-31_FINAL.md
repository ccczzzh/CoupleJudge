# BTWN Step 6.80.61 — API Authorization / IDOR Audit Handoff (Final Test Record)

**Date:** 2026-10-31  
**Status:** **Scoped authorization / IDOR test acceptance complete; version archival pending.** This is **not** a production security certification.  
**Repository:** `ccczzzh/CoupleJudge`  
**Development branch:** `test/mysql-constraints-integration-20261030`  
**Verified HEAD:** `72ee8ac` (`fix: protect legacy outcome feedback and extend authorization tests`)  
**Original workspace:** `E:\Code\Unity Hub\Code\CoupleJudge` (`main` at `e74a76a`)  
**Dedicated worktree:** `E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061` (development branch at `72ee8ac`)

## 1. Final verification results

| Run / checkpoint | Verified result | Notes |
|---|---|---|
| HTTP IDOR module (`test_http_idor.py`) | **14/14 passed** | Isolated archive of `72ee8ac`, exit 0 |
| New HTTP invitation-ownership module | **4/4 passed** | Isolated archive, exit 0 |
| Full backend suite, isolated archive | **239 total; 234 passed, 5 skipped, 0 failures/errors** | Exit 0 |
| Invitation-ownership module after copying into dedicated worktree | **4/4 passed** | Exit 0 |
| **Full backend suite, dedicated worktree** | **239 total; 234 passed, 5 skipped, 0 failures/errors** | **48.100 s; exit 0** |
| Git status, dedicated worktree | **Unchanged** | Only `?? backend/tests/test_http_invite_ownership.py` |
| Git status, original `main` workspace | **Unchanged** | Two previously known untracked items remain |

The five skipped tests are **opt-in MySQL constraint integration tests**. The original MySQL container is Exited and **must not be restarted**. These skips are expected and not successes for MySQL integration. A nonfatal `StarletteDeprecationWarning` about `httpx` and `starlette.testclient` appeared; no dependency upgrade was undertaken.

## 2. Source inspection and authorization findings

Reviewed implementation at `72ee8ac`: `backend/app/api/couples.py`, `backend/app/dependencies.py`, `backend/app/services/couple_linking.py`, and existing tests in `backend/tests/test_step09_api.py`, `backend/tests/test_couple_linking.py`, `backend/tests/test_http_idor.py`.

- API actor IDs come from the `get_current_user_id` authentication dependency, rather than a client-controlled actor field.
- Bearer sessions are checked for expiration/revocation against the session store.
- Only the invitation creator can revoke a pending invitation; wrong creator raises `PermissionError` (HTTP 403).
- Invitation acceptance rejects expired, revoked, already-used, and self-accepted codes; conditional update enforces one-time claiming.
- Existing tests already covered invitation ownership with synthetic actors and direct service tests. No application logic change was warranted by the observed results.
- Legacy outcome satisfaction, repeat preference, and resolution feedback are exposed to their original reporter but masked as `null` for the partner in applicable responses; the relevant regression tests passed.

**Additional permanent-test candidate, currently untracked in dedicated worktree:** `backend/tests/test_http_invite_ownership.py`.

Its four real-Bearer HTTP test cases cover: (1) nonowner revoke blocked / owner revoke allowed with database state checks; (2) self-accept blocked and one-time acceptance; (3) invitation rotation/revocation scoped to creator; and (4) unauthenticated/invalid token endpoints rejected without writes.

**Scoped conclusion:** No demonstrated unauthorized invitation-revocation defect in the tested paths; the previously missing real-token HTTP test coverage was supplied and passed.

## 3. Git workspace state and safety boundaries

**Original workspace** (`main`, `e74a76a`), unchanged, retains two untracked items:

- `docs/CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31.md`: earlier verified to have the same Git object hash as the tracked handover on the development branch.
- An anomalously named file beginning with `t ` and containing PowerShell-looking text in its name. Preserve until separately inspected; do not automatically delete or clean.

**Dedicated worktree** (`test/mysql-constraints-integration-20261030`, `72ee8ac`):

```text
## test/mysql-constraints-integration-20261030...origin/test/mysql-constraints-integration-20261030
?? backend/tests/test_http_invite_ownership.py
```

No `git add`, commit, push, merge, deployment, or branch switch on the original workspace was requested or executed in this step. The new test is **not yet part of a commit**.

**Protected resources:** `backend/instance/couplejudge_dev.sqlite3` remains untouched; original Alembic migration safety locks were not changed; the original MySQL test container remains Exited. The full suite ran with the configured database URL and MySQL opt-in environment variables disabled, using isolated temporary/in-memory test databases as appropriate.

## 4. Completion criteria and outstanding work

**Complete for the scoped Step 6.80.61 test acceptance:** source review of invitation ownership, real-Bearer negative tests, legacy outcome privacy regression, 14 IDOR tests, and full backend regression in both isolated archive and dedicated worktree.

**Outstanding / deliberately not performed:** review and optional explicit commit of the newly added test; production end-to-end authentication, deployed API and two-device tests; exhaustive authorization coverage of every API path; MySQL concurrency testing and migration; security penetration testing. `create_couple_invite` documents a future per-user locking need for concurrent issuance, which is not evidence of a demonstrated IDOR exploit.

**Do not resurrect** the older "notification foreign key untested" task; that task was retired by project instruction.

**Next safe workflow:** Preserve this report and both Git workspaces. Any staging/commit/push/merge or advancing to Step 6.80.62 requires a separately explicit decision. Do not clean or reset the original workspace.
