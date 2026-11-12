# BTWN Step 28D - Outcome Revision Contract Handover

Date: 2026-11-12
Project: BTWN (CoupleJudge)
Repository: ccczzzh/CoupleJudge
Branch: main
Base commit: 02ff62e9c9d38d4a83cb310527f6954fd6c0707e

## 1. Purpose

Step 28D closes the stale-client gap identified after Step 28C.

Step 28C already protected confirmation and feedback writes
against an outcome revision occurring during an in-flight request.

However, a cached V1 client request starting only after V2 was
created could still be applied to the current V2 record.

Step 28D introduces client-supplied expected_revision values
and checks them against the current server-side outcome revision.

No database migration was required.

## 2. Backend Changes

### backend/app/schemas/outcome_reviews.py

Added expected_revision to ConfirmationInput and FeedbackInput.

The field is an optional positive strict integer.

The schemas continue to forbid unrelated extra fields.

Optionality is temporary to preserve compatibility with older
installed frontend clients during a staged rollout.

### backend/app/services/outcome_reviews.py

When expected_revision is supplied, the service compares it
against the current decision outcome revision.

If the submitted revision differs from the active revision,
the request is rejected with HTTP 409.

The Step 28C atomic SQLite write guards remain in place.

Duplicate confirmation and feedback restrictions remain in place.

Love Bank mutual-confirmation recording remains unchanged.

## 3. Frontend Changes

### frontend/src/services/decision-api.ts

Both confirmation and feedback request functions now require
a valid positive expectedRevision parameter.

The resulting JSON includes expected_revision.

Invalid versions are rejected locally before any request.

### frontend/src/pages/decision-outcome/index.tsx

Four call sites now submit the correct version:

1. Initial outcome auto-confirmation uses the outcome revision
   returned by the initial outcome POST.
2. Manual confirmation or dispute uses the version displayed
   when the user starts the action.
3. Revision auto-confirmation uses the outcome revision returned
   by the revision POST.
4. Private feedback uses the displayed outcome revision.

The existing error-handling paths continue to refresh server
state rather than blindly retrying potentially completed writes.

## 4. Permanent Regression Tests

### Backend

New module:

backend/tests/test_step28d_expected_revision.py

Four HTTP contract tests cover:

- Stale V1 confirmation rejected with HTTP 409.
- Current V2 confirmation accepted with HTTP 201.
- Stale V1 private feedback rejected with HTTP 409.
- Current V2 private feedback accepted with HTTP 201.

The red baseline was independently verified before the fix:
all four initially failed because expected_revision was
rejected as an unknown field with HTTP 422.

After implementation, all four passed.

### Frontend

New module:

frontend/tests/test_step28d_version_contract.cjs

Uses the installed TypeScript compiler to transpile the API
module and substitutes a mock authenticatedRequest function.

It verifies actual generated JSON for:

- Confirmation.
- Dispute.
- Personal feedback.

It also verifies local rejection of invalid versions and
the four page-side version propagation call sites.

No real network requests are made by the test.

## 5. Acceptance Evidence

Step 28D.5A:

- Frontend scoped TypeScript check: PASS.
- Confirmation JSON contract: PASS.
- Dispute JSON contract: PASS.
- Feedback JSON contract: PASS.
- Invalid versions rejected locally: PASS.
- Four page call sites: PASS.
- Backend regression: 34 / 34 PASS.
- Backend test failures: 0.
- Backend test errors: 0.
- Backend test skips: 0.
- Source integrity: PASS.

Step 28D.5B:

- Permanent frontend contract test: PASS.
- Frontend source integrity: PASS.
- Actual network requests: 0.

Backend tests used synthetic users and fresh isolated
temporary SQLite fixtures.

This evidence does not constitute a live deployment test.

## 6. TypeScript Verification Notes

The original frontend TypeScript configuration did not
produce a clean baseline.

Observed existing issues included:

- An obsolete @types/sass stub without index.d.ts.
- Third-party Taro and Webpack declaration errors.
- An unused destructured parameter in config/index.ts.

The source-focused verification baseline succeeded using:

tsc --noEmit --incremental false --pretty false
    --skipLibCheck
    --noUnusedLocals false
    --noUnusedParameters false
    --types node,react
    -p frontend/tsconfig.json

These are command-line overrides only.

The tracked tsconfig.json was not changed.

The original dependency-level TypeScript errors remain
separate technical debt and are not considered fixed.

## 7. Safety and Deployment State

During Step 28D development and verification:

- No live FastAPI HTTP requests were issued.
- No existing user or production SQLite database was modified.
- No database migration was executed.
- No WeChat Storage was modified.
- No Tailscale Serve configuration was changed.
- No running FastAPI service was restarted.
- No production deployment was performed.

Changes are local and uncommitted as of this handover.

## 8. Known Limitations

### Legacy clients

The backend still accepts confirmation and feedback requests
without expected_revision for compatibility.

Consequently, old clients that omit this field do not obtain
the full stale-client protection introduced in Step 28D.

A separate staged rollout should eventually require
expected_revision after old-client compatibility is reviewed.

Do not silently make the field mandatory before planning
and testing the client migration.

### Database portability

The Step 28C atomic write implementation remains SQLite-only.
Other database engines require a separately tested equivalent.

### Live testing

A mocked frontend request contract and isolated backend tests
do not establish live deployment readiness.

Before deployment, separately verify database backups,
release compatibility, rollback, and two-client behavior.

## 9. Intended Git Commit Contents

Modified business files:

- backend/app/schemas/outcome_reviews.py
- backend/app/services/outcome_reviews.py
- frontend/src/services/decision-api.ts
- frontend/src/pages/decision-outcome/index.tsx

New permanent tests:

- backend/tests/test_step28d_expected_revision.py
- frontend/tests/test_step28d_version_contract.cjs

New handover document:

- docs/BTWN_Step28D_Handover_2026-11-12.md

Total intended files: 7.

## 10. Recommended Release Sequence

1. Verify the exact seven-file diff and check for secrets.
2. Stage only the seven intended files.
3. Create a focused local Step 28D commit.
4. Verify the new commit and working tree.
5. Confirm remote main has not changed.
6. Push the verified commit to GitHub.
7. Treat deployment and live database backup as a separate
   explicitly authorized operation.
8. Plan the eventual legacy-client compatibility sunset.

End of Step 28D handover.
