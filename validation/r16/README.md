# R16 — External Entry-Point Interlock: isolated execution candidate

Scope: validation/r16-external-entrypoint-interlocks only. Base commit: 527eb915b20258047a8a9d4bfec2f2ef3599db8d. Changes confined to validation/r16/ and .github/workflows/r16-isolated.yml.

## What is actually exercised

1. source_inventory.py reads 20 exact pinned Main Git blobs, checks known entrypoint anchors and ensures branch changes only validation files.
2. guard.py offers a TEMP-only candidate coordinator using atomic directory-lock acquisition, durable JSON replacement, a fixed expected owner list, lease/held-handle accounting, FENCE, ACK and LOCKOUT. Unknown owners and missing/corrupt state are rejected. A stale coordinator lock deliberately prevents new operations.
3. worker.py is an inert synthetic command handler. No original PowerShell script, Docker process, Uvicorn service, Alembic command or database code is imported or launched. Only .synthetic markers are created within the dedicated TEMP directory.
4. run_lab.py starts independent synthetic workers for online backup, scheduled backup, persistent startup, development startup, Docker startup and read-only CLI. It tests normal admission, cross-type drain, retained backup handle, crash, unknown owner and always-denied migration/init/upgrade attempts.
5. test_guard.py tests fail-closed state machine behavior.
6. GitHub Actions runs the inventory, unit tests and independent subprocess scenarios on Windows/Linux without asking the user to run anything.

## Findings grounded in pinned Main source

- backend/backup-local-persistent.ps1 uses sqlite3.connect and SQLite Backup API.
- backend/run-scheduled-backup.ps1 invokes the backup script and uses a separate Windows file lock.
- backend/start-local-persistent.ps1 validates a SQLite file and then starts Uvicorn.
- backend/start-dev.ps1 invokes reload-enabled Uvicorn; backend/Dockerfile starts Uvicorn separately.
- backend/scripts/init_local_db.py, baseline_existing_db.py, several historical upgrade scripts, and backend/migrations/env.py may create/open databases or invoke Alembic. backend/migrations_mysql/env.py is raise-only.
- None of these original scripts are edited, imported, executed or hooked into the R16 candidate coordinator.

## Mandatory NO-GO boundaries

- Candidate guard enforcement is NOT deployed enforcement. Existing original scripts remain outside this interlock. A person invoking them directly can bypass the isolated guard.
- Caller os.getpid() is not trusted production OS identity attestation; production Writer/Worker inventory is still unverified.
- Synthetic handle tokens are not real DBAPI/OS handles. No real database, backup restore, live process topology, power loss or real migration is tested.
- All NINE production safety release gates remain OPEN, including R2/R3 symlink uncertainty.
- The uncommitted G01 worktree and its public disabled 0009 are NOT reviewed anew in GitHub CI; no attempt is made to enable them.
- V1.0 release remains NO-GO. Overall development estimate remains 82% (planning estimate, not code coverage).

## Automatic validation

The branch-scoped GitHub workflow runs:

    python -B validation/r16/source_inventory.py
    python -m unittest discover -s validation/r16 -p test_guard.py -v
    python -B validation/r16/run_lab.py

No user-side ZIP, extraction, PowerShell or real DB command is required.

R17 should focus on the real Writer/connection topology in separately approved isolated deployment conditions. Nothing here grants production authority.
