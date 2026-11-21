# P1B-3 — OS target-generation observation and physical SQLAlchemy pool drainage

**Scope: supervised TEMP integration only. This is NOT a production-eligible OS peer authentication layer.**

Base: `implementation/p1b2-coordinator-isolated-integration`. All changes remain on `implementation/p1b3-worker-generation-pool-drain`; protected Main and G01 are not changed or merged.

## Actual source and OS integrations

- `implementation/p1b3/os_generation.py`: on Linux reads `/proc/<pid>/stat` state + kernel process starttime; on Windows reads `GetProcessTimes` creation FILETIME using `OpenProcess` / `GetExitCodeProcess`. Unsupported platforms or inaccessible/dead processes **fail closed**. Captures the expected target PID's process *generation*, not the identity of the network/RPC caller.
- `implementation/p1b3/supervised_broker.py`: enhances the P1B-2 independently running TEMP BaseManager coordinator. Every authenticated action rechecks supervised target process creation time; any missing/reused/dead process causes durable LOCKOUT and retains outstanding leases, checkout and physical-handle evidence, without automatic ACK, rescue, or restart override.
- `backend/app/database.py`: real SQLAlchemy `PoolEvents.connect` and `close` now register and release **physical DBAPI connections**, independent of request Session lease checkout/checkin. `PoolEvents.checkout`/`checkin` already account for borrowed connections. The physical close uses its original per-connection record token instead of guessing an owner from a different thread's ContextVar.
- `backend/app/maintenance_admission.py`: additional physical connection hooks default-deny when no broker is installed. There is no environment-based production enable flag.
- `implementation/p1b3/run_lab.py`: three independently spawned test Worker OS processes use the actual Main API/Auth and SQLAlchemy engine backed solely by a freshly-created synthetic TEMP SQLite file. A pooled physical connection must remain visible after request leases have ended, and must block a FENCED owner's ACK until explicitly disposed. FENCE prevents fresh sessions. The original 25 route definitions and migration files remain unchanged.
- `implementation/p1b3/test_supervised.py`: tests OS generation, forged generation, physical pool counts, forged close token, dead worker with outstanding lease and physical DBAPI record, and restart lockout.

## What passing tests would and would not prove

These checks can prove the **target Worker process** still exists with its original kernel creation generation, and that this guarded SQLAlchemy Engine records its physical pool lifetime. They **cannot authenticate the OS identity of the BaseManager RPC peer**: the client still presents self-reported owner/PID plus a supervisor-distributed secret over a test-only authenticated (pickle-based) BaseManager channel. Shared secrets are not native Windows named-pipe ACL and process-token checks or POSIX peer credentials. No kernel-backed IPC peer identity has been established. Treat any other raw `sqlite3.connect`, Alembic, unmanaged Engine, CLI or external writer as an untracked bypass.

Idle pool count does not establish ownership of every OS/DBAPI handle or guarantee storage-level durability. A lost worker enters conservative LOCKOUT without decrementing its handles or leases. No production restart recovery, authorization to reopen, maintenance migration, or administrative override exists.

## Nonnegotiable constraints

- No real DB, credentials, user data, G01 local uncommitted worktree, `0009`, backup, migrations, production server, deployment, protected Main edit or merge.
- Existing production entrypoints for scheduled backup, CLI, Alembic, persistent startup and Docker are still not integrated.
- The work is **not deployable**; default startup and database admission outside explicit TEST-only monkeypatch injection remain HTTP 503.
- The nine original production release gates remain **OPEN**. V1.0 remains **NO-GO**. Historic 82% is a planning estimate, not release readiness.

## CI commands

`python -m unittest discover -s implementation/p1b -p test_admission.py -v`

`python -m unittest discover -s implementation/p1b2 -p test_broker.py -v`

`python -m unittest discover -s implementation/p1b3 -p test_supervised.py -v`

`python -B implementation/p1b3/run_lab.py`

`python -B implementation/p1b3/audit.py`

Windows and Linux GitHub runners perform these automatically. Any skipped/failed stage stays a failed stage and does not authorise a release.
