#requires -Version 7.6
# Local-only candidate. Review before execution. No Git, Docker, candidate execution or historical access.
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Write-Host '===== CJ 2026-12-04 CLOSEOUT - LOCAL ASSET PRESERVATION R1 =====' -ForegroundColor Cyan
$root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$reportPath = $null
$rows = [System.Collections.Generic.List[object]]::new()
$started = [DateTime]::UtcNow.ToString('o')
$stage = 'PRECHECK'

function Assert-ExistingSafePath([string]$Path, [bool]$Directory) {
    if ($Path -notmatch '^[CE]:\\' -or $Path.Substring(2).Contains(':')) { throw 'PATH_DRIVE_OR_NAMESPACE_NOT_ALLOWED' }
    $full = [IO.Path]::GetFullPath($Path)
    if ($full -notmatch '^[CE]:\\') { throw 'PATH_DRIVE_NOT_ALLOWED' }
    $drive = [IO.Path]::GetPathRoot($full)
    $parts = $full.Substring($drive.Length).Split([char]'\', [StringSplitOptions]::RemoveEmptyEntries)
    $cursor = $drive
    $item = Get-Item -LiteralPath $cursor -Force
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'REPARSE_POINT_BLOCKED' }
    foreach ($part in $parts) {
        if ($part -eq '.' -or $part -eq '..') { throw 'INVALID_COMPONENT' }
        $cursor = Join-Path $cursor $part
        $item = Get-Item -LiteralPath $cursor -Force
        if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'REPARSE_POINT_BLOCKED' }
    }
    if ([bool]$item.PSIsContainer -ne $Directory) { throw 'OBJECT_TYPE_MISMATCH' }
    return $full
}
function Ensure-EChildDirectory([string]$Parent, [string]$Name) {
    $p = Assert-ExistingSafePath $Parent $true
    if (-not $p.StartsWith($root, [StringComparison]::OrdinalIgnoreCase) -or ($p.Length -gt $root.Length -and $p[$root.Length] -ne '\')) { throw 'OUTSIDE_PROJECT_ROOT' }
    if ($Name -notmatch '^[A-Za-z0-9_-]+$') { throw 'INVALID_DIRECTORY_NAME' }
    $dest = Join-Path $p $Name
    if (-not (Test-Path -LiteralPath $dest)) { [void][IO.Directory]::CreateDirectory($dest) }
    return (Assert-ExistingSafePath $dest $true)
}
function New-EUniqueDirectory([string]$Parent, [string]$Name) {
    $p = Assert-ExistingSafePath $Parent $true
    $dest = Join-Path $p $Name
    if (Test-Path -LiteralPath $dest) { throw 'DESTINATION_EXISTS_NO_OVERWRITE' }
    return (Ensure-EChildDirectory $p $Name)
}
function Read-Identity([string]$Path) {
    $p = Assert-ExistingSafePath $Path $false
    $item = Get-Item -LiteralPath $p -Force
    if ($item.Length -gt 4194304) { throw 'FILE_TOO_LARGE' }
    $hash = (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()
    return [ordered]@{ bytes = [long]$item.Length; sha256 = $hash }
}
function Assert-Identity($Actual, $Expected) {
    if ($Actual.bytes -ne [long]$Expected.bytes -or $Actual.sha256 -cne [string]$Expected.sha256) { throw 'IDENTITY_MISMATCH' }
}
function Copy-Exact([string]$Source, [string]$DestinationDirectory, [string]$Name, $Expected) {
    $src = Assert-ExistingSafePath $Source $false
    $dir = Assert-ExistingSafePath $DestinationDirectory $true
    Assert-Identity (Read-Identity $src) $Expected
    $dest = Join-Path $dir $Name
    if (Test-Path -LiteralPath $dest) { throw 'DESTINATION_EXISTS_NO_OVERWRITE' }
    [IO.File]::Copy($src, $dest, $false)
    Assert-Identity (Read-Identity $dest) $Expected
    Assert-Identity (Read-Identity $src) $Expected
    return $dest
}
try {
    if (-not $IsWindows) { throw 'WINDOWS_REQUIRED' }
    $root = Assert-ExistingSafePath $root $true
    [void](Assert-ExistingSafePath (Join-Path $root '.git') $true)
    $inputDir = Assert-ExistingSafePath $PSScriptRoot $true
    $manifestPath = Assert-ExistingSafePath (Join-Path $inputDir 'CLOSEOUT_MANIFEST.json') $false
    if ((Get-Item -LiteralPath $manifestPath).Length -gt 65536) { throw 'MANIFEST_TOO_LARGE' }
    $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $names = @('CJ_A5_R12F1_COMPLETE_A_to_E_REVIEW.zip','BTWN_V1_0_Daily_Handover_2026-12-04_DRAFT.md','GOVERNANCE_UPDATE_PROPOSAL.md','R12_ASSET_PINS.json','CJ_20261204_Closeout_Local_R1.ps1','README_FIRST.md')
    if (@($manifest.files).Count -ne $names.Count) { throw 'MANIFEST_COUNT_MISMATCH' }
    $expected = @{}
    foreach ($name in $names) {
        $matches = @($manifest.files | Where-Object { $_.file -ceq $name })
        if ($matches.Count -ne 1 -or $matches[0].sha256 -cnotmatch '^[0-9a-f]{64}$') { throw 'INVALID_MANIFEST_ENTRY' }
        $expected[$name] = $matches[0]
        Assert-Identity (Read-Identity (Join-Path $inputDir $name)) $matches[0]
    }
    if ($expected[$names[0]].sha256 -cne 'fa72b33eb5c130c7ca5d7fddd9df58b2ebdead01f5dc9913c68b162abb725026' -or $expected[$names[0]].bytes -ne 112577) { throw 'REVIEW_PACKAGE_PIN_MISMATCH' }
    $expected['CLOSEOUT_MANIFEST.json'] = Read-Identity $manifestPath
    $names += 'CLOSEOUT_MANIFEST.json'

    $stage = 'CREATE_UNIQUE_OUTPUTS'
    $id = 'CJ_A5_R12_F1_CLOSEOUT_20261204_' + [Guid]::NewGuid().ToString('N')
    $dev = Ensure-EChildDirectory $root 'Development'
    $review = Ensure-EChildDirectory $dev 'Review'
    $saved = New-EUniqueDirectory $review $id
    $backups = Ensure-EChildDirectory $root 'Backups'
    $backup = New-EUniqueDirectory $backups $id
    $snapshot = New-EUniqueDirectory $backup 'LocalSnapshot'
    $restored = New-EUniqueDirectory $backup 'RestoredFiles'
    $testing = Ensure-EChildDirectory $root 'Testing'
    $reports = Ensure-EChildDirectory $testing 'Reports'
    $reportDir = New-EUniqueDirectory $reports $id
    $reportPath = Join-Path $reportDir 'LOCAL_CLOSEOUT_REPORT.json'

    $stage = 'LOCAL_COPY_AND_RESTORE'
    foreach ($name in $names) {
        $entry = $expected[$name]
        $savedFile = Copy-Exact (Join-Path $inputDir $name) $saved $name $entry
        $snapFile = Copy-Exact $savedFile $snapshot $name $entry
        [void](Copy-Exact $snapFile $restored $name $entry)
        Assert-Identity (Read-Identity (Join-Path $inputDir $name)) $entry
        $rows.Add([ordered]@{ file=$name; bytes=[long]$entry.bytes; sha256=[string]$entry.sha256; saved='MATCH'; snapshot='MATCH'; isolated_restore='MATCH' })
    }
    $stage = 'REPORT'
    $report = [ordered]@{
        run_id=$id; started_utc=$started; finished_utc=[DateTime]::UtcNow.ToString('o'); files_verified=$rows.Count; files_expected=$names.Count; files=$rows
        reviewed_main='cad354471c676a45a0fce31aabee8b3671e2a921'; local_git_head='NOT_CHECKED'; remote_main='CHAT_READBACK_ONLY_NOT_RECHECKED_LOCAL'
        local_asset_gate='PASS_SCOPED_BYTES_ONLY'; snapshot_path=$snapshot; restore_path=$restored; saved_path=$saved
        governance='PENDING'; handover='DRAFT_ONLY'; github_checkpoint='PENDING'; github_restore='NOT_EXECUTED'; daily_closeout='INCOMPLETE'; release_gate='V1_NO_GO'
        limitations=@('Same E drive only; not independent disk recovery.', 'Managed path checks are point-in-time; not a native race-safe security boundary.', 'No historical assets, filesystem ACL fidelity, database, candidate runtime or GitHub recovery verified.')
    }
    $json = $report | ConvertTo-Json -Depth 8
    $bytes = [Text.UTF8Encoding]::new($false).GetBytes($json + "`n")
    $stream = [IO.FileStream]::new($reportPath, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    try { $stream.Write($bytes,0,$bytes.Length); $stream.Flush($true) } finally { $stream.Dispose() }
    [void](Assert-ExistingSafePath $reportPath $false)
    $read = [IO.File]::ReadAllBytes($reportPath)
    if ([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($read)) -cne [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes))) { throw 'REPORT_READBACK_MISMATCH' }
    Write-Host '===== FINAL CLOSEOUT REPORT =====' -ForegroundColor Cyan
    Write-Output "LOCAL_ASSETS=$($rows.Count)/$($names.Count) MATCH"
    Write-Output 'LOCAL_ASSET_GATE=PASS_SCOPED_BYTES_ONLY'
    Write-Output "REPORT_PATH=$reportPath"
    Write-Output "REPORT_SHA256=$((Get-FileHash -LiteralPath $reportPath -Algorithm SHA256).Hash.ToLowerInvariant())"
    Write-Output 'GOVERNANCE=PENDING; HANDOVER=DRAFT_ONLY; GITHUB_CHECKPOINT=PENDING; GITHUB_RESTORE=NOT_EXECUTED'
    Write-Output 'DAILY_CLOSEOUT=INCOMPLETE; RELEASE_GATE=V1_NO_GO; SHUTDOWN_AUTHORIZATION=NOT_ESTABLISHED'
    exit 0
} catch {
    Write-Host '===== FINAL CLOSEOUT REPORT =====' -ForegroundColor Cyan
    Write-Output "LOCAL_ASSET_GATE=BLOCKED; FAILED_STAGE=$stage; VERIFIED_FILES=$($rows.Count)"
    Write-Output "ERROR_TYPE=$($_.Exception.GetType().FullName); HRESULT=$($_.Exception.HResult)"
    if ($_.Exception.Message -cmatch '^[A-Z][A-Z0-9_]{2,80}$') { Write-Output "GUARD_CODE=$($_.Exception.Message)" }
    Write-Output 'DAILY_CLOSEOUT=INCOMPLETE; RELEASE_GATE=V1_NO_GO; NO_AUTOMATIC_RETRY'
    # Retain all existing partial files; do not delete, overwrite or retry.
    exit 1
}
