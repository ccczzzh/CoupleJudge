#Requires -Version 7.6.10

# R3.1: owner-approved read-only Windows preflight; PR64 merged.
# CJ-LL-067: suppress task result output; verify scalar return and failure propagation.
# Never authorizes integration, package installation, production or release.
param(
    [Parameter(Mandatory)]
    [ValidatePattern('^[0-9a-fA-F]{64}$')]
    [string]$ExpectedSourceSha256,
    [switch]$Preflight
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Write-Host "$([char]27)[1;38;2;0;160;210m===== B5.3 WINDOWS PREFLIGHT R3.1 =====$([char]27)[0m"

$ProjectRoot = 'E:\Code\Unity Hub\Code\CoupleJudge'
$GitExe = 'D:\Program Files\Git\cmd\git.exe'
$ExpectedPS = '7.6.10'
$ExpectedGit = 'git version 2.55.0.windows.4'
# Owner-adopted scoped references: Registry1.89, PR64. Actual recheck required.
$ExpectedGitSha256 = 'c470d205517c7a53ceca321df16a6e4549fcd52b576ab4d09536d36f26fda5a9'
$ExpectedPwshSha256 = 'e94166ed9f376559c1359bafb08bc49e463a494c330f67644ec1d9f1ffeb5ee5'
$TechnicalBase = 'f6ff398ae7d953fe2917eb1057907285df4fb15a'
$GovernanceMain = 'e0b960d8a6da8c7394a64320bab2e5bdfcc33ab1'
$RegistryBlob = '32b5ac9c2f22de9ea6bc5705368cc2084e2a92af'
$TechnicalRegistryBlob = '7ffed106305a012d6a84a9cc41e51f2da01ba06b'
$R3Sha256 = 'a288d91efab9b9b254883e14495a5eb8393b553fa373474c369414ffef4d7323'
$ExpectedOrigin = 'https://github.com/ccczzzh/CoupleJudge'
$R2Sha256 = 'b42f7dc14c21146deab8cb4a30e96df71eb43295060ef50835f2ec08d1372a0d'
$Stage = 'INITIAL'
$Result = 'BLOCKED'
$RunDir = $null
$SourceHash = $null
$SourceBytes = $null
$GitHash = $null
$PwshHash = $null
$GitCalls = [System.Collections.Generic.List[object]]::new()
$Checks = [ordered]@{}
$Failure = $null
$ExitCode = 1
$ReportHash = $null
$ReportPath = $null
$ReportFailure = $null
$BaselineGate = 'BLOCKED'
$Retest = 'NOT_EXECUTED'

function Assert-ExactPath {
    param([Parameter(Mandatory)][string]$Path)
    $current = [System.IO.Path]::GetFullPath($Path)
    while ($current) {
        $item = Get-Item -LiteralPath $current -Force
        if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            throw 'UNEXPECTED_REPARSE_POINT'
        }
        $current = [System.IO.Path]::GetDirectoryName($current)
    }
}

function Invoke-CheckedGit {
    param([Parameter(Mandatory)][string[]]$Arguments)
    # Only fixed read-only commands from this file are passed here.
    $n = $GitCalls.Count + 1
    $prefix = Join-Path $RunDir ('git-{0:D3}' -f $n)
    $stdout = "$prefix.stdout"
    $stderr = "$prefix.stderr"
    $record = [ordered]@{ number=$n; argv=@($Arguments); started=$false; exit_code=$null; timed_out=$false; stdout=$null; stderr=$null }
    $GitCalls.Add($record)
    $psi = [System.Diagnostics.ProcessStartInfo]::new()
    $psi.FileName = $GitExe
    $psi.WorkingDirectory = $ProjectRoot
    $psi.UseShellExecute = $false
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.CreateNoWindow = $true
    $psi.Environment['GIT_TERMINAL_PROMPT'] = '0'
    $psi.Environment['GIT_OPTIONAL_LOCKS'] = '0'
    $psi.Environment['GCM_INTERACTIVE'] = 'Never'
    foreach ($key in @('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS')) {
        if ($psi.Environment.ContainsKey($key)) { throw 'UNEXPECTED_GIT_ENVIRONMENT_OVERRIDE' }
    }
    $psi.ArgumentList.Add('-C')
    $psi.ArgumentList.Add($ProjectRoot)
    foreach ($arg in $Arguments) { $psi.ArgumentList.Add($arg) }
    $process = [System.Diagnostics.Process]::new()
    $process.StartInfo = $psi
    $outStream = $null
    $errStream = $null
    try {
        $outStream = [System.IO.File]::Open($stdout,[System.IO.FileMode]::CreateNew,[System.IO.FileAccess]::Write,[System.IO.FileShare]::Read)
        $errStream = [System.IO.File]::Open($stderr,[System.IO.FileMode]::CreateNew,[System.IO.FileAccess]::Write,[System.IO.FileShare]::Read)
        if (-not $process.Start()) { throw 'GIT_START_FAILED' }
        $record.started = $true
        $outTask = $process.StandardOutput.BaseStream.CopyToAsync($outStream)
        $errTask = $process.StandardError.BaseStream.CopyToAsync($errStream)
        if (-not $process.WaitForExit(60000)) {
            $record.timed_out = $true
            $process.Kill($true)
            if (-not $process.WaitForExit(10000)) { throw 'GIT_TERMINATION_TIMEOUT' }
        }
        $record.exit_code = $process.ExitCode
        if (-not [System.Threading.Tasks.Task]::WaitAll([System.Threading.Tasks.Task[]]@($outTask,$errTask),10000)) { throw 'GIT_STREAM_TIMEOUT' }
        $null = $outTask.GetAwaiter().GetResult()
        $null = $errTask.GetAwaiter().GetResult()
    }
    finally {
        if ($null -ne $outStream) { $outStream.Dispose() }
        if ($null -ne $errStream) { $errStream.Dispose() }
        $process.Dispose()
        foreach ($stream in @('stdout','stderr')) {
            $path = if ($stream -eq 'stdout') { $stdout } else { $stderr }
            if (Test-Path -LiteralPath $path -PathType Leaf) {
                $record[$stream] = [ordered]@{ file=[System.IO.Path]::GetFileName($path); bytes=(Get-Item -LiteralPath $path).Length; sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash }
            }
        }
    }
    if ($record.timed_out -or $record.exit_code -ne 0) { throw "GIT_CALL_${n}_FAILED" }
    return [System.IO.File]::ReadAllText($stdout)
}

try {
    $Stage = 'POWERSHELL'
    if (-not $IsWindows -or $PSVersionTable.PSEdition -ne 'Core' -or $PSVersionTable.PSVersion.ToString() -ne $ExpectedPS) { throw 'WINDOWS_POWERSHELL_VERSION_MISMATCH' }
    if (-not $Preflight) { throw 'EXPLICIT_PREFLIGHT_SWITCH_REQUIRED' }
    $Checks.powershell = $PSVersionTable.PSVersion.ToString()
    $Checks.execution_policy = [string](Get-ExecutionPolicy)
    $Stage = 'SOURCE_PRESERVATION'
    if (-not $PSCommandPath) { throw 'SAVED_SCRIPT_REQUIRED' }
    Assert-ExactPath $ProjectRoot
    Assert-ExactPath $PSCommandPath
    $ScriptDir = Join-Path $ProjectRoot 'Testing\Scripts'
    if ((Split-Path -Parent $PSCommandPath) -ne $ScriptDir -or (Split-Path -Leaf $PSCommandPath) -ne 'CJ_B53_WINDOWS_PREFLIGHT_R3_1.ps1') { throw 'SCRIPT_LOCATION_MISMATCH' }
    $SourceHash = (Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash
    $SourceBytes = (Get-Item -LiteralPath $PSCommandPath).Length
    if ($SourceHash -ne $ExpectedSourceSha256) { throw 'SOURCE_SHA256_MISMATCH' }
    $parseTokens = $null; $parseErrors = $null
    $null = [System.Management.Automation.Language.Parser]::ParseFile($PSCommandPath,[ref]$parseTokens,[ref]$parseErrors)
    if ($parseErrors.Count -ne 0) { throw 'POWERSHELL_PARSER_FAILED' }
    $Checks.source_parser = 'PASS'
    $r2 = Join-Path $ScriptDir 'CJ_B53_WINDOWS_PREFLIGHT_R2.ps1'
    Assert-ExactPath $r2
    if ((Get-FileHash -LiteralPath $r2 -Algorithm SHA256).Hash -ne $R2Sha256) { throw 'ORIGINAL_R2_HASH_MISMATCH' }
    $Checks.original_r2 = 'MATCH'
    $r3 = Join-Path $ScriptDir 'CJ_B53_WINDOWS_PREFLIGHT_R3.ps1'
    Assert-ExactPath $r3
    if ((Get-FileHash -LiteralPath $r3 -Algorithm SHA256).Hash -ne $R3Sha256) { throw 'ORIGINAL_R3_HASH_MISMATCH' }
    $Checks.original_r3 = 'MATCH'
    $runs = Join-Path $ProjectRoot 'Testing\Runs'
    Assert-ExactPath (Split-Path -Parent $runs)
    if (-not (Test-Path -LiteralPath $runs)) { $null = New-Item -ItemType Directory -Path $runs }
    Assert-ExactPath $runs
    $RunDir = Join-Path $runs ('CJ_B53_PREFLIGHT_R31_' + [DateTime]::UtcNow.ToString('yyyyMMdd_HHmmss') + '_' + [Guid]::NewGuid().ToString('N'))
    $null = New-Item -ItemType Directory -Path $RunDir
    Assert-ExactPath $RunDir
    [System.IO.File]::Copy($PSCommandPath,(Join-Path $RunDir 'SOURCE.ps1'),$false)
    if ((Get-FileHash -LiteralPath (Join-Path $RunDir 'SOURCE.ps1') -Algorithm SHA256).Hash -ne $SourceHash) { throw 'SOURCE_COPY_MISMATCH' }
    $Stage = 'EXECUTABLE_IDENTITY'
    $pwshPath = Join-Path $PSHOME 'pwsh.exe'
    if (-not [string]::Equals([Environment]::ProcessPath,$pwshPath,[StringComparison]::OrdinalIgnoreCase)) { throw 'RUNNING_PWSH_PATH_MISMATCH' }
    Assert-ExactPath $GitExe
    Assert-ExactPath (Join-Path $PSHOME 'pwsh.exe')
    $GitHash = (Get-FileHash -LiteralPath $GitExe -Algorithm SHA256).Hash
    $PwshHash = (Get-FileHash -LiteralPath (Join-Path $PSHOME 'pwsh.exe') -Algorithm SHA256).Hash
    if ($GitHash -ne $ExpectedGitSha256 -or $PwshHash -ne $ExpectedPwshSha256) { throw 'REGISTERED_BINARY_IDENTITY_MISMATCH' }
    $Checks.git_file_version = (Get-Item -LiteralPath $GitExe).VersionInfo.FileVersion
    $Checks.git_product_version = (Get-Item -LiteralPath $GitExe).VersionInfo.ProductVersion
    $v = (Get-Item -LiteralPath $GitExe).VersionInfo
    if ($v.FileMajorPart -ne 2 -or $v.FileMinorPart -ne 55 -or $v.FileBuildPart -ne 0 -or $v.FilePrivatePart -ne 4) { throw 'GIT_NUMERIC_VERSION_MISMATCH' }
    if ($Checks.git_file_version -ne '2.55.0.windows.4' -or $Checks.git_product_version -ne '2.55.0.windows.4') { throw 'GIT_DISPLAY_VERSION_MISMATCH' }
    $Stage = 'GIT_WRAPPER_REGRESSION'
    $Retest = 'FAIL'
    $Checks.wrapper_positive = 'NOT_EXECUTED'
    $Checks.wrapper_negative = 'NOT_EXECUTED'
    $versionOutput = @(Invoke-CheckedGit @('--version'))
    if ($versionOutput.Count -ne 1 -or $versionOutput[0] -isnot [string]) { throw 'GIT_WRAPPER_NONSCALAR_OUTPUT' }
    if ($versionOutput[0].Trim() -ne $ExpectedGit) { throw 'GIT_RUNTIME_VERSION_MISMATCH' }
    if ($GitCalls.Count -ne 1 -or $GitCalls[0].exit_code -ne 0 -or $GitCalls[0].stderr.bytes -ne 0 -or $GitCalls[0].stdout.bytes -le 0) { throw 'GIT_WRAPPER_POSITIVE_EVIDENCE_INVALID' }
    $Checks.git_runtime = $versionOutput[0].Trim()
    $Checks.wrapper_positive = 'PASS'
    $negativeError = $null
    $negativeOutput = @()
    try { $negativeOutput = @(Invoke-CheckedGit @('--cj-b53-invalid-option')) }
    catch { $negativeError = $_.Exception.Message }
    if ($negativeError -ne 'GIT_CALL_2_FAILED' -or $negativeOutput.Count -ne 0 -or $GitCalls.Count -ne 2) { throw 'GIT_WRAPPER_NEGATIVE_CONTRACT_FAILED' }
    $negativeCall = $GitCalls[1]
    if (-not $negativeCall.started -or $negativeCall.timed_out -or $null -eq $negativeCall.exit_code -or $negativeCall.exit_code -eq 0 -or $negativeCall.stderr.bytes -le 0) { throw 'GIT_WRAPPER_NEGATIVE_EVIDENCE_INVALID' }
    $Checks.wrapper_negative = 'PASS_EXPECTED_NONZERO'
    $Retest = 'PASS_SCOPED_GIT_WRAPPER'
    $Checks.binary_identity = 'MATCH_REGISTERED_SCOPED'
    $Stage = 'REPOSITORY_IDENTITY'
    $actualRoot = [System.IO.Path]::GetFullPath((Invoke-CheckedGit @('rev-parse','--show-toplevel')).Trim())
    if ($actualRoot -ne $ProjectRoot) { throw 'REPOSITORY_ROOT_MISMATCH' }
    $origin = (Invoke-CheckedGit @('config','--get','remote.origin.url')).Trim()
    if ($origin -ne $ExpectedOrigin -and $origin -ne "$ExpectedOrigin.git") { throw 'ORIGIN_MISMATCH' }
    $Checks.repository_identity = 'MATCH'
    $Stage = 'REMOTE_BASELINE'
    $remote = (Invoke-CheckedGit @('ls-remote','--exit-code','origin','refs/heads/main')).Trim()
    if ($remote -notmatch '^([0-9a-f]{40})\s+refs/heads/main$') { throw 'REMOTE_HEAD_INVALID' }
    $Checks.remote_main = $Matches[1]
    if ($Checks.remote_main -ne $GovernanceMain) { throw 'REMOTE_GOVERNANCE_BASELINE_CHANGED' }
    $Stage = 'LOCAL_STATE'
    $Checks.local_head = (Invoke-CheckedGit @('rev-parse','HEAD')).Trim()
    $Checks.local_branch = (Invoke-CheckedGit @('branch','--show-current')).Trim()
    $trackedOutput = @(Invoke-CheckedGit @('--no-optional-locks','status','--porcelain=v1','--untracked-files=no'))
    if ($trackedOutput.Count -ne 1 -or $trackedOutput[0] -isnot [string]) { throw 'GIT_STATUS_NONSCALAR_OUTPUT' }
    $Checks.tracked_clean = [string]::IsNullOrWhiteSpace($trackedOutput[0])
    $Checks.untracked_state = 'NOT_SCANNED'
    $worktrees = Invoke-CheckedGit @('worktree','list','--porcelain')
    $Checks.worktree_count = @($worktrees -split '\r?\n' | Where-Object { $_ -match '^worktree ' }).Count
    $Checks.local_base_relation = if ($Checks.local_head -eq $GovernanceMain) { 'GOVERNANCE_MAIN_MATCH' } elseif ($Checks.local_head -eq $TechnicalBase) { 'TECHNICAL_BASE_MATCH' } else { 'OTHER_HEAD_REVIEW_REQUIRED' }
    $reg = Join-Path $ProjectRoot 'docs\BASELINE_REGISTRY.json'
    Assert-ExactPath $reg
    $Checks.local_registry_blob = (Invoke-CheckedGit @('hash-object','--no-filters','--',$reg)).Trim()
    $Checks.registry_bytes_match = $Checks.local_registry_blob -eq $RegistryBlob
    # Committed identity is distinct from raw working-file bytes (e.g. CRLF checkout).
    $Checks.local_registry_committed_blob = (Invoke-CheckedGit @('rev-parse','HEAD:docs/BASELINE_REGISTRY.json')).Trim()
    if ($Checks.local_head -eq $GovernanceMain) { $expectedLocalRegistry = $RegistryBlob }
    elseif ($Checks.local_head -eq $TechnicalBase) { $expectedLocalRegistry = $TechnicalRegistryBlob }
    else { $expectedLocalRegistry = $null }
    $Checks.local_registry_committed_match = ($null -ne $expectedLocalRegistry -and $Checks.local_registry_committed_blob -eq $expectedLocalRegistry)
    if ($Checks.local_branch -eq '' -or -not $Checks.tracked_clean -or -not $Checks.local_registry_committed_match) { throw 'LOCAL_BASELINE_REVIEW_REQUIRED' }
    $BaselineGate = 'PASS_SCOPED'
    $Stage = 'BUILD_INPUT_INVENTORY'
    $Checks.manifests = [ordered]@{}
    foreach ($relative in @('backend\requirements.txt','backend\requirements-mysql.txt','frontend\package.json','frontend\package-lock.json')) {
        $path = Join-Path $ProjectRoot $relative
        $present = Test-Path -LiteralPath $path -PathType Leaf
        if ($present) { Assert-ExactPath $path }
        $Checks.manifests[$relative] = $present
    }
    $Checks.dependency_inventory = [ordered]@{}
    foreach ($relative in @('frontend\node_modules\@tarojs\cli\package.json','frontend\node_modules\@tarojs\runtime\package.json','frontend\node_modules\@tarojs\webpack5-runner\package.json','frontend\node_modules\react\package.json')) {
        $path = Join-Path $ProjectRoot $relative
        $present = Test-Path -LiteralPath $path -PathType Leaf
        if ($present) { Assert-ExactPath $path }
        $Checks.dependency_inventory[$relative] = $present
    }
    $Checks.tool_inventory = [ordered]@{}
    foreach ($name in @('node.exe','npm.cmd','python.exe')) {
        $command = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        $Checks.tool_inventory[$name] = ($null -ne $command)
    }
    $Stage = 'FINAL_INTEGRITY'
    if ((Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash -ne $SourceHash -or (Get-FileHash -LiteralPath $GitExe -Algorithm SHA256).Hash -ne $GitHash -or (Get-FileHash -LiteralPath (Join-Path $PSHOME 'pwsh.exe') -Algorithm SHA256).Hash -ne $PwshHash) { throw 'SOURCE_OR_BINARY_CHANGED' }
    $Checks.final_identity = 'MATCH'
    if ((Get-FileHash -LiteralPath $r2 -Algorithm SHA256).Hash -ne $R2Sha256 -or (Get-FileHash -LiteralPath $r3 -Algorithm SHA256).Hash -ne $R3Sha256) { throw 'ORIGINAL_SOURCE_CHANGED' }
    $Checks.final_original_sources = 'MATCH'
    $Stage = 'COMPLETE_PREFLIGHT'
    $missing = @(@($Checks.manifests.Values) + @($Checks.dependency_inventory.Values) + @($Checks.tool_inventory.Values) | Where-Object { -not $_ })
    if ($missing.Count -gt 0) {
        $Result = 'BLOCKED_BUILD_INPUT_INVENTORY'
        $Failure = 'REQUIRED_BUILD_INPUT_OR_TOOL_MISSING'
        $ExitCode = 2
    } else {
        $Result = 'PASS_SCOPED_PREFLIGHT'
        $ExitCode = 0
    }
}
catch {
    $Failure = $_.Exception.Message
    if ($Stage -eq 'FINAL_INTEGRITY') { $BaselineGate = 'BLOCKED'; $Retest = 'FAIL_FINAL_INTEGRITY' }
    $Result = 'BLOCKED'
    $ExitCode = 1
}
finally {
    if ($null -ne $RunDir) {
        try {
            $ReportPath = Join-Path $RunDir 'FINAL_REPORT.json'
            $report = [ordered]@{
                status=$Result; stage=$Stage; failure=$Failure; intended_exit=$ExitCode
                scope='READ_ONLY_PREFLIGHT_R3_1'; source_sha256=$SourceHash; source_bytes=$SourceBytes; prior_r3_sha256=$R3Sha256; source_revision='R3.1'
                technical_base=$TechnicalBase; governance_main=$GovernanceMain; ll_version='3.83'; registry_version='1.89'; registry_count=678; registry_blob=$RegistryBlob
                LL_PRECHECK='PASS_SCOPED_RECORD_RECONCILED'; LL_ERROR_RECORD='UPDATED_PR64_CJ_LL_067'; LL_RETEST=$Retest
                BASELINE_PRECHECK=$BaselineGate; BASELINE_UPDATE='UPDATED_PR64'; baseline_keys=@('CJ_B53_WINDOWS_GIT_EXE','CJ_B53_WINDOWS_PWSH_EXE'); expected_git_sha256=$ExpectedGitSha256; expected_pwsh_sha256=$ExpectedPwshSha256; independent_review=6204631389; preflight_authorization='OWNER_ADOPTED_PR64'
                git_sha256_observed=$GitHash; pwsh_sha256_observed=$PwshHash; checks=$Checks; git_calls=$GitCalls.ToArray()
                limitations=@('Scope limited to read-only preflight; actual local committed registry identity may be original technical base; raw checkout hash reported separately','Inventory only; no dependency execution or lockfile validation','No untracked scan or isolated worktree creation','No product source modification, push, Docker, database, F-drive, backend test, Taro build or release')
                full_integration='BLOCKED'; r1_2='PAUSED'; release_gate='V1_NO_GO'
            }
            $json = $report | ConvertTo-Json -Depth 12
            $bytes = [System.Text.UTF8Encoding]::new($false).GetBytes($json + "`n")
            $fs = [System.IO.File]::Open($ReportPath,[System.IO.FileMode]::CreateNew,[System.IO.FileAccess]::Write,[System.IO.FileShare]::Read)
            try { $fs.Write($bytes,0,$bytes.Length) } finally { $fs.Dispose() }
            $ReportHash = (Get-FileHash -LiteralPath $ReportPath -Algorithm SHA256).Hash
        }
        catch {
            $ReportFailure = $_.Exception.Message
            $BaselineGate = 'BLOCKED'
            $Result = 'BLOCKED_REPORT_FAILURE'; $ExitCode = 1
            $ReportHash = $null
        }
    }
    Write-Host '===== FINAL RESULT =====' -ForegroundColor Cyan
    Write-Host "STATUS=$Result"
    Write-Host "STAGE=$Stage"
    Write-Host "FAILURE=$Failure"
    Write-Host "REPORT_PATH=$ReportPath"
    Write-Host "REPORT_SHA256=$ReportHash"
    Write-Host "EXIT_CODE=$ExitCode"
    Write-Host "REPORT_FAILURE=$ReportFailure"
    Write-Host "LL_RETEST=$Retest"
    Write-Host "BASELINE_PRECHECK=$BaselineGate"
    Write-Host 'FULL_INTEGRATION=BLOCKED'
    Write-Host 'RELEASE_GATE=V1_NO_GO'
}
exit $ExitCode
