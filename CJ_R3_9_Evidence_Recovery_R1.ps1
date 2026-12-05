[CmdletBinding()]
param(
    [ValidatePattern('^[A-Fa-f0-9]{64}$')]
    [string]$ExpectedSourceSHA256,
    [ValidateRange(1,9223372036854775807)]
    [long]$ExpectedSourceBytes
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Write-Header([string]$Title) {
    Write-Host ('===== ' + $Title + ' =====') -ForegroundColor Cyan
}
function Get-Sha256([string]$Path) {
    if ([string]::IsNullOrWhiteSpace($Path)) { throw 'Empty hash path.' }
    return (Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash.ToLowerInvariant()
}
function Write-NewJson([string]$Path, $Data) {
    $json = $Data | ConvertTo-Json -Depth 8
    $encoding = New-Object System.Text.UTF8Encoding($false)
    $bytes = $encoding.GetBytes($json + [Environment]::NewLine)
    $stream = [System.IO.File]::Open($Path, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
    try { $stream.Write($bytes, 0, $bytes.Length) } finally { $stream.Dispose() }
}

$root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$source = Join-Path $root 'Testing\Scripts\CJ_R3_9_OWNER_ISOLATED_EVIDENCE.zip'
$runs = Join-Path $root 'Testing\Runs'
$runId = 'CJ_R39_REC_' + [DateTime]::UtcNow.ToString('yyyyMMdd_HHmmss') + '_' + [Guid]::NewGuid().ToString('N').Substring(0,8)
$runDir = $null
$stage = 'PRECHECK'
$report = [ordered]@{
    run_id = $runId
    started_utc = [DateTime]::UtcNow.ToString('o')
    status = 'NOT_COMPLETED'
    original_attempt_status = 'BLOCKED_REPORTED_BY_OWNER'
    original_attempt_error = 'PSCommandPath empty at Get-FileHash'
    source_path = $source
    source_bytes = $null
    source_sha256 = $null
    expected_source_bytes = $null
    expected_source_sha256 = $null
    original_expected_size_check = 'NOT_RECHECKED'
    original_expected_sha256_check = 'NOT_RECHECKED'
    recovery_script_path = $null
    recovery_script_sha256 = $null
    preserved_zip_path = $null
    preserved_zip_bytes = $null
    preserved_zip_sha256 = $null
    source_post_copy_sha256 = $null
    copy_integrity = 'NOT_CHECKED'
    previous_artifacts = 'NOT_MODIFIED_OR_AUDITED'
    zip_extraction = 'NOT_PERFORMED'
    runner_execution = 'NOT_PERFORMED'
    app_tests = 'NOT_PERFORMED'
    database_operations = 'NOT_PERFORMED'
    github_operations = 'NOT_PERFORMED'
    release_gate_change = 'NONE'
    error = $null
    finished_utc = $null
}

Write-Header 'CJ R3.9 EVIDENCE RECOVERY R1'
try {
    Write-Header 'PRECHECK'
    # Fail before writing evidence if launched as pasted commands.
    if ([string]::IsNullOrWhiteSpace($PSCommandPath) -or -not (Test-Path -LiteralPath $PSCommandPath -PathType Leaf)) {
        throw 'Save this file as .ps1 and invoke the file; do not paste its contents.'
    }
    $report.recovery_script_path = $PSCommandPath
    $report.recovery_script_sha256 = Get-Sha256 $PSCommandPath
    Write-Host ('SCRIPT_SHA256: ' + $report.recovery_script_sha256)
    if (-not (Test-Path -LiteralPath $root -PathType Container)) { throw 'Project root missing.' }
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw ('Source ZIP missing: ' + $source) }
    $report.source_bytes = (Get-Item -LiteralPath $source).Length
    if ($report.source_bytes -le 0) { throw 'Source ZIP is empty.' }
    $report.source_sha256 = Get-Sha256 $source
    Write-Host ('SOURCE_BYTES: ' + $report.source_bytes)
    Write-Host ('SOURCE_SHA256: ' + $report.source_sha256)
    if ($PSBoundParameters.ContainsKey('ExpectedSourceBytes')) {
        $report.expected_source_bytes = $ExpectedSourceBytes
        if ($report.source_bytes -ne $ExpectedSourceBytes) {
            $report.original_expected_size_check = 'FAIL'; throw 'Source size differs from expected.'
        }
        $report.original_expected_size_check = 'PASS'
    }
    if ($PSBoundParameters.ContainsKey('ExpectedSourceSHA256')) {
        $report.expected_source_sha256 = $ExpectedSourceSHA256.ToLowerInvariant()
        if ($report.source_sha256 -ne $report.expected_source_sha256) {
            $report.original_expected_sha256_check = 'FAIL'; throw 'Source SHA256 differs from expected.'
        }
        $report.original_expected_sha256_check = 'PASS'
    }
    Write-Host ('ORIGINAL_EXPECTED_SIZE_CHECK: ' + $report.original_expected_size_check)
    Write-Host ('ORIGINAL_EXPECTED_SHA256_CHECK: ' + $report.original_expected_sha256_check)

    $stage = 'EVIDENCE PRESERVATION'
    Write-Header $stage
    if (-not (Test-Path -LiteralPath $runs -PathType Container)) {
        New-Item -ItemType Directory -Path $runs | Out-Null
    }
    $candidate = Join-Path $runs $runId
    if (Test-Path -LiteralPath $candidate) { throw 'Run directory already exists.' }
    New-Item -ItemType Directory -Path $candidate | Out-Null
    $runDir = $candidate
    $dest = Join-Path $runDir 'CJ_R3_9_OWNER_ISOLATED_EVIDENCE.zip'
    $report.preserved_zip_path = $dest
    [System.IO.File]::Copy($source, $dest, $false)
    $report.preserved_zip_bytes = (Get-Item -LiteralPath $dest).Length
    $report.preserved_zip_sha256 = Get-Sha256 $dest
    $report.source_post_copy_sha256 = Get-Sha256 $source
    $sourceBytesAfter = (Get-Item -LiteralPath $source).Length
    if ($report.source_bytes -ne $report.preserved_zip_bytes -or
        $report.source_bytes -ne $sourceBytesAfter -or
        $report.source_sha256 -ne $report.preserved_zip_sha256 -or
        $report.source_sha256 -ne $report.source_post_copy_sha256) {
        $report.copy_integrity = 'FAIL'; throw 'Source/copy integrity mismatch. All files retained.'
    }
    $report.copy_integrity = 'PASS'
    Write-Host 'COPY_INTEGRITY: PASS'
    Write-Host ('PRESERVED_ZIP: ' + $dest)
    Write-Host ('PRESERVED_SHA256: ' + $report.preserved_zip_sha256)

    $stage = 'FINAL REPORT'
    Write-Header $stage
    if ((Get-Sha256 $PSCommandPath) -ne $report.recovery_script_sha256) {
        throw 'Recovery script changed during execution.'
    }
    $report.status = 'PASS_SCOPED_COPY_INTEGRITY'
    $report.finished_utc = [DateTime]::UtcNow.ToString('o')
    $reportPath = Join-Path $runDir 'FINAL_REPORT.json'
    Write-NewJson $reportPath $report
    $reportHash = Get-Sha256 $reportPath
    Write-Host ('REPORT_PATH: ' + $reportPath)
    Write-Host ('REPORT_SHA256: ' + $reportHash)
    Write-Host 'ORIGINAL_ATTEMPT: BLOCKED_RECORD_RETAINED_IF_PRESENT'
    Write-Host 'RUNNER_EXECUTED: NO'
    Write-Host 'GITHUB_OPERATIONS: NO'
    Write-Host 'RELEASE_GATE_CHANGE: NONE'
    Write-Header 'PASS_SCOPED_COPY_INTEGRITY'
    exit 0
} catch {
    $report.status = 'BLOCKED'
    $report.error = $_.Exception.Message
    $report['failed_stage'] = $stage
    $report.finished_utc = [DateTime]::UtcNow.ToString('o')
    Write-Header 'BLOCKED'
    Write-Host ('FAILED_STAGE: ' + $stage)
    Write-Host ('ERROR: ' + $report.error)
    if ($null -ne $runDir) {
        try {
            $failurePath = Join-Path $runDir 'FAILURE_REPORT.json'
            Write-NewJson $failurePath $report
            Write-Host ('FAILURE_REPORT: ' + $failurePath)
        } catch { Write-Host ('FAILURE_REPORT_ERROR: ' + $_.Exception.Message) }
    }
    exit 1
}
