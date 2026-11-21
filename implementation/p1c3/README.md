# P1C-3 — original Python maintenance entrypoint integration + OS filesystem identity checks

**STAGING / TEMP ONLY. DO NOT DEPLOY.** Protected `main` SHA: `527eb915b20258047a8a9d4bfec2f2ef3599db8d`. Branch `implementation/p1c3-temp-original-admission-os-acl` derives from P1C-2 `0fe2046d1abaa62777c82a7486c6a423a035f705`.

## What is substantively new

- **Actual original entrypoint:** `backend/scripts/baseline_existing_db.py` remains the unchanged original CLI module with its early `p1c_gate.require_entrypoint('baseline_existing_db')`. The `backend/p1c_gate.py` implementation now recognizes a supervisor-installed, **in-memory, single-process test bridge** for *only that one label*. With no installed bridge, direct CLI calls still fail before any database/file I/O, as in P1C-1.
- **Native OS-peer-authorized invocation:** `implementation/p1c3/run_lab.py` spawns a distinct OS process which executes `runpy.run_module('scripts.baseline_existing_db', run_name='__main__')`. The guard enters `implementation/p1c3/bridge.py`, registers the **actual child PID** with the P1C-2 maintenance coordinator via Linux `SO_PEERCRED` / Windows named-pipe client PID, and waits for maintenance instructions. It requires FENCE, drained physical DBAPI connections, ACK and LOCKOUT before returning a disposable SQLite integrity check or backup result.
- The bridge **raises `SystemExit(0)` before the original baseline's legacy schema/migration or real database logic can run**. If the bridge is not installed or returns normally, the guard raises and refuses. This is an authorized TEMP-mode early dispatch, **not a production-mode authorization** and not proof that a real baseline operation is safe to execute.
- The TEMP broker uses the existing P1C-2 SQLite native backup API, SHA-256 and row integrity checks on a newly created `BTWN_P1B4_P1C3_*/P1C2_SYNTHETIC.sqlite3` fixture. All other 15 original PowerShell, Docker, Alembic and CLI entrypoints remain P1C-1 default-deny. In particular, the original persistent backup PowerShell script **has not been enabled**.

## Actual OS access permission tests

- **Ubuntu:** the test creates a disposable 0700 directory and 0600 SQLite file, then launches a **different-UID process** (`sudo -n -u nobody`) to attempt a kernel `os.open(O_RDWR)` on that path. The OS must deny access. Unavailable UID helper is FAIL, not a skipped/pass test.
- **Windows:** the test uses `OpenProcessToken`, `CreateRestrictedToken` with a RESTRICTED_CODE restricting SID (`S-1-5-12`), `ImpersonateLoggedOnUser`, and `CreateFileW` to verify that a **restricted native access token cannot read/write** the disposable SQLite file. A failure to create/impersonate the token is a FAILED test. **Windows does not yet have a verified separate-account independent-process denial test**; this cannot be misrepresented as equivalent to Ubuntu's other-UID process result.
- Both OS tests also run an **unmanaged same-user Python subprocess** that successfully inserts a row in that same disposable SQLite. This explicitly proves file permissions restricted to one user **do not** stop other, unregistered processes running as that user.

## Non-negotiable limits

1. A temporary test callback installed in Python interpreter memory is not a deployable authorization mechanism, even though the backup request itself undergoes a kernel-derived native IPC peer check. A malicious same-user process could forge an in-memory callback, but this stage's callback only leads to a hard stop or tightly confined TEMP operation; no original persistent database operation is exposed.
2. The original 16-entrypoint allow/deny policy remains operationally **default DENY** outside one supervisor-controlled temporary CLI test. The original SQLite backup, scheduler, Docker startup, application and Alembic scripts are **not enabled**. P1C-2 native backup remains a TEMP-only test service.
3. Linux directory modes and Windows restricted-token test do **not** provide a service-account-bound access-control design for all live Writer processes. Windows named pipe DACLs/SIDs, actual distinct service identities, direct same-user SQLite bypasses, all original launchers and backup hash pins remain unresolved.
4. The P1C-2 test backup path is still not an atomic Windows handle-bound, reparse/TOCTOU-safe production data path, nor is physical power loss durability proven.
5. No real SQLite/MySQL database, production backup, restore, migration or `0009` execution; no changes to protected Main or local G01, and G01's 46 uncommitted source files remain unavailable to this GitHub CI.

**Decision: the first real original Python CLI can obtain valid TEMP-only maintenance clearance and stop safely; operating-system permission tests are explicitly scoped. Same-owner raw SQLite remains a confirmed bypass; nine production gates OPEN; V1.0 NO-GO.** Historic overall planning estimate remains 82%, not release readiness.

## CI evidence

Workflow `.github/workflows/p1c3-isolated.yml` runs the original P1C-1 direct-call 10 tests, P1C-2 policy tests, P1C-3 original-module/native-IPC/FENCE/backup and Linux or Windows native filesystem identity tests, and P1B-4 peer proof on hosted Windows and Ubuntu. It audits exact allowlisted changes only and guarantees disposable DB filenames do not leak to the repository.
