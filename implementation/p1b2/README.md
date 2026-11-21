# P1B-2 — Independent-process broker and real Main API/Auth (TEMP SQLite only)

**Branch:** `implementation/p1b2-coordinator-isolated-integration`, derived from P1B-1 staging (`38e8f525d10e419c97122089573bfe9395333cac`). Protected `main` stays at `527eb915b20258047a8a9d4bfec2f2ef3599db8d`.

## What is now implemented

- A real, independently running **Python BaseManager process**, holding one shared lease ledger for three independently spawned OS worker processes. It records distinct API/auth/background leases and SQLAlchemy pool checkout/checkin handle identifiers, does a shared FENCE, refuses new admissions and waits for all leases and ACK before LOCKOUT.
- Actual application sources have an explicit guard in `_session_factory`, guarded SQLAlchemy `Session`, engine pool `checkout` and `checkin`, `get_db`, and the separate `get_current_user_id` path. The changes live only on this isolated implementation branch.
- FastAPI synchronous generator dependencies can enter and exit on different worker threads. A grant is explicitly bound to the Session, and every SQLAlchemy `get_bind` / `_connection_for_bind` / `close` call activates it in a short-lived thread-local ContextVar scope. The pool checkin derives ownership from the original checkout record, not the current thread.
- A fresh `BTWN_P1B2_*` OS TEMP directory receives a minimal SQLite database created only for test purposes using the actual Main `User` and `AuthSession` model tables. The integration harness exercises real FastAPI `TestClient` request paths (one synthetic test route using the real `get_db` dependency, and one using `get_current_user_id`) with synthetic credentials. It does not perform the actual WeChat network exchange.
- No default production enablement exists. `app.maintenance_admission` continues to raise HTTP 503 in an ordinary startup unless TEST-only Python monkeypatches explicitly inject the lab broker. There is no ENV key, CLI switch, or production activation method.
- Restarting the lab broker with existing state always yields LOCKOUT, even if its previous state was OPEN. Unknown workers, stale leases, missing credentials and HELD connection handles fail closed.

## Critical security gaps — Do NOT deploy

1. **No trusted OS peer attestation.** The lab coordinator compares client-reported PID to the test supervisor's expected PID and authenticates BaseManager's IPC channel and per-owner secret. That is NOT equivalent to kernel OS identity/handle provenance, especially on Windows. Python BaseManager's pickled RPC and local TCP authentication are unsuitable as an unreviewed production trust boundary.
2. **Not all raw DBAPI connections and idle pooled handles are inventoried.** The pool event hooks track actual checked-out connections from guarded Engines, but a standalone SQLite connection, Alembic driver, different Engine, or idle connection can bypass this candidate ledger. A green test cannot close the production Writer topology gate.
3. **Not a durable multi-node control plane.** JSON writes plus `os.fsync` and restart-to-LOCKOUT are a lab fail-closed mechanism, not robust Windows power-loss/rename/lock coordination. The manager is a single synthetic coordinator process, with no approved crash recovery protocol.
4. **Lifecycle limitations.** The TestClient harness validates synchronous FastAPI dependency thread transitions, but does not reproduce real Uvicorn reload, multi-worker generations, production monitoring, shutdown races or platform-native process impersonation attacks.
5. **Original external entrypoints untouched.** Scheduled backup, persistent/dev/Docker startup, CLI/Alembic, legacy upgrade and G01 `0009` remain outside this actual-app patch and must be independently interlocked before release.
6. **G01 local uncommitted tree unavailable** via the GitHub connection. Forty-six local changes remain unreviewed; do not execute `0009` or grant real migration authority.

## Evidence and scope

`test_broker.py` checks the broker's negative behavior with TEMP state. `run_lab.py` launches OS processes and queries a temporary SQLite database through the **actual modified Main FastAPI and SQLAlchemy code** while the lab broker is injected. Existing P1B-1 default-deny tests are rerun. GitHub Actions runs both Windows and Ubuntu. No actual user database, backups, migration, production app, deployment or merge is permitted.

**Exit criteria:** `P1B2_REAL_MAIN_API_AUTH_WITH_TEMP_SQLITE=TRUE`, all negative checks pass, all child processes cleaned, no Main/G01 changes, `P1B2_KERNEL_OS_IDENTITY_ATTESTED=FALSE`, nine real release gates still OPEN, V1.0 NO-GO. Development planning estimate remains 82%.
