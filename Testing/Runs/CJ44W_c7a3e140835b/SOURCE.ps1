[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedScriptSHA256)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Write-Host '===== CJ44 WINDOWS COMPATIBILITY PROBE =====' -ForegroundColor Cyan
$Root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$Run = $null
$Report = [ordered]@{status='BLOCKED'; checks=@(); script_sha256=$null; powershell=$PSVersionTable.PSVersion.ToString(); os=[Environment]::OSVersion.VersionString; python_runner_executed='NO'; github_operations='NO'; database_operations='NO'; docker_operations='NO'; release='V1_NO_GO'; error=$null}
function Require([bool]$Condition, [string]$Code) {
    if (-not $Condition) { throw $Code }
}
function Hash([string]$Path) {
    Require (-not [string]::IsNullOrWhiteSpace($Path)) 'EMPTY_HASH_PATH'
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}
function Plain([string]$Path, [bool]$Directory) {
    Require ([IO.Path]::IsPathRooted($Path)) 'RELATIVE_PATH'
    $Item = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
    Require (($Item -is [IO.DirectoryInfo]) -eq $Directory) 'WRONG_PATH_TYPE'
    if (-not $Directory) { Require ($Item -is [IO.FileInfo]) 'NONREGULAR_FILE' }
    while ($null -ne $Item) {
        Require (($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'REPARSE_PATH'
        if ($Item -is [IO.FileInfo]) { $Parent = $Item.Directory } else { $Parent = $Item.Parent }
        if ($null -eq $Parent) { break }
        $Item = Get-Item -LiteralPath $Parent.FullName -Force -ErrorAction Stop
    }
}
function Pass([string]$Name) {
    $Report.checks += $Name
    Write-Host ('PASS: ' + $Name)
}
function Write-New([string]$Path, [byte[]]$Bytes) {
    $File = [IO.File]::Open($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try { $File.Write($Bytes,0,$Bytes.Length); $File.Flush($true) } finally { $File.Dispose() }
}
function Save-Report([string]$Path) {
    Write-New $Path ([Text.Encoding]::UTF8.GetBytes(($Report | ConvertTo-Json -Depth 8) + "`r`n"))
}
function Budget([string]$Path) { Require ($Path.Length -le 240) 'PATH_BUDGET_EXCEEDED' }
function Budget-File([string]$Directory, [int]$Length) {
    $N = $Length - $Directory.Length - 1 - 4
    Require ($N -gt 0 -and $N -le 251) 'PATH_FIXTURE_LENGTH'
    $Path = Join-Path $Directory (('x' * $N) + '.bin')
    Require ($Path.Length -eq $Length) 'PATH_FIXTURE_MISMATCH'
    return $Path
}
try {
    Require ([Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT) 'WINDOWS_REQUIRED'
    Require (-not [string]::IsNullOrWhiteSpace($PSCommandPath)) 'SAVED_FILE_INVOCATION_REQUIRED'
    Plain $PSCommandPath $false
    $Report.script_sha256 = Hash $PSCommandPath
    Require ($Report.script_sha256 -eq $ExpectedScriptSHA256.ToLowerInvariant()) 'SCRIPT_SHA256_MISMATCH'
    Plain $Root $true
    $Runs = Join-Path $Root 'Testing\Runs'
    Plain $Runs $true
    $Proposed = Join-Path $Runs ('CJ44W_' + [Guid]::NewGuid().ToString('N').Substring(0,12))
    Require (-not (Test-Path -LiteralPath $Proposed)) 'RUN_ALREADY_EXISTS'
    Budget (Join-Path $Proposed 'SOURCE.ps1')
    New-Item -Path $Proposed -ItemType Directory -ErrorAction Stop | Out-Null
    $Run = $Proposed
    Plain $Run $true
    $Saved = Join-Path $Run 'SOURCE.ps1'
    [IO.File]::Copy($PSCommandPath,$Saved,$false)
    Plain $Saved $false
    Require ((Hash $Saved) -eq $Report.script_sha256) 'SAVED_SOURCE_MISMATCH'
    Pass 'FILE_MODE_AND_SOURCE_SHA256'
    # Parse the exact saved source with the running PowerShell engine; keep errors visible.
    $Tokens = $null; $ParseErrors = $null
    $Ast = [System.Management.Automation.Language.Parser]::ParseFile($Saved,[ref]$Tokens,[ref]$ParseErrors)
    Require ($null -ne $Ast -and @($ParseErrors).Count -eq 0) 'POWERSHELL_PARSE_FAILED'
    Pass 'NATIVE_POWERSHELL_PARSE'
    $Directory = Join-Path $Run 'nested path with spaces'
    Budget $Directory
    New-Item -Path $Directory -ItemType Directory -ErrorAction Stop | Out-Null
    Plain $Directory $true
    [byte[]]$Payload = 0,1,2,3,127,128,255
    $A = Budget-File $Directory 213
    $B = Budget-File $Directory 240
    foreach ($Path in @($A,$B)) {
        Budget $Path
        Write-New $Path $Payload
        Plain $Path $false
        Require ((Get-Item -LiteralPath $Path).Length -eq $Payload.Length) 'FILE_LENGTH_MISMATCH'
        Require ([Convert]::ToBase64String([IO.File]::ReadAllBytes($Path)) -eq [Convert]::ToBase64String($Payload)) 'FILE_READBACK_MISMATCH'
        Require ((Hash $Path) -eq (Hash $A)) 'FILE_DIGEST_MISMATCH'
        Pass ('ACTUAL_PATH_' + $Path.Length)
    }
    $C = Budget-File $Directory 241
    $Rejected = $false
    try { Budget $C } catch { if ($_.Exception.Message -ne 'PATH_BUDGET_EXCEEDED') { throw }; $Rejected = $true }
    Require ($Rejected -and -not [IO.File]::Exists($C)) 'OVER_BUDGET_NOT_REJECTED'
    Pass 'REJECT_241_BEFORE_WRITE'
    $Before = Hash $A
    $Rejected = $false
    try { Write-New $A ([byte[]](9,9,9)) } catch [IO.IOException] { $Rejected = $true }
    Require ($Rejected -and (Hash $A) -eq $Before) 'EXCLUSIVE_WRITE_FAILED'
    Pass 'NO_OVERWRITE'
    $Copy = Join-Path $Directory 'copy with spaces.bin'
    Budget $Copy
    [IO.File]::Copy($A,$Copy,$false)
    Plain $Copy $false
    Require ((Hash $Copy) -eq $Before -and (Hash $A) -eq $Before) 'COPY_DIGEST_MISMATCH'
    Pass 'COPY_WITH_SPACES_AND_HASH'
    Require ((Hash $PSCommandPath) -eq $Report.script_sha256 -and (Hash $Saved) -eq $Report.script_sha256) 'SOURCE_CHANGED'
    Pass 'SOURCE_UNCHANGED'
    Require ($Report.checks.Count -eq 8) 'CHECK_COUNT'
    $Report.status='PASS_SCOPED_WINDOWS_COMPATIBILITY'
    $ReportPath = Join-Path $Run 'FINAL_REPORT.json'
    Save-Report $ReportPath
    Write-Host ('REPORT_PATH: ' + $ReportPath)
    Write-Host ('REPORT_SHA256: ' + (Hash $ReportPath))
    Write-Host '===== PASS_SCOPED_WINDOWS_COMPATIBILITY 8/8 =====' -ForegroundColor Cyan
    exit 0
} catch {
    $Report.status='BLOCKED'; $Report.error=$_.Exception.Message
    if ($null -ne $Run) {
        try { Save-Report (Join-Path $Run 'FAILURE_REPORT.json') } catch { Write-Host 'FAILURE_REPORT_SAVE_FAILED' }
    }
    Write-Host ('BLOCKED: ' + $Report.error)
    exit 1
}
