# P1C-8D — Isolated Acceptance Report (Evidence-Based)

**Project:** CoupleJudge / BTWN  
**Milestone:** P1C-8, stages B (CI), C (security), D (acceptance archive)  
**Review date:** 2026-11-21 (UTC)  
**Disposition:** **PASS — isolated laboratory milestone only** / **NO-GO — production release**  
**Approval status:** Technical evidence review recorded. No production release owner sign-off requested, obtained or implied.

## 1. Baseline and immutable boundaries

- Repository: private `ccczzzh/CoupleJudge`.
- Isolated work branch: `implementation/p1c8-real-invite-revoke-atomic-ipc`.
- Draft PR: [#8](https://github.com/ccczzzh/CoupleJudge/pull/8), base branch
  `implementation/p1c7-real-main-auth-api-adapter`, **not** `main`.
- P1C-7 immutable parent: `70c7190bb35c8422737e32c9e86c1f4e857c98f1`.
- Protected `main` reference verified on 2026-11-21:
  `527eb915b20258047a8a9d4bfec2f2ef3599db8d`.
- **Tested P1C-8C commit:** `85a50f92127b46c3eb3528fe667777fd64e291be`.
- P1C-8D adds *documentation and audit allowlist only*; its own CI run
  must be recorded separately. No merge or release occurs here.
- All native multi-account tests use ephemeral CI operating-system identities
  and synthetic, service-account-owned SQLite fixtures in TEMP roots. No real
  users, production database, customer backups, migrations or deployments.
- Local uncommitted G01 work and proposed migration `0009` were not
  inspected or executed as part of this milestone. Tests check the pinned
  repository's tracked migration baseline, not an uncommitted local workspace.
- Production Main admission continues to default DENY; all 9 production
  release gates remain OPEN; CoupleJudge V1.0 remains **NO-GO**.

## 2. Objective and exact system under test

**Question answered:** Can the *unchanged original FastAPI auth dependency,
invite-revoke route and business service* execute a single conditional
`pending -> revoked` write through a dedicated native-IPC database service
while denying unauthorized requests, preserving atomic rollback and
remaining fail-closed across FENCE/crash?

**Observed isolated path:**
1. The original HTTP bearer auth dependency runs in a synthetic app-account
   actor, inside a disposable TestClient. Only the test admission provider,
   DB session factory and test-only ASGI context wrapper are injected.
2. The adapter strictly recognizes the original `CoupleInvite` lookup and
   stages exactly one model state change; no generic SQLAlchemy writes,
   arbitrary SQL or nested transaction facility.
3. The write packet carries exactly `op`, invite `digest`, and
   `auth_digest` (a hash of the original bearer token). No app-supplied
   `user_id` is accepted as the write principal.
4. The OS-identity-checked service uses its *own* session and user tables
   to derive the principal inside `BEGIN IMMEDIATE`; it checks session
   expiry/revocation, invitation ownership and pending status, then verifies
   one affected row and commits, or rolls back on failure.
5. The native service can enter FENCED/LOCKOUT and never acquires a migration
   or release authority from this passing test.

**Outside scope:** real Main worker admission, cryptographic capability
binding, full schema and ORM compatibility, multi-table business operations,
distributed concurrency, production backup/restore, external database
drivers and production deployment.

## 3. Verified acceptance evidence — source of truth

**Primary run:** [GitHub Actions run 44936492312](https://github.com/ccczzzh/CoupleJudge/actions/runs/44936492312)
on commit `85a50f92127b46c3eb3528fe667777fd64e291be`, with both jobs
`completed / success`:

| Evidence | Windows job 136944129506 | Ubuntu job 136944129898 |
|---|---|---|
| Original ORM allowlist test | 10/10 PASS | 10/10 PASS |
| Service-owned auth/atomicity unit tests | 20/20 PASS | 20/20 PASS |
| Original Main revoke route + FENCE | 22/22 PASS | 22/22 PASS |
| Original Main revoke route + crash/LOCKOUT | 23/23 PASS | 23/23 PASS |
| P1C-7 real Main read-only auth/API regression | 19/19 PASS | 19/19 PASS |
| P1C-6 native OS identities / IPC / crash regression | 41/41 PASS | 41/41 PASS |
| P1C-1 original entrypoint default-DENY regression | PASS | PASS |
| P1B admission default-DENY regression | PASS | PASS |
| Strict Git source allowlist / pinned Main / no 0009 | PASS | PASS |
| No escaped synthetic DB artifact in checkout | PASS | PASS |

These are **separately executed CI step results**, not a sum of unique
assertions. The unit, integration and regression checks overlap and must not
be represented as a single test count or proof of production coverage.
A single two-request synthetic race is evidence of one winner in that
scenario, **not** a comprehensive load, distributed contention or
exactly-once-delivery guarantee.

**Supporting implementation paths:**
- `implementation/p1c8/app_actor.py`
- `implementation/p1c8/orm_adapter.py`
- `implementation/p1c8/service_server.py`
- `implementation/p1c8/test_write_contract.py`
- `implementation/p1c8/test_service_auth.py`
- `implementation/p1c8/run_lab.py`
- `implementation/p1c8/audit.py`
- `.github/workflows/p1c8-isolated.yml`
- Small, exactly audited extension: `implementation/p1c6/native_transport.py`

**Historical verification:** P1C-8B also had an earlier all-green dual-OS
run [44935465172](https://github.com/ccczzzh/CoupleJudge/actions/runs/44935465172);
it predates the P1C-8C identity correction and is **not** sufficient to
accept P1C-8C.

## 4. Faults encountered and confirmed disposition

| Finding during implementation | What was changed | Evidence |
|---|---|---|
| Windows named-pipe denied reply intermittently lost | Native transport now flushes reply before pipe disconnect; exact change audited | Final Windows P1C-6 41/41 PASS |
| New write packet rejected by P1C-6 parser | Added only `auth_digest` to native parser field allowlist, retained max 3 fields and OS peer checks | Final Windows/Ubuntu P1C-8C integration PASS |
| Two concurrent revokes change expected fixture counts | Fixed FENCE/crash expected count to one pending and two revoked | Final Windows/Ubuntu FENCE + crash PASS |
| Windows disposable SQLite unit file remained open | Explicitly closed test DB handles before deleting temp directory | Final Windows 20/20 PASS |

The above fixes are limited to test-only P1C-8 sources plus the narrowly
audited P1C-6 native IPC change; they do not prove production field reliability.

## 5. Acceptance decision

**Accepted** for this exact experimental outcome:
- Original Main read-only + one invite-revoke route can be exercised under
  synthetic isolated, separate OS-account native IPC.
- An untrusted application UUID claim is not accepted as the write principal;
  service-owned live-session lookup determines it.
- Unauthorized/malformed/replayed requests fail closed.
- The one tested row mutation is conditionally atomic, with pre-commit
  rollback, test-only two-request race handling, FENCE, crash/LOCKOUT behavior.
- Windows and Ubuntu logs, previous-stage regressions and immutable-source
  audit support those limited claims.

**Not accepted** for production operation, migration, full relational
correctness, durability, multi-table atomicity, customer data access or
security against an app-account process that has stolen a valid session
digest. Full residual findings are tracked in [P1C8D_RISK_REGISTER.md](P1C8D_RISK_REGISTER.md).

**Decision:** `P1C8_ISOLATED_ACCEPTANCE=PASS`;
`P1C8_PRODUCTION_APPROVAL=DENIED`; `P1C8_PR8_MERGE=BLOCKED`;
`P1C8_RELEASE_GATES_OPEN=9`; `P1C8_V1_0=NO-GO`.

## 6. Stage D closure and evidence freshness rule

This report signs off on **technical isolated evidence**, not a production
owner's release approval. A subsequent code change invalidates its claim of
a passing *latest* revision until both platforms rerun successfully.
The P1C-8D documentation-only commit must pass the existing audit and
regression workflow before **P1C-8D archival** is marked complete.
Record that new run and commit in PR #8 as an append-only handoff update.

Next-stage entry and production release prohibitions are detailed in
[P1C8D_NEXT_STAGE_GATES.md](P1C8D_NEXT_STAGE_GATES.md).
