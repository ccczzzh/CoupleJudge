param(
    [switch]$CheckOnly
)

# P1C-1 ORIGINAL ENTRYPOINT: deny before config, DB, filesystem, or Uvicorn.
# No bypass exists until independent OS-maintenance authorization is approved.
$ErrorActionPreference = "Stop"
throw "BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR: persistent_startup"

$project = [System.IO.Path]::GetFullPath(
    (Join-Path $PSScriptRoot "..")
)

$backend = Join-Path $project "backend"
$python = Join-Path $project ".venv\Scripts\python.exe"
$envFile = Join-Path $backend ".env"
$frontendConfig = Join-Path $project "frontend\project.config.json"

$database = "E:\Code\Unity Hub\Code\CoupleJudge_local_archive\database_active\btwn_e2e.sqlite3"

$hostAddress = "127.0.0.1"
$port = 18067

Write-Host "===== BTWN PERSISTENT FASTAPI LAUNCHER ====="

foreach ($file in @(
    $python,
    $envFile,
    $frontendConfig,
    $database
)) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        throw "STOP: Required startup file missing."
    }
}

# Do not allow Windows directory redirection or a replaced DB link.
$dbItem = Get-Item -LiteralPath $database

if (
    ($dbItem.Attributes -band
        [System.IO.FileAttributes]::ReparsePoint) -ne 0
) {
    throw "STOP: Database is a reparse point."
}

if ($dbItem.Length -lt 4096) {
    throw "STOP: Database file is unexpectedly small."
}

# Read only the two required WeChat credentials.
# Deliberately ignore DATABASE_URL from .env.

$credentialKeys = @(
    "COUPLEJUDGE_WECHAT_APP_ID",
    "COUPLEJUDGE_WECHAT_APP_SECRET"
)

$config = @{}

$lines = [System.IO.File]::ReadAllLines(
    $envFile,
    [System.Text.Encoding]::UTF8
)

foreach ($rawLine in $lines) {
    $line = $rawLine.TrimStart([char]0xFEFF).Trim()

    if (
        [string]::IsNullOrWhiteSpace($line) -or
        $line.StartsWith("#")
    ) {
        continue
    }

    $separator = $line.IndexOf("=")

    if ($separator -lt 1) {
        continue
    }

    $key = $line.Substring(0, $separator).Trim()

    if ($credentialKeys -contains $key) {
        if ($config.ContainsKey($key)) {
            throw "STOP: Duplicate credential configuration."
        }

        $config[$key] = $line.Substring(
            $separator + 1
        ).Trim()
    }
}

foreach ($key in $credentialKeys) {
    if (
        -not $config.ContainsKey($key) -or
        [string]::IsNullOrWhiteSpace($config[$key])
    ) {
        throw "STOP: Required WeChat credential missing."
    }

    if ($config[$key].ToUpperInvariant().Contains(
        "REPLACE_WITH"
    )) {
        throw "STOP: Placeholder credential detected."
    }
}

$projectConfig = Get-Content `
    -LiteralPath $frontendConfig `
    -Raw `
    -Encoding UTF8 |
    ConvertFrom-Json

if (
    [string]$projectConfig.appid -ne
    [string]$config["COUPLEJUDGE_WECHAT_APP_ID"]
) {
    throw "STOP: WeChat AppID mismatch."
}

# Inspect SQLite without writing data or creating sidecar files.

$probe = @(
    'import sqlite3, sys'
    'from contextlib import closing'
    'from pathlib import Path'
    'p = Path(sys.argv[1]).resolve(strict=True)'
    'uri = p.as_uri() + "?mode=ro&immutable=1"'
    'with closing(sqlite3.connect(uri, uri=True, timeout=10)) as db:'
    '    db.execute("PRAGMA query_only=ON")'
    '    integrity = db.execute("PRAGMA integrity_check").fetchone()[0]'
    '    fk = len(db.execute("PRAGMA foreign_key_check").fetchall())'
    '    tables = db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type=?", ("table",)).fetchone()[0]'
    '    decisions = db.execute("SELECT COUNT(*) FROM decisions").fetchone()[0]'
    '    if integrity != "ok" or fk != 0 or tables != 11 or decisions < 3:'
    '        raise RuntimeError("Persistent SQLite baseline validation failed")'
    'print("PERSISTENT_SQLITE_READ_ONLY_CHECK: PASS")'
) -join "`n"

$previousPreference = $ErrorActionPreference

try {
    # Native Python errors must be handled by exit code.
    # Avoid treating normal native stderr output as an exception.
    $ErrorActionPreference = "Continue"

    $probe | & $python -B - $database

    $probeExit = $LASTEXITCODE
}
finally {
    $ErrorActionPreference = $previousPreference
}

if ($probeExit -ne 0) {
    throw "STOP: Persistent SQLite validation failed."
}

Write-Host "PERSISTENT_DATABASE: VERIFIED"
Write-Host "WECHAT_CONFIGURATION: VERIFIED"
Write-Host "DATABASE_URL_FROM_ENV_FILE: IGNORED"
Write-Host "DATABASE_PATH: E_DRIVE"

$listeners = @(
    Get-NetTCPConnection `
        -LocalPort $port `
        -State Listen `
        -ErrorAction SilentlyContinue
)

if ($CheckOnly) {
    Write-Host "MODE: CHECK_ONLY"
    Write-Host "PORT_18067_IN_USE: $($listeners.Count -gt 0)"
    Write-Host "FASTAPI_STARTED: False"
    Write-Host "DATABASE_WRITE_OPERATIONS: 0"
    Write-Host "STATUS: PASS - BTWN LAUNCHER CHECK_ONLY"
    return
}

if ($listeners.Count -ne 0) {
    throw "STOP: Port 18067 already occupied. No second server started."
}

# The database URL is constructed from the fixed validated path.
# It is not loaded from .env.

$databaseUrl = "sqlite+pysqlite:///" + $database.Replace("\", "/")

$originalEnvironment = @{}

$environmentKeys = @(
    "COUPLEJUDGE_DATABASE_URL",
    "COUPLEJUDGE_WECHAT_APP_ID",
    "COUPLEJUDGE_WECHAT_APP_SECRET"
)

foreach ($key in $environmentKeys) {
    $originalEnvironment[$key] = (
        [Environment]::GetEnvironmentVariable($key, "Process")
    )
}

$exitCode = -1

try {
    [Environment]::SetEnvironmentVariable(
        "COUPLEJUDGE_DATABASE_URL",
        $databaseUrl,
        "Process"
    )

    [Environment]::SetEnvironmentVariable(
        "COUPLEJUDGE_WECHAT_APP_ID",
        $config["COUPLEJUDGE_WECHAT_APP_ID"],
        "Process"
    )

    [Environment]::SetEnvironmentVariable(
        "COUPLEJUDGE_WECHAT_APP_SECRET",
        $config["COUPLEJUDGE_WECHAT_APP_SECRET"],
        "Process"
    )

    Write-Host ""
    Write-Host "===== START FASTAPI ====="
    Write-Host "HOST: 127.0.0.1"
    Write-Host "PORT: 18067"
    Write-Host "RELOAD: False"
    Write-Host "DATABASE_PATH: E_DRIVE"
    Write-Host "SECRET_VALUES_PRINTED: False"
    Write-Host "KEEP_THIS_WINDOW_OPEN: True"

    Push-Location $backend

    try {
        $previousPreference = $ErrorActionPreference

        try {
            $ErrorActionPreference = "Continue"

            & $python -B -m uvicorn app.main:app `
                --host $hostAddress `
                --port $port `
                --workers 1 `
                --no-access-log `
                --log-level info

            $exitCode = $LASTEXITCODE
        }
        finally {
            $ErrorActionPreference = $previousPreference
        }
    }
    finally {
        Pop-Location
    }
}
finally {
    # Restore the original shell environment when Uvicorn exits.
    foreach ($key in $environmentKeys) {
        [Environment]::SetEnvironmentVariable(
            $key,
            $originalEnvironment[$key],
            "Process"
        )
    }
}

Write-Host "FASTAPI_EXIT_CODE: $exitCode"

if ($exitCode -ne 0) {
    throw "FastAPI stopped with a nonzero exit code."
}

Write-Host "STATUS: FASTAPI_STOPPED_NORMALLY"