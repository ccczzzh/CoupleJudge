# R18 — Windows reparse-point, symlink, hardlink and TOCTOU lab

**Pinned Main:** `527eb915b20258047a8a9d4bfec2f2ef3599db8d`. **Isolated branch:** `validation/r18-windows-reparse-toctou`.
Only additions under `validation/r18/` and `.github/workflows/r18-isolated.yml` are permitted. No merge, release, or production changes.

## Source-grounded motivation

The read-only audit verifies exact Git blobs for six original Main entrypoints:
- `backend/backup-local-persistent.ps1`: checks leaf database and backup folder ReparsePoint flags, then uses Python `Path.resolve`, `is_symlink`, SQLite source open and native backup; checks are not an atomic, handle-anchored operation across every parent component.
- `backend/run-scheduled-backup.ps1`: has `Assert-NotReparsePoint` per named path, hash check for the backup helper and a Windows FileShare.None lock; not a complete parent-directory handle proof.
- `backend/start-local-persistent.ps1`: checks leaf SQLite reparse flag and probes SQLite using a resolved path, but does not establish a no-race OS file identity throughout the open.
- `backend/scripts/init_local_db.py` and `backend/migrations/env.py`: use path resolution and may create directories/connect or migrate; they are not invoked by this test.
- `backend/migrations_mysql/env.py` remains raise-only and is never invoked.

## Filesystem test scope

- `temp_path_probe.py` is a deliberately *non-production* Python path/identity candidate that ONLY reads tiny `BTWN_R18_INERT_FIXTURE_` files underneath newly created OS temporary directories.
- It checks all relative components with `lstat`, detects Windows `FILE_ATTRIBUTE_REPARSE_POINT`, refuses symlinks, junctions, hardlinks, and invalid file types, and compares identities across deterministic test mutation hooks.
- `test_path_guard.py` contains unit tests for path escapes, invalid states, hardlink aliases and swap attempts.
- `real_fs_probe.py` MUST actually create and inspect file symlinks and directory symlinks on Windows, and a Windows NTFS directory junction via `mklink /J`. Hardlink and deterministic parent/file replacement probes must succeed. An unavailable Windows capability is **FAIL_CLOSED** rather than simulated as PASS.
- `source_audit.py` requires matching exact pinned Git object SHAs and validates that no protected Main source file changed on the validation branch.
- GitHub Actions runs **both Windows and Ubuntu** with no user-side ZIP, manual PowerShell or production DB access.

## Critical interpretation

Even a passing R18 proves **only that synthetic filesystem probes reproduced the test scenarios on GitHub-hosted Windows**. It does not mean the user's own Windows filesystem or the old R2/R3 scenario has been independently replayed. The R2/R3 `WINDOWS_R2_R3_SYMLINK_GATE_OPEN` must stay open until its original, exact preconditions and protection are verified in an appropriately authorized environment.

`temp_path_probe` is NOT robust against a hostile unbounded TOCTOU race between its OS calls; Windows native per-directory handle anchoring, correct sharing/disposition flags, reparse-tag controls, and backup-write durability have not been implemented or validated. **Do not transplant this experimental probe into production.** No live databases, backup scripts, scheduled tasks, migrations, G01 uncommitted sources, credentials, or user files are accessed.

## Release status

- **Nine** production safety gates remain OPEN; original public G01 `0009` remains disabled.
- Real database access: FALSE. Production file interlock deployed: FALSE. V1.0 release: **NO-GO**.
- V1.0 overall development progress: **82% planning estimate**, not a measured test coverage.
- R19 should address backup/restore, crash and durability only with synthetic databases in a separately authorized isolated environment.
