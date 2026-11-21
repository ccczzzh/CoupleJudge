param(
    [switch]$CheckOnly,
    [switch]$Backup,
    [switch]$P1C4TempOnly,
    [string]$P1C4Root
)

# P1C-4: EXCLUSIVELY a disposable, CI-supervised test dispatch.
# There is NO pathway from the TEMP bridge to the legacy persistent backup.
# Without this explicit test-only branch, the original script STILL DENIES.
$ErrorActionPreference = "Stop"
if ($P1C4TempOnly.IsPresent) {
    if ($CheckOnly.IsPresent -eq $Backup.IsPresent) {
        throw "BTWN_P1C4_TEMP_EXPECTS_EXACTLY_ONE_MODE"
    }
    $labSource = [System.IO.Path]::GetFullPath(
        "$PSScriptRoot/../implementation/p1c4/ps_temp_actor.py"
    )
    $labMode = if ($Backup) { "backup" } else { "check" }
    & python -B $labSource $P1C4Root $labMode
    if ($LASTEXITCODE -ne 0) {
        throw "BTWN_P1C4_TEMP_ONLY_FAILED"
    }
    exit 0
}
throw "BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR: backup_local_persistent"

if ($CheckOnly.IsPresent -eq $Backup.IsPresent) {
    throw "Specify exactly one mode: -CheckOnly or -Backup."
}

$project = [System.IO.Path]::GetFullPath(
    (Join-Path $PSScriptRoot "..")
)

$python = Join-Path $project ".venv\Scripts\python.exe"

$archive = "E:\Code\Unity Hub\Code\CoupleJudge_local_archive"

$database = Join-Path $archive (
    "database_active\btwn_e2e.sqlite3"
)

$backupFolder = Join-Path $archive (
    "database_scheduled_backups"
)

Write-Host "===== BTWN ONLINE SQLITE BACKUP ====="

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "STOP: Project Python executable missing."
}

if (-not (Test-Path -LiteralPath $database -PathType Leaf)) {
    throw "STOP: Persistent database missing."
}

if (-not (Test-Path -LiteralPath $archive -PathType Container)) {
    throw "STOP: Local archive root missing."
}

$dbItem = Get-Item -LiteralPath $database

if (
    ($dbItem.Attributes -band
        [System.IO.FileAttributes]::ReparsePoint) -ne 0
) {
    throw "STOP: SQLite database is a reparse point."
}

if ($dbItem.Length -lt 4096) {
    throw "STOP: SQLite database unexpectedly small."
}

if (Test-Path -LiteralPath $backupFolder) {
    $folderItem = Get-Item -LiteralPath $backupFolder

    if (-not $folderItem.PSIsContainer) {
        throw "STOP: Backup destination is not a directory."
    }

    if (
        ($folderItem.Attributes -band
            [System.IO.FileAttributes]::ReparsePoint) -ne 0
    ) {
        throw "STOP: Backup directory is a reparse point."
    }
}

$mode = if ($CheckOnly) { "check" } else { "backup" }

# Python is passed through standard input, NOT -c.
# This avoids Windows PowerShell 5.1 argument quoting errors.
#
# Only ASCII source text is embedded. No passwords or
# real user records are printed.

$pythonCode = @"
import hashlib
import os
import shutil
import sqlite3
import sys
import uuid

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

source_input = Path(sys.argv[1])
backup_dir_input = Path(sys.argv[2])
mode = sys.argv[3]

if mode not in ("check", "backup"):
    raise RuntimeError("Invalid backup execution mode")

source = source_input.resolve(strict=True)
archive = backup_dir_input.parent.resolve(strict=True)

if source.name != "btwn_e2e.sqlite3":
    raise RuntimeError("Unexpected database filename")

if source.parent.name != "database_active":
    raise RuntimeError("Unexpected database directory")

if source.parent.parent != archive:
    raise RuntimeError("Archive location mismatch")

if backup_dir_input.name != "database_scheduled_backups":
    raise RuntimeError("Unexpected backup destination")

if source.is_symlink() or archive.is_symlink():
    raise RuntimeError("Symlink source or archive is not allowed")

if not source.is_file():
    raise RuntimeError("Source database missing")

if backup_dir_input.exists():
    if not backup_dir_input.is_dir():
        raise RuntimeError("Backup destination is not a directory")
    if backup_dir_input.is_symlink():
        raise RuntimeError("Backup directory is a symlink")

required_tables = {
    "users",
    "couples",
    "decisions",
    "outcome_reviews",
    "outcome_review_archives",
    "outcome_revisions",
    "compromise_records",
    "auth_sessions",
}

def sha256_file(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest()

def inspect_connection(db):
    integrity = db.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    fk_errors = len(
        db.execute("PRAGMA foreign_key_check").fetchall()
    )

    tables = {
        r[0]
        for r in db.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table'"
        )
    }

    if integrity != "ok":
        raise RuntimeError("SQLite integrity check failed")

    if fk_errors != 0:
        raise RuntimeError("SQLite foreign key errors detected")

    if not required_tables.issubset(tables):
        raise RuntimeError("Required application tables missing")

    return {
        "integrity": integrity,
        "foreign_keys": fk_errors,
        "table_count": len(tables),
    }

def inspect_file(path):
    # Only use immutable for a completed standalone backup.
    uri = path.resolve(strict=True).as_uri()
    uri += "?mode=ro&immutable=1"

    with closing(sqlite3.connect(
        uri, uri=True, timeout=15
    )) as db:
        db.execute("PRAGMA query_only=ON")
        return inspect_connection(db)

# mode=ro prevents accidentally creating a new activity DB.
# Do not use immutable=1 against the live source, since
# that could ignore active WAL data.

source_uri = source.as_uri() + "?mode=ro"

print("MODE:", mode.upper(), flush=True)
print("SOURCE_DATABASE: E_DRIVE", flush=True)
print("SOURCE_CONNECTION: READ_ONLY", flush=True)
print("BACKUP_API: SQLITE_NATIVE", flush=True)

if mode == "check":
    with closing(sqlite3.connect(
        source_uri, uri=True, timeout=15
    )) as src:

        src.execute("PRAGMA query_only=ON")
        result = inspect_connection(src)

    print("SOURCE_INTEGRITY:", result["integrity"], flush=True)
    print("SOURCE_FOREIGN_KEY_ERRORS:", result["foreign_keys"], flush=True)
    print("SOURCE_TABLE_COUNT:", result["table_count"], flush=True)
    print(
        "BACKUP_FOLDER_EXISTS:",
        backup_dir_input.is_dir(),
        flush=True
    )
    print("BACKUP_FILE_CREATED: False", flush=True)
    print("BACKUP_DIRECTORY_CREATED: False", flush=True)
    print("STATUS: PASS - ONLINE_BACKUP_CHECK_ONLY", flush=True)
    sys.exit(0)

# The following block runs ONLY with -Backup.
# A completed backup gets a unique filename.
# Existing backups are never overwritten.

free_bytes = shutil.disk_usage(archive).free
db_size = source.stat().st_size

if free_bytes < max(db_size * 10, 100 * 1024 * 1024):
    raise RuntimeError("Insufficient free disk space")

if not backup_dir_input.exists():
    backup_dir_input.mkdir(
        parents=False,
        exist_ok=False
    )

if not backup_dir_input.is_dir() or backup_dir_input.is_symlink():
    raise RuntimeError("Unsafe backup destination")

unfinished = list(backup_dir_input.glob("*.partial"))

if unfinished:
    raise RuntimeError(
        "Unfinished backup exists; manual review required"
    )

stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%dT%H%M%SZ"
)

identifier = uuid.uuid4().hex[:12]

filename = (
    f"btwn_auto_{stamp}_{identifier}.sqlite3"
)

final = backup_dir_input / filename
partial = backup_dir_input / (filename + ".partial")

if final.exists() or partial.exists():
    raise RuntimeError("Backup filename conflict")

# Reserve a unique file without overwriting other backups.
with partial.open("xb"):
    pass

print("BACKUP_DESTINATION_PREPARED: True", flush=True)

# SQLite Backup API produces a consistent transactional
# snapshot even if FastAPI continues to use the source.
#
# Both connections are closed before the backup is
# validated or renamed.

with closing(sqlite3.connect(
    source_uri,
    uri=True,
    timeout=15
)) as src:

    src.execute("PRAGMA query_only=ON")

    inspect_connection(src)

    with closing(sqlite3.connect(
        str(partial),
        timeout=15
    )) as dst:

        src.backup(dst, pages=0)
        dst.commit()

# Sync using a writable file handle on Windows.
with partial.open("rb+") as f:
    f.flush()
    os.fsync(f.fileno())

snapshot = inspect_file(partial)

snapshot_hash = sha256_file(partial)

if snapshot["integrity"] != "ok":
    raise RuntimeError("Backup integrity failed")

if snapshot["foreign_keys"] != 0:
    raise RuntimeError("Backup foreign keys failed")

if not partial.is_file() or partial.stat().st_size < 4096:
    raise RuntimeError("Backup file size invalid")

if final.exists():
    raise RuntimeError("Final destination conflict")

# Windows rename does not silently overwrite final.
os.rename(partial, final)

verified = inspect_file(final)
final_hash = sha256_file(final)

if verified != snapshot or final_hash != snapshot_hash:
    raise RuntimeError("Final backup verification failed")

if partial.exists():
    raise RuntimeError("Partial backup still exists")

print("BACKUP_CREATED: True", flush=True)
print("BACKUP_FILE:", final, flush=True)
print("BACKUP_SIZE_BYTES:", final.stat().st_size, flush=True)
print("BACKUP_SHA256:", final_hash, flush=True)
print("BACKUP_INTEGRITY:", verified["integrity"], flush=True)
print(
    "BACKUP_FOREIGN_KEY_ERRORS:",
    verified["foreign_keys"],
    flush=True
)
print(
    "BACKUP_TABLE_COUNT:",
    verified["table_count"],
    flush=True
)
print("BACKUP_VERIFICATION: PASS", flush=True)
print("SQLITE_CONNECTIONS_CLOSED: True", flush=True)
print("SOURCE_WRITE_OPERATIONS_BY_SCRIPT: 0", flush=True)
print("STATUS: PASS - ONLINE_SQLITE_BACKUP", flush=True)
"@

$previousPreference = $ErrorActionPreference
$exitCode = -1

try {
    $ErrorActionPreference = "Continue"

    $pythonCode | & $python -B - `
        $database `
        $backupFolder `
        $mode

    $exitCode = $LASTEXITCODE
}
finally {
    $ErrorActionPreference = $previousPreference
}

if ($exitCode -ne 0) {
    throw "STOP: SQLite backup operation failed. Preserve any partial file."
}

Write-Host "BTWN_BACKUP_SCRIPT_EXIT_CODE: 0"