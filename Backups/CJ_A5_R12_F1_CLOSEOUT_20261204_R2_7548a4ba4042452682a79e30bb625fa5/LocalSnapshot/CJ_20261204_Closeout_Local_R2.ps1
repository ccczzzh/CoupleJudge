#requires -Version 7.6
<#
CJ 2026-12-04 local closeout R2, remediation candidate only.
Owner-approved R2 preparation; no F2, no GitHub write, no historical access.
Preserved owner-reported failure evidence:
- R1 unsigned load blocked (PowerShell 7.6.10 RemoteSigned; ZoneId=3).
- Cross-version nested quoting ParserError; corrected read-only preflight.
- Relative path check failed from C:\Users\Cui; absolute path corrected.
- R1 source 8905 bytes SHA256 657b359525aa765ae8dd76f4d0b65db90a9a20c82bb10447e2b1e356459190d2.
- Owner reported pre/post Unblock SHA MATCH; R1 started; PRECHECK BLOCKED;
  VERIFIED_FILES=0; PropertyNotFoundException HRESULT=-2146233087; actual exit=1.
- Interactive fragments executed outside script failed with INVALID_MANIFEST_ENTRY,
  NullArray, and null Join-Path input; NOT a reproduction of the R1 runtime failure.
- Static finding: scalar -cnotmatch false overwrites case-insensitive automatic
  $Matches variable used as manifest collection in R1 lines 79-82.
  Exact R1 runtime failing line unrecorded; direct cause not proven by original trace.
- Pending LL reconciliation; no canonical new ID, version or closure asserted.
R2 uses immutable embedded original manifest pin, distinct local variable names,
independent regex API, in-memory regression and precise redacted error position.
The existing seven original files are preserved; this new source is the eighth.
No Windows run or native parser verification by author; user launch preflight required.
Managed point-in-time path checks only; trusted nonconcurrent local directories required.
#>
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$ExpectedSourceSha256)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
function Write-CjHeader([string]$Label) {
    $heading = '===== ' + $Label + ' ====='
    if ($Host.UI.SupportsVirtualTerminal -and -not [Console]::IsOutputRedirected) {
        Write-Host ($PSStyle.Foreground.FromRgb(0,160,210) + $heading + $PSStyle.Reset)
    } else { Write-Host $heading -ForegroundColor Cyan }
}
Write-CjHeader 'CJ 2026-12-04 CLOSEOUT - LOCAL ASSET PRESERVATION R2'
$root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$fixedInput = 'C:\Users\Cui\Downloads\CJ_20261204_CLOSEOUT_LOCAL_DRAFT'
$rows = [System.Collections.Generic.List[object]]::new()
$checks = [System.Collections.Generic.List[object]]::new()
$started = [DateTime]::UtcNow.ToString('o')
$stage = 'ENVIRONMENT'
$currentAsset = 'NONE'
$reportDir = $null
$runId = 'NOT_CREATED'
$reportPath = $null
function Assert-ExistingSafePath([string]$Path, [bool]$Directory) {
    if (-not [regex]::IsMatch($Path, '^[CE]:\\') -or $Path.Substring(2).Contains(':')) { throw 'PATH_DRIVE_OR_NAMESPACE_NOT_ALLOWED' }
    foreach ($rawPart in $Path.Substring(3).Split([char]'\')) {
        if ($rawPart -eq '.' -or $rawPart -eq '..' -or $rawPart.EndsWith('.') -or $rawPart.EndsWith(' ')) { throw 'INVALID_RAW_COMPONENT' }
    }
    $full = [IO.Path]::GetFullPath($Path)
    if (-not [regex]::IsMatch($full, '^[CE]:\\')) { throw 'PATH_DRIVE_NOT_ALLOWED' }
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
        if ($cursor -cne $full -and $item -isnot [IO.DirectoryInfo]) { throw 'ANCESTOR_NOT_DIRECTORY' }
    }
    if (($Directory -and $item -isnot [IO.DirectoryInfo]) -or (-not $Directory -and $item -isnot [IO.FileInfo])) { throw 'OBJECT_TYPE_MISMATCH' }
    return $full
}
function Ensure-EChildDirectory([string]$Parent, [string]$Name) {
    $p = Assert-ExistingSafePath $Parent $true
    if (-not $p.StartsWith($root, [StringComparison]::OrdinalIgnoreCase) -or ($p.Length -gt $root.Length -and $p[$root.Length] -ne '\')) { throw 'OUTSIDE_PROJECT_ROOT' }
    if (-not [regex]::IsMatch($Name, '^[A-Za-z0-9_-]+$')) { throw 'INVALID_DIRECTORY_NAME' }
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

function Get-ManifestEntry($Entries, [string]$AssetName) {
    $selectedEntries = @($Entries | Where-Object { $_.file -ceq $AssetName })
    if ($selectedEntries.Count -ne 1) { throw 'INVALID_MANIFEST_ENTRY_COUNT' }
    $selectedEntry = $selectedEntries[0]
    if ($null -eq $selectedEntry.sha256 -or -not [regex]::IsMatch([string]$selectedEntry.sha256, '\A[0-9a-f]{64}\z')) { throw 'INVALID_MANIFEST_SHA256' }
    if (($selectedEntry.bytes -isnot [long] -and $selectedEntry.bytes -isnot [int]) -or $selectedEntry.bytes -le 0 -or $selectedEntry.bytes -gt 4194304) { throw 'INVALID_MANIFEST_SIZE' }
    return $selectedEntry
}
function Assert-Regression([string]$TestId, [bool]$Passed) {
    $checks.Add([ordered]@{id=$TestId; passed=$Passed})
    if (-not $Passed) { throw ('REGRESSION_' + $TestId + '_FAILED') }
}
function Test-LegacyCollision {
    # Intentional reproduction of the isolated R1 variable collision only.
    $Matches = @([pscustomobject]@{file='fixture'; bytes=10; sha256=('a'*64)})
    $condition = ($Matches.Count -ne 1 -or $Matches[0].sha256 -cnotmatch '^[0-9a-f]{64}$')
    return ((-not $condition) -and ($Matches -is [hashtable]) -and ($Matches[0] -is [string]))
}
function Test-Rejected($Entries, [string]$AssetName, [string]$ExpectedGuard) {
    try { [void](Get-ManifestEntry $Entries $AssetName); return $false }
    catch { return ($_.Exception.Message -ceq $ExpectedGuard) }
}
function Write-NewVerifiedJson([string]$Destination, $Record) {
    $safeParent = Assert-ExistingSafePath ([IO.Path]::GetDirectoryName($Destination)) $true
    $leaf = [IO.Path]::GetFileName($Destination)
    if ($leaf -cnotin @('LOCAL_CLOSEOUT_REPORT.json','LOCAL_CLOSEOUT_FAILURE.json')) { throw 'REPORT_NAME_NOT_ALLOWED' }
    $target = Join-Path $safeParent $leaf
    $encoded = [Text.UTF8Encoding]::new($false).GetBytes(($Record | ConvertTo-Json -Depth 10) + "`n")
    $stream = [IO.FileStream]::new($target,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try { $stream.Write($encoded,0,$encoded.Length); $stream.Flush($true) } finally { $stream.Dispose() }
    [void](Assert-ExistingSafePath $target $false)
    $readback = [IO.File]::ReadAllBytes($target)
    $expectedHash = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($encoded)).ToLowerInvariant()
    if ($readback.Length -ne $encoded.Length -or [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($readback)).ToLowerInvariant() -cne $expectedHash) { throw 'REPORT_READBACK_MISMATCH' }
    return $expectedHash
}
try {
    if (-not $IsWindows -or $PSVersionTable.PSVersion.ToString() -cne '7.6.10') { throw 'WINDOWS_PWSH_7_6_10_REQUIRED' }
    if ((Get-ExecutionPolicy) -ne 'RemoteSigned') { throw 'UNEXPECTED_EXECUTION_POLICY' }
    $policyRows = @(Get-ExecutionPolicy -List)
    foreach ($policyRow in $policyRows) {
        if ($policyRow.Scope -in @('MachinePolicy','UserPolicy') -and $policyRow.ExecutionPolicy -ne 'Undefined') { throw 'GROUP_POLICY_REVIEW_REQUIRED' }
    }
    $stage = 'SOURCE_IDENTITY'
    $inputDir = Assert-ExistingSafePath $fixedInput $true
    if (-not [string]::Equals($PSScriptRoot,$inputDir,[StringComparison]::OrdinalIgnoreCase)) { throw 'UNEXPECTED_SCRIPT_DIRECTORY' }
    $sourceName = 'CJ_20261204_Closeout_Local_R2.ps1'
    $sourcePath = Assert-ExistingSafePath (Join-Path $inputDir $sourceName) $false
    if (-not [string]::Equals($PSCommandPath,$sourcePath,[StringComparison]::OrdinalIgnoreCase)) { throw 'UNEXPECTED_SCRIPT_PATH' }
    if (-not [regex]::IsMatch($ExpectedSourceSha256,'\A[0-9a-fA-F]{64}\z')) { throw 'INVALID_EXTERNAL_SOURCE_PIN' }
    $selfIdentity = Read-Identity $sourcePath
    if ($selfIdentity.sha256 -cne $ExpectedSourceSha256.ToLowerInvariant()) { throw 'SOURCE_PIN_MISMATCH' }
    $sourceStreams = @(Get-Item -LiteralPath $sourcePath -Stream *)
    if (@($sourceStreams | Where-Object { $_.Stream -eq 'Zone.Identifier' }).Count -ne 0) { throw 'SOURCE_DOWNLOAD_MARK_PRESENT' }
    $signature = (Get-AuthenticodeSignature -LiteralPath $sourcePath).Status.ToString()
    if ($signature -ne 'NotSigned') { throw 'UNEXPECTED_SIGNATURE_STATUS' }
    $stage = 'MEMORY_REGRESSION'
    $fixture = [pscustomobject]@{file='fixture';bytes=10;sha256=('a'*64)}
    $fixtureBad = [pscustomobject]@{file='fixture';bytes=10;sha256='bad'}
    $fixtureSize = [pscustomobject]@{file='fixture';bytes=0;sha256=('a'*64)}
    Assert-Regression 'R201_LEGACY_COLLISION' (Test-LegacyCollision)
    $fixtureResult = Get-ManifestEntry @($fixture) 'fixture'
    Assert-Regression 'R202_VALID_ENTRY' ($fixtureResult.bytes -eq 10 -and $fixtureResult.sha256 -ceq ('a'*64))
    Assert-Regression 'R203_MISSING_ENTRY' (Test-Rejected @($fixture) 'absent' 'INVALID_MANIFEST_ENTRY_COUNT')
    Assert-Regression 'R204_DUPLICATE_ENTRY' (Test-Rejected @($fixture,$fixture) 'fixture' 'INVALID_MANIFEST_ENTRY_COUNT')
    Assert-Regression 'R205_INVALID_HASH' (Test-Rejected @($fixtureBad) 'fixture' 'INVALID_MANIFEST_SHA256')
    Assert-Regression 'R206_INVALID_SIZE' (Test-Rejected @($fixtureSize) 'fixture' 'INVALID_MANIFEST_SIZE')
    $stage = 'PRECHECK_PROJECT_ROOT'
    $root = Assert-ExistingSafePath $root $true
    [void](Assert-ExistingSafePath (Join-Path $root '.git') $true)
    $stage = 'PRECHECK_MANIFEST'
    $currentAsset = 'CLOSEOUT_MANIFEST.json'
    $manifestPath = Assert-ExistingSafePath (Join-Path $inputDir $currentAsset) $false
    $manifestPin = [ordered]@{bytes=1080;sha256='f129acdcdf5c1abd6cf01c61332495b6a0a887da909da8e0c9f12d7599bb8376'}
    Assert-Identity (Read-Identity $manifestPath) $manifestPin
    $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $names = @('CJ_A5_R12F1_COMPLETE_A_to_E_REVIEW.zip','BTWN_V1_0_Daily_Handover_2026-12-04_DRAFT.md','GOVERNANCE_UPDATE_PROPOSAL.md','R12_ASSET_PINS.json','CJ_20261204_Closeout_Local_R1.ps1','README_FIRST.md')
    if (@($manifest.files).Count -ne $names.Count) { throw 'MANIFEST_COUNT_MISMATCH' }
    $expected = @{}
    $stage = 'PRECHECK_ORIGINAL_ASSETS'
    foreach ($assetName in $names) {
        $currentAsset = $assetName
        $manifestEntry = Get-ManifestEntry $manifest.files $assetName
        $expected[$assetName] = $manifestEntry
        Assert-Identity (Read-Identity (Join-Path $inputDir $assetName)) $manifestEntry
    }
    if ($expected[$names[0]].sha256 -cne 'fa72b33eb5c130c7ca5d7fddd9df58b2ebdead01f5dc9913c68b162abb725026' -or $expected[$names[0]].bytes -ne 112577) { throw 'REVIEW_PACKAGE_PIN_MISMATCH' }
    Assert-Identity (Read-Identity $manifestPath) $manifestPin
    $expected['CLOSEOUT_MANIFEST.json'] = $manifestPin
    $expected[$sourceName] = $selfIdentity
    $names += @('CLOSEOUT_MANIFEST.json',$sourceName)
    Assert-Identity (Read-Identity $sourcePath) $selfIdentity
    $currentAsset = 'NONE'
    $stage = 'CREATE_UNIQUE_OUTPUTS'
    $runId = 'CJ_A5_R12_F1_CLOSEOUT_20261204_R2_' + [Guid]::NewGuid().ToString('N')
    $dev = Ensure-EChildDirectory $root 'Development'
    $review = Ensure-EChildDirectory $dev 'Review'
    $saved = New-EUniqueDirectory $review $runId
    $backups = Ensure-EChildDirectory $root 'Backups'
    $backup = New-EUniqueDirectory $backups $runId
    $snapshot = New-EUniqueDirectory $backup 'LocalSnapshot'
    $restored = New-EUniqueDirectory $backup 'RestoredFiles'
    $testing = Ensure-EChildDirectory $root 'Testing'
    $reports = Ensure-EChildDirectory $testing 'Reports'
    $reportDir = New-EUniqueDirectory $reports $runId
    $reportPath = Join-Path $reportDir 'LOCAL_CLOSEOUT_REPORT.json'
    $stage = 'LOCAL_COPY_AND_RESTORE'
    foreach ($assetName in $names) {
        $currentAsset = $assetName
        $entry = $expected[$assetName]
        $savedFile = Copy-Exact (Join-Path $inputDir $assetName) $saved $assetName $entry
        $snapFile = Copy-Exact $savedFile $snapshot $assetName $entry
        [void](Copy-Exact $snapFile $restored $assetName $entry)
        Assert-Identity (Read-Identity (Join-Path $inputDir $assetName)) $entry
        $rows.Add([ordered]@{file=$assetName;bytes=[long]$entry.bytes;sha256=[string]$entry.sha256;saved='MATCH';snapshot='MATCH';isolated_restore='MATCH'})
    }
    $stage = 'FINAL_BYTE_RECHECK'
    foreach ($assetName in $names) {
        $currentAsset = $assetName
        foreach ($directory in @($inputDir,$saved,$snapshot,$restored)) {
            Assert-Identity (Read-Identity (Join-Path $directory $assetName)) $expected[$assetName]
        }
    }
    $currentAsset = 'NONE'
    $stage = 'REPORT'
    $report = [ordered]@{
        run_id=$runId; started_utc=$started; finished_utc=[DateTime]::UtcNow.ToString('o');files_verified=$rows.Count;files_expected=$names.Count;files=$rows;memory_regression=$checks
        reviewed_main='cad354471c676a45a0fce31aabee8b3671e2a921';local_git_head='NOT_CHECKED';remote_main='CHAT_READBACK_ONLY_NOT_RECHECKED_LOCAL';source_sha256=$selfIdentity.sha256;source_signature=$signature;execution_policy='RemoteSigned';powershell_version=$PSVersionTable.PSVersion.ToString()
        local_asset_gate='PASS_SCOPED_BYTES_ONLY';snapshot_path=$snapshot;restore_path=$restored;saved_path=$saved
        governance='PENDING';handover='DRAFT_ONLY';github_checkpoint='PENDING';github_restore='NOT_EXECUTED';daily_closeout='INCOMPLETE';release_gate='V1_NO_GO';ll_sync='PENDING';r1_exact_failure_line='UNKNOWN';shutdown_authorization='NOT_ESTABLISHED'
        limitations=@('Same E drive only; not independent disk recovery.','Managed path checks are point-in-time; not a native race-safe security boundary.','No historical assets, filesystem ACL fidelity, database, candidate runtime or GitHub recovery verified.','Memory regression is not a replay of the original R1 Windows run.')
    }
    $reportHash = Write-NewVerifiedJson $reportPath $report
    Write-CjHeader 'FINAL CLOSEOUT REPORT'
    Write-Output "MEMORY_REGRESSION=$($checks.Count)/6 PASS"
    Write-Output "LOCAL_ASSETS=$($rows.Count)/$($names.Count) MATCH"
    Write-Output 'LOCAL_ASSET_GATE=PASS_SCOPED_BYTES_ONLY'
    Write-Output "RUN_ID=$runId"
    Write-Output "REPORT_PATH=$reportPath"
    Write-Output "REPORT_SHA256=$reportHash"
    Write-Output 'GOVERNANCE=PENDING; HANDOVER=DRAFT_ONLY; GITHUB_CHECKPOINT=PENDING; GITHUB_RESTORE=NOT_EXECUTED'
    Write-Output 'DAILY_CLOSEOUT=INCOMPLETE; RELEASE_GATE=V1_NO_GO; SHUTDOWN_AUTHORIZATION=NOT_ESTABLISHED'
    exit 0
} catch {
    $failure = $_
    $line = $failure.InvocationInfo.ScriptLineNumber
    $guard = 'REDACTED'
    if ([regex]::IsMatch($failure.Exception.Message,'\A[A-Z][A-Z0-9_]{2,100}\z')) { $guard = $failure.Exception.Message }
    $failureReportStatus = 'NOT_CREATED_PRECHECK_OR_OUTPUT_FAILURE'
    if ($null -ne $reportDir) {
        try {
            $failurePath = Join-Path $reportDir 'LOCAL_CLOSEOUT_FAILURE.json'
            $failureHash = Write-NewVerifiedJson $failurePath ([ordered]@{run_id=$runId;stage=$stage;asset=$currentAsset;line=$line;type=$failure.Exception.GetType().FullName;hresult=$failure.Exception.HResult;guard=$guard;verified_files=$rows.Count;files=$rows;memory_regression=$checks;local_asset_gate='BLOCKED';daily_closeout='INCOMPLETE';release_gate='V1_NO_GO'})
            $failureReportStatus = 'MATCH ' + $failureHash
        } catch { $failureReportStatus = 'FAILED_NO_RETRY ' + $_.Exception.GetType().FullName }
    }
    Write-CjHeader 'FINAL CLOSEOUT REPORT'
    Write-Output "LOCAL_ASSET_GATE=BLOCKED; FAILED_STAGE=$stage; VERIFIED_FILES=$($rows.Count)"
    Write-Output "RUN_ID=$runId; ASSET=$currentAsset; ERROR_LINE=$line; GUARD=$guard"
    Write-Output "ERROR_TYPE=$($failure.Exception.GetType().FullName); HRESULT=$($failure.Exception.HResult)"
    Write-Output "MEMORY_REGRESSION_RECORDED=$($checks.Count)/6; FAILURE_REPORT=$failureReportStatus"
    Write-Output 'DAILY_CLOSEOUT=INCOMPLETE; RELEASE_GATE=V1_NO_GO; NO_AUTOMATIC_RETRY'
    exit 1
}
