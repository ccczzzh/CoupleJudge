# P1C-6 — Dedicated-identity long-running SQLite daemon and OS-native IPC (isolated TEMP lab)

**Status: isolated integration, not production deployment.** New staging branch `implementation/p1c6-dedicated-db-service-native-ipc` is descended directly from verified P1C-5 SHA `43699d2c14f40c3775bd0194377b5f9ff4770867`. Protected Main stays `527eb915b20258047a8a9d4bfec2f2ef3599db8d`. Local G01 detached/uncommitted source is untouched.

## Functionality implemented in P1C-6

- A **long-lived SQLite database daemon** is launched as a real **different operating-system principal** from the ordinary application client and CI supervisor. The service principal owns an OS-private `vault/SERVICE_ONLY.sqlite3` under a fresh `BTWN_P1C6_*` disposable directory; a client with the ordinary app identity may read a sibling public marker but **cannot directly open the SQLite file**.
- **Windows:** two ephemeral local users, created only on a GitHub-hosted Windows runner, have different real SIDs. The service runs via `CreateProcessWithLogonW`, owns the private test vault, and exposes a named pipe with a specified DACL. The service reads the connected caller's kernel PID with `GetNamedPipeClientProcessId`, uses `ImpersonateNamedPipeClient`/`OpenThreadToken`/`GetTokenInformation(TokenUser)` to derive the **connected client SID**, and queries kernel process creation time. A request-supplied role or PID is not authoritative.
- **Ubuntu:** the daemon runs under the existing `nobody` service UID and a distinct temporary app UID uses the Unix socket. `SO_PEERCRED` supplies the connecting PID and UID; the service checks the process generation from `/proc/<pid>/stat`. `vault` is owned by the service UID with mode `0700` and database created with `umask 077`; the socket resides in a service-owned IPC directory.
- The native transport uses bounded JSON bytes, not pickle, and exposes **no arbitrary SQL or user-defined database path**. An app UID/SID may invoke only `count` and `append` (fixed synthetic marker) while OPEN. Only the separate supervisor UID/SID may query service status, FENCE, ACK (LOCKOUT), or stop the daemon. App-side spoofed `role=supervisor`, unknown operations, and injected SQL are rejected.
- The service serializes all database accesses in **one owning OS process** and closes every SQLite handle when an operation finishes. FENCE denies subsequent app operations; ACK requires FENCED, then persists LOCKOUT. Restart of an existing database/state always enters LOCKOUT, including after a forced termination while OPEN. A killed Linux test daemon leaves a Unix socket inode that is removed by an explicitly privileged **TEST supervisor** before restart; this is a documented lab recovery step, not a production recovery protocol.
- There are two real-OS integration scenarios per platform: a normal cross-account request, FENCE/ACK/LOCKOUT scenario, and an abrupt service-kill/restart-into-LOCKOUT scenario. Test accounts and entire fixture directories are cleaned at the end. Policy tests reject forbidden operations, role spoofing, missing framing, and non-TEMP roots.

## Critical production boundaries — nine release gates remain OPEN

1. **This daemon is not wired into the original Main app.** Main's actual SQLAlchemy Engine/API/Auth dependencies and all original backup/CLI/Docker/Alembic paths remain unchanged from previous isolated stages, including default-deny behavior. The service demonstrates a possible future mandatory DB routing model, not a deployed application data path.
2. **No real application schema is migrated.** Only a disposable single-table synthetic database is operated on, with fixed test statements; there is no arbitrary SQL/ORM protocol or migration authority. The service cannot execute G01 `0009`.
3. The service's in-memory serialized request handler is not a proven production Worker lease/drain/topology protocol. **Any separate process with the approved app SID/UID can invoke whitelisted operations**; there is no worker PID roster, generation-bound authorization grant, rate limiting, connection exhaustion policy, or independent audit trail for all production writers.
4. OS access-control proofs are scoped to unprivileged app principals. Administrator/root and the service principal itself could still modify the file, and a compromised service process could bypass its own fixed RPC policy. Production would need privilege minimization, Windows pipe DACL/SID/impersonation review, ownership provenance and platform deployment testing.
5. Crash recovery in this lab fails closed, but its file rename/fsync, stale Unix socket cleanup, and Windows path checks are not a full power-loss/durable protocol. Windows backup reparse/TOCTOU and production storage durability gates remain OPEN.
6. The real user's G01 local dirty tree (46 changes) is not available in GitHub CI and has **not** been reviewed, approved for execution, or merged. Main has not been touched. Production release remains **NO-GO**.

**Development planning estimate remains the historic 82% (not safety readiness). No Main merge or PR into Main is authorized by passing CI.**

## Automated verification

`python -m unittest discover -s implementation/p1c6 -p test_policy.py -v`

`python -B implementation/p1c6/run_lab.py`

`python -B implementation/p1c6/audit.py`

GitHub Actions runs these on Windows and Ubuntu with actual separate service/app identities. It also preserves the P1C-5 service-account ACL, P1C-4 original PowerShell TEMP backup, P1C-1 original-entrypoint DENY, and P1B-4 kernel peer regressions, with no production user database access.
