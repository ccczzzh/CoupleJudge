# BTWN / CoupleJudge — Step 29 Handover

Date: 2026-11-13
Project: 之间·BTWN / CoupleJudge
Repository: ccczzzh/CoupleJudge
Branch: main
Verified HEAD: 596e6b9997701b96494ba68a7e90b9762fc0ee00

## 1. Executive Status

Step 29 development-environment validation completed.

Passed:
- Historical SQLite backup and independent restore.
- Controlled FastAPI startup with an explicitly selected test database.
- Live Step 28D FastAPI request-schema verification.
- Frontend permanent request-contract tests.
- Taro WeChat build and compiled payload verification.
- Android and iPhone read-only UI regression.
- Two-account private-feedback UI isolation.
- Nine isolated backend security regression tests.
- Four unauthenticated live API GET checks.

This is NOT approval for production deployment.

## 2. Database Backup and Restore

Historical development SQLite:
C:\Users\Cui\AppData\Local\Temp\BTWN_68065_23d8352eeb31406cba7b54eb7f0925b9\btwn_e2e.sqlite3

Verified backup:
E:\Code\Unity Hub\Code\CoupleJudge_local_archive\database_backups\btwn_e2e_pre_step29_20261112T225626Z_12384321f9e7.sqlite3

Verified independent restoration:
E:\Code\Unity Hub\Code\CoupleJudge_local_archive\database_restore_tests\btwn_step29_restored_20261112T230103Z_1c99b419fe9a.sqlite3

Backup and restored file SHA-256:
1ae2f5d61e5aa07c76a3b7c3d8b0b7ed9c89df3d360dc9adde887bc1947ed342

Validated backup snapshot:
- File size: 159744 bytes.
- SQLite tables: 11.
- Integrity check: ok.
- Foreign-key errors: 0.
- Decisions: 3.
- Outcome reviews: 6.
- Outcome review archives: 2.
- Outcome revisions: 1.
- Compromise records: 3.
- Historical decision prefix 88e1b641: one match.

Step 29.2C independent restore passed.
Original database and source backup were not modified by the restore test.

IMPORTANT: The backup is a snapshot from 2026-11-12.
Later real WeChat activity may have changed the development database.
Do not claim this backup contains all later activity.
Do not replace the current SQLite with the restored test copy.

The active development database is under Windows Temp.
Preserve it and migrate it to a stable location only through a
separately planned and verified procedure.

## 3. FastAPI

Verified development listener:
http://127.0.0.1:18067

Startup command used a controlled Python launcher rather than
backend/start-dev.ps1.

Configuration:
- Host: 127.0.0.1.
- Port: 18067.
- Reload: false.
- Workers: 1.
- HTTP access log: disabled.
- Database URL: explicitly forced to the historical test SQLite.
- WeChat AppID and AppSecret: read from local backend/.env.
- Frontend/backend WeChat AppID match: verified.
- No database migration executed by launcher.

Observed process PID during Step 29: 24008.
PID is historical evidence, NOT a permanent process identifier.

The server is currently a foreground process and its terminal
must remain open while testing.

Do not use backend/start-dev.ps1 without reviewing its defaults:
the tracked launcher uses host 0.0.0.0, port 8000, reload mode
and the database URL in backend/.env.

The current local backend was verified by:
- GET /health -> HTTP 200.
- Live OpenAPI schema includes expected_revision on confirmation
  and personal-feedback inputs.
- Existing legacy clients may omit expected_revision.

Do not print secrets, access tokens, session IDs or raw environment.

## 4. Tailscale and WeChat

Development API base:
https://zhengismworkpc.tail8cb30a.ts.net

Tailscale Serve was verified as a tailnet-only reverse proxy to
127.0.0.1:18067, without changing its configuration in Step 29.

Both Windows and the testing phone must have Tailscale connected.

This is a private development setup.
It is not evidence of production WeChat domain approval.

## 5. Frontend Build

Frontend location:
E:\Code\Unity Hub\Code\CoupleJudge\frontend

Active build location:
frontend/dist

Build command:
NODE_ENV=development
TARO_APP_API_BASE_URL=https://zhengismworkpc.tail8cb30a.ts.net
npm run build:weapp

Taro version: 4.3.0.
Build exit code: 0.

Permanent frontend contract checks passed:
- Confirmation JSON.
- Dispute JSON.
- Private-feedback JSON.
- Invalid revision rejection.
- Four result-page version propagation sites.

The first compiled-bundle acceptance check falsely rejected
the successful build because it depended on an unminified
JavaScript variable name.

Step 29.3B.1 validated the compiled object structure instead:
- JavaScript parse errors: 0.
- expected_revision payload objects: 3.
- Confirmation version object: 1.
- Feedback version object: 1.
- Revision version object: 1.
- Private HTTPS URL present.
- Localhost API URL absent.

Step 29.3B.2 promoted the verified candidate to frontend/dist.
The active directory matched the candidate across 56 files.

Previous build and candidate retained under:
E:\Code\Unity Hub\Code\CoupleJudge_local_archive\frontend_dist_backups\BTWN_29_3B_08ab16463a4645838ed259b1f19a54f0

Do not delete these archives before a separate cleanup decision.

## 6. WeChat UI Regression

WeChat developer tools:
- Mini-program loaded correctly.
- Existing decision list loaded.
- Historical decision details loaded.
- Outcome V1 and both confirmations displayed.
- Current account's private feedback displayed.

OnePlus Android:
- Previously reported blank screen was NOT reproduced.
- Mini-program and decision page opened normally.

iPhone:
- Mini-program opened normally.
- User reported successful regression.

Two-account private-feedback UI check:
- Android and iPhone used different WeChat accounts.
- Both displayed their own previously saved feedback.
- Neither was observed displaying the partner's private score.

These are UI observations, not proof of all server-side IDOR
or cross-account data-isolation properties.

## 7. Security Regression

Step 29.3D.1:
9 isolated backend HTTP tests passed.
Failures: 0.
Errors: 0.

Included:
- Private feedback visible only as my_feedback.
- Historical reporter rating hidden from the partner.
- Outsider denied access.
- Unauthenticated user denied access.
- Duplicate confirmation and feedback rejected.
- Stale V1 confirmation -> HTTP 409.
- Current V2 confirmation -> HTTP 201.
- Stale V1 feedback -> HTTP 409.
- Current V2 feedback -> HTTP 201.

Tests used synthetic users and isolated SQLite.
No real WeChat credentials or live business API writes used.

Step 29.3D.2:
Live unauthenticated GET requests:
- Decision list -> HTTP 401.
- Decision detail -> HTTP 401.
- Outcome -> HTTP 401.
- Private-feedback reviews -> HTTP 401.

Four out of four unauthenticated checks passed.
These checks do not establish authenticated cross-account IDOR
protection on the running service.

A Starlette TestClient dependency deprecation warning was observed.
It did not affect the test results.

## 8. Outstanding Risks / Not Yet Verified

1. Authenticated cross-account IDOR and complete API response
   isolation on the live service have not been independently tested.
2. Old installed clients may omit expected_revision.
   Stale-client protection is incomplete for those clients.
3. Atomic confirmation/feedback implementation is SQLite-specific.
   Database portability needs separate development and tests.
4. A current post-testing database backup is not established.
   The verified backup is an earlier snapshot.
5. Android's historical blank-screen root cause remains unknown;
   it was not reproduced with the new build.
6. Real double-submit / weak-network behavior still requires
   separately controlled end-to-end testing.
7. Formal WeChat domain configuration, production HTTPS, platform
   requirements and privacy lifecycle acceptance remain open.
8. Production deployment, rollback and disaster-recovery
   acceptance remain open.
9. FastAPI is not configured as a persistent Windows service.
   Closing the server terminal may stop the API.
10. The active development SQLite is in Windows Temp and should
    not be considered a durable production storage location.

Do not declare production GO based on this Step 29 evidence.

## 9. Operational Safety

During the Step 29 validation sequence:
- No application database migration was executed.
- Historical DB backup and restored copy passed hash validation.
- No Git commit or push was performed for this handover.
- No Tailscale Serve configuration changes were made.
- Test-generated HTTP POSTs used isolated test fixtures.
- Actual phone testing was limited to read-only business screens,
  apart from possible automatic authentication/session updates.
- Existing WeChat Storage was not intentionally cleared.
- No credentials should be placed in Git or handover documents.

## 10. Recommended Next Steps

A. Keep the tested backend and frontend state unchanged
   while reviewing this handover.
B. Commit only this handover document after explicit review.
C. Plan a fresh, verified backup if further real-data testing
   or deployment is intended.
D. Use carefully scoped, authenticated read-only tests to
   verify cross-account API privacy without exposing tokens.
E. Separately plan older-client migration, production domains,
   stable database storage, service management and formal release.

End of Step 29 handover.