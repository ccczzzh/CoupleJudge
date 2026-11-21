# P1C-4 — Original PowerShell TEMP backup proof + actual different-account OS file permission test

**ISOLATION ONLY / NOT A DEPLOYABLE RELEASE.** Protected Main is `527eb915b20258047a8a9d4bfec2f2ef3599db8d`; branch `implementation/p1c4-independent-os-identity-original-backup` descends from successful P1C-3 head `6e49a0bd829754957fa88309d9aad2523b077c72`.

## Original backup script integration (precise scope)

- `backend/backup-local-persistent.ps1` is the **actual original script**, not a copied wrapper. It now accepts an explicit **`-P1C4TempOnly`** experimental branch plus `-P1C4Root`, and executes `implementation/p1c4/ps_temp_actor.py` before the original P1C-1 early hard stop. Without the explicit TEMP-only switch, both `-CheckOnly` and `-Backup` still fail closed exactly as before.
- The test helper enforces an existing, real, nonsymlink root directly under OS TEMP, with an exact prefix `BTWN_P1B4_P1C4_` and only the single synthetic `P1C2_SYNTHETIC.sqlite3` fixture. It does **not accept** a real database path, archive directory, migration option, unrestricted backup output, or production credential.
- The original PowerShell script **starts a child Python process**, and this Python actor (not PowerShell itself) is the OS-kernel-identified native IPC peer. The independent maintenance coordinator verifies that child PID + creation generation via Linux `SO_PEERCRED` or Windows `GetNamedPipeClientProcessId`. This distinction matters: P1C-4 does not claim to authenticate the original PowerShell process token/parent-child chain.
- With API Worker open, FENCE makes all new requests invalid and the actor's early probe is denied. After all tracked DBAPI handles are closed and the API ACKs, the test actor ACKs LOCKOUT, performs SQLite integrity check and a single SQLite native backup into the TEMP root, verifies SHA-256, and PowerShell exits **before any historical persistent E-drive backup body**. The helper uses TEMP rendezvous files purely for orchestration, never as a source of broker trust.
- Scheduled backup script's pinned SHA and original persistent paths are unchanged. All other original entrypoints retain their P1C-1 hard-stop behavior, and public `0009` remains disabled.

## Actual separate OS identity access checks

- **Linux:** a distinct `nobody` UID Python subprocess may open a public sibling test marker but must fail to open a `0600` synthetic SQLite database under the same `0755` TEMP directory. Denial must be `PermissionError`, otherwise the test FAILS.
- **Windows (new compared to P1C-3):** on an **ephemeral hosted GitHub Windows Runner only**, create a temporary standard local account with a random password using `net user /add`, use `icacls` to give that account read/traverse access to a sibling marker while removing inherited rights from the disposable SQLite file, then launch a **genuinely different-account process** using Microsoft `CreateProcessWithLogonW`. It must read the marker successfully and receive `PermissionError` attempting the database `os.open(O_RDWR)`. The alternate account is removed in `finally`. A runner that cannot create a distinct account or process must **FAIL, not silently skip**.
- Both OS tests intentionally demonstrate that the same original user account can still run an unregistered process and modify the SQLite fixture. **File ACLs do not stop all unregistered same-account Writers**, and therefore production Writer topology remains unproven.

## Failure / production boundaries

1. The `-P1C4TempOnly` branch is an isolated test dispatch, **not permission to execute the real PowerShell backup script body**. Passing CI only means original script invocation was exercised and forked into the strict TEMP-only path.
2. Windows test does not establish a real service-account deployment, hardened DACL/owner policy, password lifecycle, named-pipe access token/DACL, kernel-parent provenance or storage crash recovery. The only account created is on a disposable GitHub Actions runner, never on a user PC.
3. A future production design needs a truly separate database service identity, protected storage/ACLs and cross-process admission enforcement. Same-user scripts may still bypass `sqlite3.connect` if granted file access; a Python-only broker cannot prevent that by itself.
4. G01 uncommitted 46 local changes remain inaccessible to GitHub. `0009` must not run. Neither original backup's persistent E-drive paths nor a real SQLite/MySQL database, release, Docker app, Alembic upgrade, or filesystem outside TEMP has been touched.
5. Linux sudo and Windows local-user creation are **test runner only** operations. The test refuses invocation on normal Windows installations (`GITHUB_ACTIONS`, `GITHUB_REPOSITORY`, `RUNNER_OS` safeguards), and cleans up temporary accounts. No false PASS if OS account creation or cleanup is blocked.

**Exit/decision:** P1C-4 test proof is useful but 9/9 production release gates remain **OPEN**. Overall development estimate still the historical ~82% planning approximation; V1.0 **NO-GO**.

## GitHub Actions

`.github/workflows/p1c4-isolated.yml` runs actual P1C-1 default-deny original script checks, P1C-2 maintenance policy, native OS different-account tests, actual original PowerShell TEMP backup integration, P1B-4 IPC identity tests and branch allowlist audit on Windows and Ubuntu. The Runner must report native different-account checks as successful — not skipped.
