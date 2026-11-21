# P1C-5 — Dedicated OS database identity: deny same-app-account raw SQLite while allowing DB-service writes

**Stage: TEMP-only storage boundary prototype, not deployable.** Branch `implementation/p1c5-dedicated-db-account-storage-isolation`, directly based on successful P1C-4 SHA `4626105ebec8759e7b9a29a1e01f53f8186ce94d`. Protected Main fixed at `527eb915b20258047a8a9d4bfec2f2ef3599db8d`; local G01 detached/uncommitted tree is not touched.

## What is actually tested

**Previously (P1C-4):** an independent process with a different account/UID could not open a SQLite file held by the *application* user. That alone did NOT stop a second unregistered process under the same app account.

**Now (P1C-5):** the app identity deliberately has **no direct SQLite permissions**, and an independent **database-service identity** is the only unprivileged role that can create and modify it. Both accounts can read a public sibling marker, ensuring denied DB access is not merely failure to launch Python or reach the fixture path.

- **Linux:** use existing OS UID `nobody` as an isolated TEST service identity. A `/tmp/BTWN_P1C5_*/vault` is transferred to `nobody` with directory mode `0700`; the service process creates SQLite with umask `077`. A completely unregistered ordinary app-UID process must read a public sibling and receive `PermissionError` directly opening vault SQLite. An attempt to invoke the **same service actor code** as the app UID must fail to write. The service UID must then prove the original row is untouched and append a second predefined row. Supervisor temporarily uses `sudo` to prepare/clean the disposable lab only.
- **Windows:** ONLY on disposable hosted GitHub Windows Runners with exact GitHub environment checks, create **two separate random standard local accounts** (`p1c5svc*` and `p1c5app*`) via `net user`. `icacls` gives the service principal full rights in a new `BTWN_P1C5_*` system-TEMP vault; the app principal has only root traversal and public sibling read. The private vault has no inherited general Users/Authenticated Users ACE. Two real OS logon identities execute separate `CreateProcessWithLogonW` processes. The service identity must create and verify SQLite, the app identity must read public marker but receive `PermissionError` on raw DB access, a second unregistered app-identity child cannot append a row, and the service identity must verify unchanged content then append and verify its own row. Both random accounts are deleted in `finally`; the entire TEMP root is cleaned. Missing admin rights, rejected ACL commands, process launch failure or incomplete cleanup **FAILS**, never SKIPS.
- The actor accepts **only five fixed TEST operations**: `init`, `append`, `verify1`, `verify2`, `probe`; it cannot receive SQL, arbitrary DB paths, migrations, backups, production credentials, or `0009` operations. `test_actor_policy.py` verifies normal fixed behavior plus strict TEMP-only path rejection and unsupported operation denial. The original app/service configuration is **not modified**.

## Why this matters — and what it does NOT prove

Under this lab's explicit OS identity split, a separate process that runs under the **same unprivileged app account** can no longer bypass the application-level coordinator by calling `sqlite3.connect`: that app identity is physically denied direct file access. Only the distinct service account can open SQLite. This is stronger evidence than P1C-4's one-owner protection.

However, the privileged CI supervisor can change DACLs or run `sudo`; privileged OS actors remain outside the demonstrated adversary model. These are two deliberately created TEMP principals, **not installed application Windows services**, production credential lifecycles, service ACL hardening, nor authoritative mapping of existing app Worker identities.

Also **no long-lived, OS-authenticated database service IPC gateway is deployed here**: the supervisor launches fixed-operation service-account children on a disposable fixture. Production API/Auth, scheduler, startup, Alembic, Python `sqlite3`, and Docker have not been migrated to use a mandatory service. Existing P1B/P1C native IPC prototypes are still isolated and cannot authorize production database activity.

Before a real release, the implementation must provide a persistent exclusive service identity with real OS-ACL ownership and handle race mitigation, a validated OS-authenticated API-to-service IPC/SQL operation boundary (including same-user untrusted code, cross-process lifetime and restart), all original entrypoint migration, Windows pipe DACL/SID auditing, G01 reconciliation, backup/restore/durability and privileged recovery SOP. The real underlying SQLite path must be unreadable/unwritable by all untrusted processes; the service process itself must resist misuse and arbitrary SQL.

**Nonnegotiable:** 9 production release gates remain OPEN, 82% remains a historical development-planning estimate only, V1.0 is **NO-GO**. Nothing is merged to Main; G01 46 local changes untouched; `0009` never executed. No live project database, persistent backup or migration is opened.

## Evidence

`.github/workflows/p1c5-isolated.yml` runs Windows/Ubuntu actual OS account/UID checks and actor policy negatives; preserves all 16 P1C-1 original-entrypoint denial checks, P1C-4 real original PowerShell TEMP proof, and source boundary audit. All results and failures must be reported as observed from matching run SHA.
