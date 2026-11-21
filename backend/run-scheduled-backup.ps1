param(
    [switch]$CheckOnly,
    [switch]$Run
)

# P1C-1 ORIGINAL ENTRYPOINT: deny before config, DB, filesystem, or Uvicorn.
# No bypass exists until independent OS-maintenance authorization is approved.
$ErrorActionPreference = "Stop"
throw "BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR: scheduled_backup"

if ($CheckOnly.IsPresent -eq $Run.IsPresent) {
    throw "Specify exactly one mode: -CheckOnly or -Run."
}

$project = [System.IO.Path]::GetFullPath(
    (Join-Path $PSScriptRoot "..")
)

$expectedProject = "E:\Code\Unity Hub\Code\CoupleJudge"

if ($project.TrimEnd("\") -ne $expectedProject) {
    throw "STOP: Unexpected project directory."
}

$archive = "E:\Code\Unity Hub\Code\CoupleJudge_local_archive"

$backupScript = Join-Path $PSScriptRoot "backup-local-persistent.ps1"

$python = Join-Path $project ".venv\Scripts\python.exe"

$backupFolder = Join-Path $archive "database_scheduled_backups"

$logFolder = Join-Path $archive "database_backup_logs"

$lockFile = Join-Path $logFolder ".btwn-sqlite-backup.lock"

$expectedBackupHash = (
    "1e6f23c7e5a3f35847c372a34811a2d" +
    "15d0dd081eaf734418cc53af121809947"
)

function Assert-NotReparsePoint {
    param(
        [string]$Path
    )

    $item = Get-Item -LiteralPath $Path -ErrorAction Stop

    if (
        ($item.Attributes -band
            [System.IO.FileAttributes]::ReparsePoint) -ne 0
    ) {
        throw "STOP: Reparse point is not allowed: $Path"
    }
}

Write-Host "===== BTWN SCHEDULED SQLITE BACKUP RUNNER ====="

# Validate files and directories before any backup operation.

if (-not (Test-Path -LiteralPath $archive -PathType Container)) {
    throw "STOP: Local archive missing."
}

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "STOP: Project Python executable missing."
}

if (-not (Test-Path -LiteralPath $backupScript -PathType Leaf)) {
    throw "STOP: Online backup script missing."
}

if (-not (Test-Path -LiteralPath $backupFolder -PathType Container)) {
    throw "STOP: Backup directory missing."
}

foreach ($path in @(
    $archive,
    $python,
    $backupScript,
    $backupFolder
)) {
    Assert-NotReparsePoint -Path $path
}

$actualHash = (
    Get-FileHash -LiteralPath $backupScript -Algorithm SHA256
).Hash.ToLowerInvariant()

if ($actualHash -ne $expectedBackupHash) {
    throw "STOP: Online backup script has changed."
}

if (Test-Path -LiteralPath $logFolder) {
    if (-not (Test-Path -LiteralPath $logFolder -PathType Container)) {
        throw "STOP: Log destination is not a directory."
    }

    Assert-NotReparsePoint -Path $logFolder
}

if (Test-Path -LiteralPath $lockFile) {
    Assert-NotReparsePoint -Path $lockFile
}

Write-Host "BACKUP_SCRIPT_SHA256: VERIFIED"
Write-Host "BACKUP_DESTINATION: VERIFIED"
Write-Host "LOG_DESTINATION: VERIFIED"

if ($CheckOnly) {

    Write-Host "MODE: CHECK_ONLY"

    $partials = @(
        Get-ChildItem -LiteralPath $backupFolder `
            -Filter "*.partial" -File
    )

    if ($partials.Count -ne 0) {
        throw "STOP: Unfinished backup requires manual inspection."
    }

    # Call the already validated read-only backup check.

    & $backupScript -CheckOnly

    if (-not $?) {
        throw "STOP: Backup script CheckOnly failed."
    }

    Write-Host "BACKUP_ENGINE_CHECK: PASS"
    Write-Host "PARTIAL_BACKUP_COUNT: 0"
    Write-Host "NEW_BACKUP_CREATED: False"
    Write-Host "NEW_LOG_CREATED: False"
    Write-Host "LOCK_FILE_CREATED: False"
    Write-Host "SCHEDULED_TASK_CREATED: False"
    Write-Host "STATUS: PASS - SCHEDULED_BACKUP_RUNNER_CHECK_ONLY"

    return
}

# Everything below executes ONLY with -Run.
# A scheduled invocation uses the same tested backup engine.

Write-Host "MODE: RUN"

if (-not (Test-Path -LiteralPath $logFolder)) {
    $null = [System.IO.Directory]::CreateDirectory($logFolder)
}

Assert-NotReparsePoint -Path $logFolder

$stamp = [DateTime]::UtcNow.ToString("yyyyMMddTHHmmssZ")
$unique = [Guid]::NewGuid().ToString("N").Substring(0, 12)

$logFile = Join-Path $logFolder (
    "btwn_backup_run_" + $stamp + "_" + $unique + ".log"
)

# Create a unique log file without overwriting any existing log.

$logStream = [System.IO.FileStream]::new(
    $logFile,
    [System.IO.FileMode]::CreateNew,
    [System.IO.FileAccess]::Write,
    [System.IO.FileShare]::Read
)

$logStream.Dispose()

$lockHandle = $null

try {

    Add-Content -LiteralPath $logFile -Encoding UTF8 -Value (
        "RUN_START_UTC: " + [DateTime]::UtcNow.ToString("o")
    )

    # FileShare.None provides a cross-process Windows lock.
    # The lock is released by Windows if the process exits.

    $lockHandle = [System.IO.FileStream]::new(
        $lockFile,
        [System.IO.FileMode]::OpenOrCreate,
        [System.IO.FileAccess]::ReadWrite,
        [System.IO.FileShare]::None
    )

    Add-Content -LiteralPath $logFile -Encoding UTF8 `
        -Value "EXCLUSIVE_LOCK: ACQUIRED"

    $partials = @(
        Get-ChildItem -LiteralPath $backupFolder `
            -Filter "*.partial" -File
    )

    if ($partials.Count -ne 0) {
        throw "Unfinished SQLite backup requires manual inspection."
    }

    $before = @(
        Get-ChildItem -LiteralPath $backupFolder `
            -Filter "btwn_auto_*.sqlite3" -File |
            ForEach-Object { $_.FullName }
    )

    Add-Content -LiteralPath $logFile -Encoding UTF8 `
        -Value ("BACKUP_COUNT_BEFORE: " + $before.Count)

    # Capture all PowerShell streams in this run's log.
    # Any backup failure must propagate as a nonzero task result.

    $previousPreference = $ErrorActionPreference

    try {
        $ErrorActionPreference = "Continue"

        & $backupScript -Backup *>&1 | Out-File -LiteralPath $logFile -Append -Encoding UTF8 -Width 4096

        $backupCallSucceeded = $?
    }
    finally {
        $ErrorActionPreference = $previousPreference
    }

    if (-not $backupCallSucceeded) {
        throw "Online SQLite backup script reported failure."
    }

    $logText = [System.IO.File]::ReadAllText($logFile)

    if (
        -not $logText.Contains(
            "STATUS: PASS - ONLINE_SQLITE_BACKUP"
        ) -or
        -not $logText.Contains(
            "BACKUP_VERIFICATION: PASS"
        ) -or
        -not $logText.Contains(
            "BTWN_BACKUP_SCRIPT_EXIT_CODE: 0"
        )
    ) {
        throw "Required successful backup markers are missing."
    }

    $after = @(
        Get-ChildItem -LiteralPath $backupFolder `
            -Filter "btwn_auto_*.sqlite3" -File
    )

    $newFiles = @(
        $after | Where-Object {
            $before -notcontains $_.FullName
        }
    )

    if ($newFiles.Count -ne 1) {
        throw "Expected exactly one new backup file."
    }

    $newBackup = $newFiles[0]

    if (
        $newBackup.Name -notmatch
        '^btwn_auto_\d{8}T\d{6}Z_[0-9a-f]{12}\.sqlite3$'
    ) {
        throw "New backup filename does not match expected format."
    }

    if ($newBackup.Length -lt 4096) {
        throw "New backup unexpectedly small."
    }

    $afterPartials = @(
        Get-ChildItem -LiteralPath $backupFolder `
            -Filter "*.partial" -File
    )

    if ($afterPartials.Count -ne 0) {
        throw "Unfinished backup file exists."
    }

    $newHash = (
        Get-FileHash -LiteralPath $newBackup.FullName `
            -Algorithm SHA256
    ).Hash.ToLowerInvariant()

    if (
        -not $logText.Contains(
            "BACKUP_SHA256: " + $newHash
        ) -or
        -not $logText.Contains(
            "BACKUP_FILE: " + $newBackup.FullName
        )
    ) {
        throw "Backup filename or SHA256 differs from execution log."
    }

    Add-Content -LiteralPath $logFile -Encoding UTF8 -Value @(
        ("NEW_BACKUP_FILE: " + $newBackup.FullName),
        ("NEW_BACKUP_SHA256: " + $newHash),
        ("RUN_END_UTC: " + [DateTime]::UtcNow.ToString("o")),
        "RUN_STATUS: SUCCESS"
    )

    Write-Host "EXCLUSIVE_LOCK: ACQUIRED"
    Write-Host "NEW_BACKUP_CREATED: True"
    Write-Host "BACKUP_VERIFICATION: PASS"
    Write-Host "NEW_BACKUP_SHA256: $newHash"
    Write-Host "BACKUP_LOG_FILE: $logFile"
    Write-Host "RUN_STATUS: SUCCESS"
    Write-Host "STATUS: PASS - SCHEDULED_BACKUP_RUNNER"

}
catch {

    $message = [string]$_.Exception.Message

    try {
        Add-Content -LiteralPath $logFile -Encoding UTF8 -Value @(
            ("FAILURE_UTC: " + [DateTime]::UtcNow.ToString("o")),
            ("FAILURE_REASON: " + $message),
            "RUN_STATUS: FAILED"
        )
    }
    catch {
        # Retain the original failure, even if logging also fails.
    }

    throw (
        "Scheduled backup failed. Inspect log: " +
        $logFile + ". Reason: " + $message
    )

}
finally {

    if ($null -ne $lockHandle) {
        $lockHandle.Dispose()
    }

}