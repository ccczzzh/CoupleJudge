# P1C-1 — Hard-fence original startup, backup, CLI and Alembic entrypoints

**Branch:** `implementation/p1c1-original-entrypoint-default-deny`, based on validated P1B-4 SHA `e06d559745fd525f2ddb9391da81a47775d1086a`. Protected Main remains `527eb915b20258047a8a9d4bfec2f2ef3599db8d`. Local detached G01/uncommitted changes remain untouched and NOT reviewed.

## Concrete source edits, not a wrapper script

**16 original execution entries are directly modified on this UNMERGED staging branch**:

- Four original PowerShell launch paths: `backup-local-persistent.ps1`, `run-scheduled-backup.ps1`, `start-local-persistent.ps1`, `start-dev.ps1`. The first executable statements after optional `param` and setting `$ErrorActionPreference = "Stop"` explicitly throw `BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR`. All pre-existing code is preserved *after* the hard stop and cannot run.
- Both original Alembic environment modules: `migrations/env.py` (SQLite, online and offline) and `migrations_mysql/env.py` (already raise-only). Both now call the stdlib-only `p1c_gate.require_entrypoint(...)` immediately after the module docstring, before loading Alembic, SQLAlchemy, configuration or creating any directory.
- Nine original Python script modules: `init_local_db.py`, `baseline_existing_db.py` and the seven `upgrade_step*` scripts. They call the same default-deny guard before importing sqlite3, SQLAlchemy, Alembic, or touching a path; preserved future imports remain first where required by Python.
- The **original** `backend/Dockerfile`: copies `p1c_gate.py` into the image and inserts its denial as a mandatory `&&` precondition before `exec python -m uvicorn`. The default application lifespan still denies without an authorized broker.
- The new shared `backend/p1c_gate.py` has **no environment flag, network client, API token, magic file or allow mode**. It always raises. This is an intentional non-deployable staging change, not a production coordinator.

## CI verification

`test_original_entrypoints.py` directly executes the **original, changed** Python module paths, PowerShell script files (including `-CheckOnly` and intended backup modes), and the Docker CMD guard. It asserts non-zero exit and a single explicit denial marker **before any file, backup, schema, DB or server I/O**. It statically checks that the Python guard is the first executable action after docstring / legal future imports and that the PowerShell hard stop precedes all path/environment operations.

CI also re-runs actual staged Main P1B-1 through P1B-4 regressions with TEMP SQLite. Source audit requires exactly 16 original script/Docker/Alembic edits, exactly five new guard/audit/test/docs/workflow files, and the pinned protected Main/G01 scope unchanged. Windows and Ubuntu must both pass.

## Limits, real bypass and required next work

1. **ALL executable original entries are currently BLOCKED**, including checks, imports and startup. This branch is deliberately **unusable as an application** and MUST NOT be deployed or merged to Main. These are enforced hard stops, not completed production maintenance admissions.
2. The isolated P1B-4 native IPC test has OS-derived peer PID identity for its own *test-only* workers, but that IPC is **not connected to** these 16 original entrypoints. There is **no approved OS-authenticated maintenance lease** to replace the hard stop.
3. Scheduled backup has an independent frozen SHA256 check of `backup-local-persistent.ps1`; an authorized future integration must update and re-approve that hash in the appropriate source review. Do not bypass the hash just to make the scheduler work.
4. All writers are **NOT** enrolled: an external unmodified Python process can still open SQLite with raw `sqlite3.connect`, and Docker/external deployment origins/credentials cannot be forced to enroll by application-level Python hooks alone. A device or storage/ACL policy plus comprehensive external launcher coverage may be necessary. P1B-4 demonstrates the bypass on a synthetic DB.
5. A hostile process with write access to this staging source can edit or omit a Python/PowerShell guard. Only a separately approved deployment/OS access-control design can secure this threat model.
6. The local G01 46 uncommitted edits are not present in GitHub CI. G01 public `0009` remains raise-only per earlier local evidence but was **not independently reread** in this phase; migration remains prohibited.
7. No live DB, real backup, schema migration, production app, Docker service, direct real Uvicorn, external scheduler, G01 or protected Main was opened or modified.

## P1C-2 acceptance (future, NOT authorized here)

Replace these deny-only barriers **in the original path** with a valid OS-peer-authenticated maintenance admission protocol, using exact Worker generation, all Writer/Engine/Pool/DBAPI topology and scheduler/CLI/DB connection evidence. Prove unknown/raw Writer cannot open the real target DB (or the coordinator cannot ACK/allow maintenance), and that FENCE, drain, ACK and LOCKOUT survive process crash. Add Windows named-pipe ACL/SID + provenance checks, G01 review and real backup/restore/durability only after independent authorization.

**Current status:** P1C-1 ORIGINAL_ENTRYPOINTS_DEFAULT_DENY, **9/9 production release gates OPEN**, 82% historic planning estimate, V1.0 **NO-GO**. The presence of a failing original script is intentional, not an indication of a deployed working interlock.
