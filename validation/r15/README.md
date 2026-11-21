# R15 — Worker Lifecycle Safety Lab (isolated, NOT for production)

**Evidence date:** 2026-11-21. **Protected Main base:** `527eb915b20258047a8a9d4bfec2f2ef3599db8d`.

R15 deliberately lives on the separate `validation/r15-worker-lifecycle-isolated` branch. This branch was created from the pinned Main commit. It does not change application, database, migration, backup, or G01 worktree files, and must **not** be merged or deployed to production as a release patch.

## Work completed without a user-side ZIP or PowerShell step

- Local R14-derived TEMP FastAPI + actual SQLAlchemy framework with inert synthetic DBAPI: **18/18 unit tests, 34/34 independent subprocess lifecycle checks, 4/4 cleanup phases**, exit code **0**.
- A second standalone, Python-standard-library **12/12 OS-subprocess consistency probe** checks child launcher PID/nonce, role segregation, FENCE refusal state, crashed-worker no-ACK and tracked child reaping. It does not import or execute CoupleJudge application modules.
- `R15_LOCAL_EVIDENCE.json` is a sanitized result summary. `review.py` / `test_review.py` refuse to promote local synthetic evidence into live production authority, and ensure branch changes are limited to the R15 validation folder and R15 workflow.
- `.github/workflows/r15-isolated.yml` runs the lightweight contract tests, immutable-branch diff check and standalone 12-check process probe on **Windows and Linux GitHub-hosted runners**. This workflow does not run the larger 34-check R14-derived FastAPI lab.

## Important negative findings — not closed

The R14 synthetic controller allows a caller with a valid lab token to self-report a fictitious integer PID on initial registration. This does **not** prove OS process identity and does **not** inventory real Uvicorn multi-worker/reload/deployment ownership. Its 7-name fixed registry can register only one process per role, not an arbitrary number of API workers. Accordingly, `real_os_identity_attestation = false` and `real_production_owners_verified = false` remain mandatory.

A process launcher's PID and child-reported PID matching in the standalone probe is a **test-only consistency check**, not a secure source of production process attestation. No production interlock is deployed by this branch.

## Hard release boundaries

- Protected Main/G01 worktree Windows checks in this stage: **not rerun**. R14 contains the last accepted user-supplied pinned-Main Windows test.
- No real SQLite or MySQL connections, original backup, migration, production server startup, or public `0009` operation.
- **Nine production release gates remain OPEN; G01 public `0009` remains disabled; release stays NO-GO.**
- V1.0 overall development progress remains **82% planning estimate**, not testing coverage.

## Scope and next step

This branch documents and probes lifecycle *behavior*; it does not establish complete deployment ownership or safe maintenance against every real writer. R16 should address test-only interlocks for actual backup/startup/CLI entrypoints and independent OS owner provenance, gated on appropriate authorization and isolated environment. Until then, no production release approval is granted.
