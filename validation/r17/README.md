# R17 — Writer / SQLAlchemy Engine-Pool connection topology (isolated verification)

**Base Main pin:** `527eb915b20258047a8a9d4bfec2f2ef3599db8d`. **Branch:** `validation/r17-writer-connection-topology`. Scope: validation files and branch-only workflow; NO Main/G01 source edits, NO merge.

## Real pinned Main findings (read-only Git blob audit)

- `backend/app/database.py` has the only `create_engine` and `sessionmaker` inside the pinned `backend/app` tree; `_session_factory` is `@lru_cache(maxsize=1)` and its `get_db` generator owns business Session scope.
- `backend/app/dependencies.py:get_current_user_id` separately calls `_session_factory` and independently opens its authentication Session. A shared cached Engine is NOT equivalent to a single Session or single owner.
- The authentication API also receives `get_db` for login/logout. Business, auth, background jobs and external scripts must not share a falsely unified count.
- Additional fixed external Writer surfaces include online/scheduled backup, startup paths, SQLite init/baseline, and Alembic. The static inventory scans all pinned app Python files and records key external paths.

## Executable synthetic-only results

- `inert_driver.py`: SQLAlchemy `DefaultDialect` with completely inert DBAPI. Supports only SELECT 1 and SELECT 42 in memory; no SQLite, MySQL, real DB, filesystem DB, socket or external network access.
- `topology.py`: candidate TEMP-only Engine/Pool instrumentation. Attributes checkout/checkin to explicit synthetic owner leases; rejects new admission after FENCE; records retained connections and raw inert DBAPI bypass; keeps LOCKOUT on recovery.
- `run_lab.py`: loads the **exact pinned Main `app/database.py` blob** into a disposable TEMP module, intercepts only its `create_engine` callable to return the registered inert SQLAlchemy Engine. The original `get_db` code remains intact. The auth Session is exercised through the same factory; the actual dependency code is statically audited, not executed with real auth data.
- `test_topology.py`: negative regressions for leaked checkouts, forged/unknown owner, unsafely re-opened scope, held cursor/DBAPI, partial ACK, restart and corrupted state.
- `.github/workflows/r17-isolated.yml`: Windows/Linux GitHub runner checks with pinned SQLAlchemy/FastAPI; no user action or ZIP.

## Explicitly NOT proven (nine OPEN release gates)

- A valid synthetic owner label / matching local PID is NOT trusted OS process identity attestation. It cannot prove all production Uvicorn workers, reloader process generations, background threads, CLI jobs or their engines are inventoried.
- Direct real SQLite/MySQL driver access outside the synthetic monitor still bypasses this candidate instrumentation. A raw **inert** DBAPI handle intentionally demonstrates the detection limit. Production interlocks are not deployed.
- TEMP state replacement is not crash/power-loss durability evidence. Restart is conservatively LOCKOUT, without automatic recovery approval.
- This CI does not inspect uncommitted G01 local changes, does not rerun R2/R3 symlink reproduction and does not authorize any G01 public `0009` migration.
- **No real SQLite/MySQL**, real app auth session data, external backup, Alembic, Docker, actual Uvicorn server, or production database connectivity.
- Release authority: **NO-GO**. Open gates: **9**. V1.0 overall development planning estimate: **82%**.

Next R18 should verify Windows symlink/reparse/TOCTOU in a truly authorized, isolated sandbox, not on live data.
