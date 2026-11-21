# R19 — Synthetic SQLite backup, recovery and process-kill durability rehearsal

## Scope and provenance

Branch: `validation/r19-synthetic-backup-restore-durability`, created from pinned Main `527eb915b20258047a8a9d4bfec2f2ef3599db8d`. Only files inside `validation/r19/` and `.github/workflows/r19-isolated.yml` may change. **Do not merge or deploy**.

`source_audit.py` verifies six fixed Main Git blob SHAs and backup/migration code anchors without executing original scripts. The real G01 uncommitted local worktree is NOT accessed.

## What R19 actually tests

- An **entirely new, generated** SQLite database with the eight expected table NAMES, only invented records and foreign key constraints. These are simplified synthetic fixtures, **not production schemas or records**.
- Actual Python stdlib SQLite Backup API taking a read-only source connection. Snapshot is verified by SQLite `integrity_check`, `foreign_key_check`, table names, table-by-table row counts, canonical content SHA256, and backup file SHA256.
- A `.intent.json` journal before copying, `.partial` snapshot while copying, file-level `os.fsync`, final rename, verification manifest, and separate restore into a never-overwritten `restores/` file with its own intent, partial and verification marker.
- A working WAL database is backed up while another synthetic connection holds **uncommitted** changes. Those changes must not appear in the finished snapshot.
- Every phase from intent through publication can terminate its **own synthetic child process** with `os._exit(93)`. A separate subprocess is **killed** after writing the partial snapshot. Subsequent operations must refuse orphans instead of silently cleaning them or auto-resuming.
- A standalone recovery rehearsal verifies a new restored synthetic SQLite file. Source database bytes and contents remain unchanged.
- GitHub-hosted Windows and Ubuntu runners perform the full tests automatically; no user ZIP or PowerShell.

## Important limitations and unresolved real release gates

- This is a reference **synthetic-only** implementation, not a patch to the original `backend/backup-local-persistent.ps1` or scheduled backup and launch paths. Those original paths are neither run nor integrated with the maintenance coordinator.
- Terminating a test process, creating staged `.partial` files and calling `os.fsync` **do not prove physical power-loss durability**. In particular, Windows write-cache/volume flush, NTFS metadata durability, file replacement under hostile TOCTOU, G01 0009 application migration and full restore of a production schema are NOT tested.
- Windows backup-specific true original directory/reparse checks and original R2/R3 reproduction remain open. R19 deliberately leaves all **9 production release gates OPEN**.
- The synthetic database is created solely under a fresh `BTWN_R19_*` OS temporary directory using a fixed `synthetic_active.sqlite3` name. No real SQLite, MySQL, account credentials, user files, production backups, Docker application, scheduler, Alembic migrations, real app DB or G01 tree is ever touched.
- Even a successful GitHub-hosted Windows run is not a customer Windows production restore or power-off test.
- V1.0 release: **NO-GO**; V1.0 overall development planning estimate: **82%**, NOT release readiness or test coverage.

## Automated entrypoints

`python -B validation/r19/source_audit.py`

`python -m unittest discover -s validation/r19 -p test_synthetic_backup.py -v`

`python -B validation/r19/run_lab.py`

The R19 workflow performs these automatically on Windows/Linux GitHub runners.

## Next stage

R20 is the planned final synthesis and GO/NO-GO safety review, **not an assumption that the nine still-open gates can be closed**. Closing them requires real authorized owner and backup/migration evidence, including production interlocks, platform-specific durability and release approvals.
