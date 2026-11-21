# P1B — Main real entrypoint admission STAGING (NOT DEPLOYABLE)

**Pinned protected Main:** `527eb915b20258047a8a9d4bfec2f2ef3599db8d`.
**Branch:** `implementation/p1b-app-session-admission-staging`.

## Scope

This is the **first real application-code change** beyond the R15–R20 synthetic validation branches. It changes actual pinned Main `backend/app/main.py`, `backend/app/database.py`, and `backend/app/dependencies.py` **in an isolated unmerged branch only**. It adds `backend/app/maintenance_admission.py`, which is a deliberately default-denying placeholder. It does NOT include a production coordinator or production OS process authentication.

### What this code now does

- **FastAPI lifespan and `/health`**: both call `maintenance_admission.readiness()` before any claim that the worker is ready. The function deliberately responds with HTTP 503 because no approved broker is installed.
- **Business/API Session**: `get_db()` wraps the actual pinned Main `_session_factory` and session lifetime inside `admitted_session("api")`. This rejects before SQLAlchemy Engine creation.
- **Independent Auth Session**: `get_current_user_id()` wraps its own `_session_factory()` in `admitted_session("auth")`, distinct from business/API.
- **Cached-factory bypass**: `_session_factory` checks admission on each factory creation (though cached Engine still requires separate checks). A `Session` subclass checks admission during instantiation and `get_bind`; SQLAlchemy's pool checkout event also checks admission. With no broker, DB operations cannot succeed, even when the process has a configured database URL.
- **No environment bypass**: no flag, magic path, shared secret or default-allow mode is available. The `AdmissionGrant` dataclass is NOT production OS attestation. In tests only, the private broker functions are monkeypatched to exercise release ordering without a real DB.

### What it deliberately does **not** implement

1. **No production coordinator**. `_acquire_from_coordinator`, `_release_to_coordinator`, and `readiness` always fail closed. Hence this staging branch intentionally **cannot start a usable backend**.
2. **No verified cross-thread admission propagation yet**. FastAPI sync dependencies may execute across worker threads; `ContextVar` based checks need an explicitly validated session ownership design (or handle-bound lease tokens) before any real broker can be connected. This blocker is not glossed over.
3. **No real OS worker/generation attestation**. Structural `pid`, `epoch`, `lease_id` checks are test data validation, not authority from the kernel.
4. **No original backup, scheduled task, Docker, CLI or Alembic interlocks**. They are not edited on this branch and could bypass an app-only patch. Production gate #4/#5 remain OPEN.
5. **No local G01 source review**. The 29 modified and 17 untracked G01 files recorded earlier remain inaccessible to GitHub CI. Public `0009` stays disabled and not approved.
6. **No real DB, rollback, backup, migration, deployment, Main merge or G01 change**. The tests assert no SQLAlchemy Engine is created when the broker is absent.

## Automated acceptance

`.github/workflows/p1b-staging.yml` runs on Windows and Ubuntu. It installs FastAPI, SQLAlchemy, Starlette and HTTPX; imports the actual backend modules, checks the route inventory and tests that startup, health, API, auth, direct factory, cached Session and unknown roles all refuse access without a coordinator. Source audit verifies unchanged protected Main/G01 baseline and allowlisted branch file changes.

**A green GitHub Actions result means the real application entrypoints have been wired to the default-deny staging boundary, not that an authenticated coordinator or working V1.0 has been completed.**

## Actual next engineering work

After an authorized sanitized G01 review, implement a coherent **cross-thread, cross-process lease protocol** with OS-attested worker identity, epoch-controlled FENCE, all Engine/Pool connection checkout/checkin, and distinct auth/API lease accounting. Integrate all legacy DB/backup/CLI/Alembic paths in a protected isolated copy, prove direct invocation bypasses are blocked, and review deployment approvals. Until then, continue: **9 gates OPEN, `0009` DISABLED, RELEASE NO-GO, 82% historical planning estimate only**.
