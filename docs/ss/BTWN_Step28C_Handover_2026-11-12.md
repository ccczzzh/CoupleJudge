# BTWN Step 28C - Concurrency Hardening Handover

Date: 2026-11-12
Project: BTWN (CoupleJudge)
Repository: ccczzzh/CoupleJudge
Branch: main
Base commit: 2a6b205f718a14c1d5ba2c33d3214ff54ac9cdf9

## 1. Scope

Step 28C hardens outcome confirmation, private feedback,
outcome revisions, and historical review archiving against
concurrent requests.

The implementation is focused on the existing SQLite backend.

No database migrations were introduced.

## 2. Business Source Changes

### backend/app/services/outcome_reviews.py

- Replaced read-then-write confirmation handling with an
  SQLite insert-on-conflict / atomic update approach.
- Prevented concurrent duplicate confirmations from both
  succeeding or overwriting one another.
- Applied equivalent protection to private feedback.
- Preserved confirmation and feedback when different
  operations concurrently target the same review row.
- Added outcome_revision verification to atomic updates.
- Rejects requests overtaken by an outcome revision with
  HTTP 409.
- Preserved the existing mutual-confirmation Love Bank
  recording behavior.

### backend/app/services/outcome_revisions.py

- Changed revision transaction ordering.
- The atomic outcome revision claim now occurs before
  loading the current review snapshot for archiving.
- The other partner's dispute is validated using the
  latest review data after the atomic claim.
- Historical archiving includes V1 submissions committed
  immediately before the revision acquires its write claim.
- V2 reviews are reset without retaining stale V1 values.

## 3. Permanent Regression Tests

Six new test modules contain eleven tests:

| File | Tests |
| --- | ---: |
| test_step28c_confirmation_race.py | 2 |
| test_step28c_feedback_race.py | 2 |
| test_step28c_two_partner_confirmation_race.py | 1 |
| test_step28c_mixed_operation_race.py | 2 |
| test_step28c_revision_submission_race.py | 2 |
| test_step28c_revision_archive_race.py | 2 |
| **Total** | **11** |

Tests cover:

- Duplicate same-user confirmation.
- Duplicate same-user feedback.
- Simultaneous confirmation by both partners.
- Exactly one Love Bank record for mutual confirmation.
- Concurrent confirmation and private feedback.
- Rejection of requests overtaken by V1-to-V2 revision.
- Correct V1 archiving of submissions committed just
  before V2 revision.
- Clean V2 review state.
- Private feedback isolation.

Both version-race defects were independently reproduced
as failing tests before the fixes were applied.

## 4. Final Regression Evidence

Step 28C.6D:

- Permanent race tests: 11 / 11 passed.
- Existing functional regression tests: 19 / 19 passed.
- Total: 30 / 30 passed.
- Failures: 0.
- Errors: 0.
- Skipped: 0.
- Migration test classes selected: 0.
- Git whitespace check: passed.
- Final fix status: GREEN.

The tests used synthetic authentication and isolated
temporary SQLite databases.

These results do not constitute a live deployment test.

## 5. Safety and Deployment State

During Step 28C development and verification:

- No live FastAPI HTTP requests were issued.
- No existing production or user SQLite database was modified.
- No database migration was executed.
- No WeChat Storage was modified.
- No Tailscale Serve configuration was changed.
- The running FastAPI service was not restarted.

The Step 28C code changes remain local until a separate
Git commit and any subsequent deployment decision.

The Step 28B handover document was safely incorporated
through a verified fast-forward to commit 2a6b205.

## 6. Known Limitations and Follow-up Work

### Client-side stale revision protection

The implemented server-side guard handles a request that
starts on V1 and is overtaken by a V2 revision.

It does not independently identify a cached V1 request
that starts only after V2 has already been created.

Evaluate adding a required expected_revision field to
confirmation and feedback requests, including frontend
changes and explicit stale-request responses.

### Database portability

The new atomic confirmation and feedback implementation
currently supports SQLite only.

Any future PostgreSQL or MySQL deployment requires a
database-specific or portable equivalent plus integration
tests before use.

### Deployment verification

Before enabling new backend code in the live service,
separately verify the deployment plan, backup policy,
database compatibility, and rollback procedure.

Do not assume isolated TestClient success proves live
operational readiness.

## 7. Files Intended for the Step 28C Commit

Business changes:

- backend/app/services/outcome_reviews.py
- backend/app/services/outcome_revisions.py

New permanent tests:

- backend/tests/test_step28c_confirmation_race.py
- backend/tests/test_step28c_feedback_race.py
- backend/tests/test_step28c_two_partner_confirmation_race.py
- backend/tests/test_step28c_mixed_operation_race.py
- backend/tests/test_step28c_revision_submission_race.py
- backend/tests/test_step28c_revision_archive_race.py

Documentation:

- docs/BTWN_Step28C_Handover_2026-11-12.md

## 8. Recommended Next Steps

1. Verify and stage the exact nine files listed above.
2. Create one focused local Step 28C commit.
3. Verify the resulting commit and clean worktree.
4. Verify remote main has not changed before pushing.
5. Push only after confirming repository consistency.
6. Treat live deployment as a separate, explicitly
   authorized operation.

End of Step 28C handover.