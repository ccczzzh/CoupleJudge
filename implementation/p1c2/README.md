# P1C-2 — Native-peer maintenance authorization, TEMP SQLite backup, and raw-Writer counterexample

**Stage: executable isolated maintenance transaction, not a production P1C release.** Branch `implementation/p1c2-maintenance-temp-admission` descends from P1C-1 `f2f86788abd774afc44e189e36a7a38ff2e848a3`; protected Main is pinned to `527eb915b20258047a8a9d4bfec2f2ef3599db8d`. G01 local uncommitted files are not available to CI.

## What actually works in the isolation lab

- The independent P1B-4 native OS IPC server is extended by `maintenance_server.py` to require Linux `SO_PEERCRED` or Windows `GetNamedPipeClientProcessId` and the expected target process creation generation. The maintenance owner must be one of the supervisor-registered OS peer identities. A caller cannot self-authorize by supplying a claimed PID, role label, or environment variable.
- Only the **separate supervisor control pipe** may invoke FENCE. The ordinary authenticated workers may acquire API/background leases, track DBAPI checkouts and physical connections, and issue ACK only after drain. The maintenance agent cannot acquire an API lease or invoke migration operations.
- Maintenance operations `maintenance_probe` and `maintenance_backup` require `LOCKOUT`, all registered workers ACKed, **zero leases, zero checked-out handles and zero idle physical pool connections**, and no unknown/dead worker evidence.
- The maintenance target must be the single named **newly generated** `BTWN_P1B4_P1C2_*/P1C2_SYNTHETIC.sqlite3` file under the disposable OS TEMP root. It must be a regular file with no reparse/symlink target; unexpected names, paths, schema or incomplete states are refused.
- The broker **actually opens and integrity-checks** that disposable SQLite file and uses SQLite's native backup API to publish a **TEMP-only** verified backup. It checks copied row counts, verifies SHA-256, and refuses overwriting an existing backup or replaying the operation. This is a functional but non-production end-to-end path.
- `test_maintenance.py` exercises the strict policy in 15 cases; `run_lab.py` exercises three actual worker processes, Linux/Windows native peer IPC, a real schema and backup, spoofing, FENCE/ACK/LOCKOUT and cleanup.

## Decisive negative result: raw DBAPI Writer can still bypass LOCKOUT

The lab explicitly starts an **unregistered Python process** after LOCKOUT and runs `sqlite3.connect` to write to the disposable database. This is expected to **succeed**, and is treated as proof that P1C-2's broker is not yet mandatory for *all* Writer origins. The pre-lockout published backup must remain unchanged.

Without enforcing mandatory operating-system-level DB file ownership/ACL or a suitably isolated dedicated DB access service, an arbitrary same-user process that can open the DB file can bypass an application-level broker. Ordinary Python hooks or cooperative CLI guards do not solve that alone. This is still a **production release blocker**.

## Existing original entrypoints still intentionally refuse access

**All 16 original startup, backup, scheduled backup, Docker, CLI and SQLite/MySQL Alembic paths retain the unmodified P1C-1 early hard stop.** This stage does not grant them a working maintenance execution right. Their direct invocation denial is re-checked in CI. A synthetic broker's positive TEST permission is never accepted as permission to operate an original persistent database or migrate an original schema.

**Production gaps:** harden Windows pipe ACL/SID/impersonation and native handle-level path controls; unify exact external Writer topology; implement proper original-script admission lifetime and backup-version hash pin; authorize isolated G01 review; test real-schema backup/restore with genuine crash recovery and storage durability; independent signoffs for each of the nine release gates. This stage performs none of those unsafe operations.

## Security limits

- The P1B-4 native peer identity mechanism identifies connecting OS peer PIDs in the lab, but native pipe permissions, Windows caller token/SID, ACLs, endpoint naming, handle inheritance, symlink TOCTOU, crash-recovery concurrency and cross-user threat modeling have not been approved for deployment.
- `maintenance_server.py` is bound to disposable TEMP source names, but its path `resolve()`/`lstat()` checks are not a Windows handle-anchored, race-free production filesystem design. Its backup commit and file durability are not physical power-loss guarantees.
- This code is not installed in original PowerShell / Alembic / Docker maintenance entrypoints, and should **not be merged or deployed**. Do not modify protected Main, G01 or public `0009`.
- G01 uncommitted changes and the raise-only `0009` remain unreviewed by this GitHub test. The reported 82% remains the historic *development planning estimate*, not production safety readiness.

**Current decision: P1C-2 TEMP integration, NO-GO; 9/9 production release gates OPEN.**

## Automated evidence

`python -m unittest discover -s implementation/p1c1 -p test_original_entrypoints.py -v`

`python -m unittest discover -s implementation/p1c2 -p test_maintenance.py -v`

`python -B implementation/p1c2/run_lab.py`

`python -B implementation/p1c2/audit.py`

Windows and Ubuntu GitHub Actions perform these checks, preserving the P1B-4 native peer tests and preexisting P1B-1 default-deny application tests. Green CI means the **TEMP-only** maintenance protocol works, NOT that V1.0 can be released.
