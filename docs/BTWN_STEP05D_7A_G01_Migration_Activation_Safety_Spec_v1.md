# BTWN / CoupleJudge — STEP 05D.7A
## G01 SQLite `0008 → 0009` Controlled Migration & Recovery Design — Review Only v1

**Status:** DESIGN / NO-GO. **This document does not authorize running any migration or changing code.**

**Scope:** Detached G01 worktree only; no production/dev/user database access; no Git commits, merges or router registration. Source of evidence: user-supplied Windows diagnostic logs 05D.6A–6I-R2 and reviewed revision-chain/migration environment sources. This design intentionally does not claim tests against disk SQLite, real Alembic online execution, OS crashes, or actual backups.

## 1. Pinned baseline and verified facts

- Main: clean, HEAD `02706c567b38f30abf59e3a86e5f8725ff1bd2b6`.
- Detached G01: HEAD `990e74c417698ce2e8f616a88c51a94f881d805f`; 29 modified / 17 untracked / 0 staged at last Windows check.
- `backend/migrations/versions/0009_g01_unlink_lifecycle.py` SHA256 `8052EB144607EF856F656EB525A12123BF3BA7D988528DBA7C01A53697F72789`.
- `backend/app/services/g01_recent_auth.py` SHA256 `AD8723CF2661A7CE9EA407266AE552DF2072199FC0996F543062B1E30FADA23F` (120-second internal recent-proof bound, synthetic-tested; time limit is provisional).
- Migration chain `0001_initial → 0002_outcomes → 0003_outcome_reviews → 0004_outcome_revisions → 0005_love_bank → 0006_decision_constraints → 0007_decision_invitations → 0008_wechat_auth_sessions → 0009_g01_unlink_lifecycle`.
- `0009.upgrade()` and `0009.downgrade()` are intentionally raise-only; `_review_only_upgrade_blueprint()` is a reference plan and not a public migration entrypoint.
- `backend/migrations/env.py` points by default to a **file** `backend/instance/couplejudge_dev.sqlite3` and may create its parent directory. Never call the default Alembic CLI to perform a G01 test.
- 6E: 13/13 synthetic blueprint checks; 6F: ordinary rollback left DDL residue in all 3 injected scenarios; 6G: explicit `BEGIN IMMEDIATE` restored 3/3; 6H: all 28 post-DDL injection cases restored schema and fixture history; 6I-R2: 7/7 synthetic atomic version/backup recovery diagnostics, final PS marker check 2/2.
- **Existing cumulative scoped regressions: 281 PASS; 6E–6I diagnostics do not add to this number.**

## 2. Release-blocking controls (mandatory before any `0009` activation)

### A. Controlled execution entrypoint

1. Keep the raise-only public `upgrade()`/`downgrade()` unchanged until a separately reviewed implementation and isolated tests exist. Do **not** simply call `_review_only_upgrade_blueprint()` from `upgrade()`.
2. Design a G01-specific offline-approved launcher rather than relying on the current default `migrations/env.py`. An explicit target path **and independent human confirmation** are necessary for any future disk-test phase. Never accept an implicit default, environment production URL, network DB URL, symbolic link or ambiguous target.
3. Verify database file identity, SQL dialect SQLite, schema fingerprint, actual `alembic_version == 0008_wechat_auth_sessions`, and required tables/columns; refuse any mismatch or partially applied G01 objects. Also pin reviewed code hashes. Do not re-stamp a partial database.
4. Before any read/write transaction, establish **exclusive application maintenance/quiescence**: stop app writers and background jobs, enumerate competing handles as feasible, and refuse to proceed if unable to establish a safe maintenance window. State how long connections will remain closed and how the maintenance lock will be released on failure.
5. The selected DB connection, Alembic `Operations` context, legacy preflight, all 14 G01 DDL statements, data backfill and `alembic_version` update **must share one physical SQLite connection and one transaction**. Explicitly issue `BEGIN IMMEDIATE` **before** reading migration-sensitive legacy data or issuing any G01 DDL. Verify the driver is actually in a transaction. Avoid code paths that auto-commit, switch connections, close the connection or run DDL outside that transaction.
6. Reject legacy duplicate/self active/paused membership, inconsistent user linked flags, missing users, and other preflight violations **before** any G01 DDL. Never silently rewrite legacy flags, dates, or historical decisions. Confirm that the resulting set of current memberships has exactly two distinct matching members for every active/paused couple and none for terminal couples.
7. Fail closed on any exception: rollback on the same connection; independently verify schema **and** data fingerprints plus unchanged `alembic_version`. If verification fails, mark the database as needing recovery, halt app startup, and do not attempt another migration or partial cleanup.
8. No destructive `downgrade()`. Recovery from a committed upgrade must use independently verified backup/restore and a separately reviewed recovery procedure.

### B. Backup and recovery specification

1. Obtain a consistent SQLite backup **before migration**, using an approved SQLite backup mechanism with application writes quiesced. If WAL is enabled, account for WAL/shm and active connections; a blind `.sqlite3` file copy is not sufficient evidence of consistency.
2. Store the backup at a distinct, access-controlled destination with an immutable identifier; record UTC capture time, source identity, SQLite `integrity_check`, `alembic_version`, source/backup SHA256 where appropriate, size, and access permissions. No plaintext tokens or sensitive contents in text logs.
3. Perform an actual restore rehearsal on a separate disposable **synthetic disk SQLite** file (once separately authorized), and compare restored schema, migration version and fixture data; check `PRAGMA integrity_check` and foreign keys. Later, before any real deployment, rehearse with an appropriately controlled copy of a representative dataset under an independent privacy/security approval.
4. Recovery runbook must cover three categories separately: (a) preflight refusal with no changes; (b) mid-transaction exception requiring rollback verification; (c) committed migration/startup failure requiring taking the app offline and restoring the verified backup. Include who approves, what gets restored, and read-only validation before resuming traffic.
5. Crash recovery and power-loss behavior are untested by 6E–6I; require separate disposable disk tests covering process termination, WAL/journal modes, restart, and integrity checks. An in-memory backup diagnostic cannot close this item.

### C. ORM, constraints, privacy and operational readiness

- Compare installed DB reflected metadata after upgraded fixture against intended ORM fields, foreign keys, indexes, constraints and triggers; verify non-G01 tables/rows unchanged.
- Check the immutable audit triggers, pending-slot uniqueness, member side rules, terminal-state checks and idempotency uniqueness under future disk tests, including `PRAGMA foreign_keys=ON`.
- Confirm that audit/idempotency rows store **digests/minimal metadata only**; no raw bearer token, WeChat code, private feedback or exit reason. Ensure retention and backup access comply with approved G05 policy.
- `0009` is SQLite-specific; no MySQL compatibility claim or production dialect extension is authorized.
- Decide and sign off the 120-second recent-proof UX/security policy separately. No draft unlink routes may be added to the production router before the full G01 gate is satisfied.

## 3. Acceptance matrix

| Gate | Evidence necessary | Current state |
|---|---|---|
| G01 business synthetic regressions | Existing scoped tests | 281 cumulative scoped PASS |
| G01 blueprint schema & legacy checks | 6E 13/13 | PASS, synthetic only |
| SQLite explicit transaction rollback | 6G 3/3; 6H 28/28 | PASS, in-memory only |
| Synthetic atomic version + backup | 6I-R2 7/7; exact marker 2/2 | PASS, in-memory only |
| Controlled launcher/real Alembic integration | Reviewed implementation + isolated tests, no default disk path | **OPEN** |
| Real G01 migration entrypoint | Currently raise-only; implementation reviewed and separately authorized | **DISABLED / OPEN** |
| Disposable disk SQLite migration & crash/WAL tests | Separate authorization, automatic unique temp path, no real/dev DB | **NOT TESTED** |
| Backup/restore rehearsal | Consistency, integrity, fingerprints, permissions, documented restore | **NOT TESTED** |
| Historical representative data conflict inventory | Approved dataset and privacy/safety safeguards | **NOT TESTED** |
| Operational maintenance / go-no-go / signoff | Approved deployment runbook, rollback owner and monitoring | **OPEN** |
| Production G01 router registration | Separate final safety review and explicit authorization | **DISABLED** |

## 4. Recommended immediate follow-up: 05D.7B (DESIGN-ONLY)

Draft and statically review the controlled launcher interface and negative-path acceptance checklist without creating or editing executable code in the project. In particular resolve: path allowlisting and symlink refusal, version/schema preflight, one-connection `BEGIN IMMEDIATE` boundaries, Alembic stamp ownership, lock/quiescence policy, backup-before-DDL contract, and recovery gating. Proceed to isolated **synthetic disk** tests only after explicit permission. **Do not modify the current `0009` file or run `alembic upgrade head`.**

**Decision:** G01 and V1.0 remain **NO-GO**. No migration activation is authorized by this specification.
