#Requires -Version 7.6.10

# R3.1 continuation: PR65 merged; approved documentation-only fast-forward and remaining read-only preflight.
# CJ-LL-067: reuse verified actual R3.1 wrapper regression; recheck actual executable identity.
# Never authorizes integration, package installation, production or release.
param(
    [Parameter(Mandatory)]
    [ValidatePattern('^[0-9a-fA-F]{64}$')]
    [string]$ExpectedSourceSha256,
    [switch]$Preflight
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Write-Host "$([char]27)[1;38;2;0;160;210m===== B5.3 WINDOWS SYNC + REMAINING PREFLIGHT =====$([char]27)[0m"

$ProjectRoot = 'E:\Code\Unity Hub\Code\CoupleJudge'
$GitExe = 'D:\Program Files\Git\cmd\git.exe'
$ExpectedPS = '7.6.10'
$ExpectedGit = 'git version 2.55.0.windows.4'
# Owner-adopted scoped references: Registry1.89, PR64. Actual recheck required.
$ExpectedGitSha256 = 'c470d205517c7a53ceca321df16a6e4549fcd52b576ab4d09536d36f26fda5a9'
$ExpectedPwshSha256 = 'e94166ed9f376559c1359bafb08bc49e463a494c330f67644ec1d9f1ffeb5ee5'
$TechnicalBase = 'f6ff398ae7d953fe2917eb1057907285df4fb15a'
$GovernanceMain = 'fa5334f3b8c70ded5f8afbbc963fde4638067831'
$RegistryBlob = '643bd44f9d34577529c8d34e9cb88fb22d3bc23d'
$ExpectedLocal = '8b37dade5c1241ca086f36215c5a7628c92be970'
$PriorR31Hash = '932554a02bc3cf04e6c1a10496b41713086fa8e0b0ec8cc1e95dfa24b72d0d67'
$PriorReportHash = 'f56484e2df66d8e382bca26f80f411bd8f7b46956ffcfb99ae5398b3fa613511'
$PriorRun = 'CJ_B53_PREFLIGHT_R31_20261205_173505_1e6a3329783f45d8840fc33dbb12e0e9'
$ApprovedPaths = [ordered]@{
    'docs/BASELINE_REGISTRY.json' = '643bd44f9d34577529c8d34e9cb88fb22d3bc23d'
    'docs/INDEX.md' = '25533a21ab529643f4a9e2c1286d026c27fe72dd'
    'docs/LESSONS_LEARNED.md' = '1946b9cd590d6ad781dd7f6a2d5421c0d12ec86a'
    'docs/development/B53_CREATE_IDEMPOTENCY_R1_20261205/DELIVERY_STATUS.md' = 'd89a5294ee53af6bde050570f40952725c981a61'
}
$SyncStatus = 'NOT_EXECUTED'
$TechnicalRegistryBlob = '7ffed106305a012d6a84a9cc41e51f2da01ba06b'
$RegistryCRLFBlob = 'daeffb7e7a44ad7364298e8f641eeeb451e8b65b'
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
    # Only fixed approved commands from this file are passed here; fetch and ff-only merge are bounded below.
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
    if ((Split-Path -Parent $PSCommandPath) -ne $ScriptDir -or (Split-Path -Leaf $PSCommandPath) -ne 'CJ_B53_WINDOWS_PREFLIGHT_R3_1_RESUME.ps1') { throw 'SCRIPT_LOCATION_MISMATCH' }
    $SourceHash = (Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash
    $SourceBytes = (Get-Item -LiteralPath $PSCommandPath).Length
    if ($SourceHash -ne $ExpectedSourceSha256) { throw 'SOURCE_SHA256_MISMATCH' }
    $parseTokens = $null; $parseErrors = $null
    $null = [System.Management.Automation.Language.Parser]::ParseFile($PSCommandPath,[ref]$parseTokens,[ref]$parseErrors)
    if ($parseErrors.Count -ne 0) { throw 'POWERSHELL_PARSER_FAILED' }
    $Checks.source_parser = 'PASS'
    $runs = Join-Path $ProjectRoot 'Testing\Runs'
    Assert-ExactPath (Split-Path -Parent $runs)
    if (-not (Test-Path -LiteralPath $runs)) { $null = New-Item -ItemType Directory -Path $runs }
    Assert-ExactPath $runs
    $RunDir = Join-Path $runs ('CJ_B53_PREFLIGHT_R31_RESUME_' + [DateTime]::UtcNow.ToString('yyyyMMdd_HHmmss') + '_' + [Guid]::NewGuid().ToString('N'))
    $null = New-Item -ItemType Directory -Path $RunDir
    Assert-ExactPath $RunDir
    [System.IO.File]::Copy($PSCommandPath,(Join-Path $RunDir 'SOURCE.ps1'),$false)
    if ((Get-FileHash -LiteralPath (Join-Path $RunDir 'SOURCE.ps1') -Algorithm SHA256).Hash -ne $SourceHash) { throw 'SOURCE_COPY_MISMATCH' }
    $Stage = 'PRIOR_EVIDENCE'
    $r2 = Join-Path $ScriptDir 'CJ_B53_WINDOWS_PREFLIGHT_R2.ps1'
    Assert-ExactPath $r2
    if ((Get-FileHash -LiteralPath $r2 -Algorithm SHA256).Hash -ne $R2Sha256) { throw 'ORIGINAL_R2_HASH_MISMATCH' }
    $Checks.original_r2 = 'MATCH'
    $r3 = Join-Path $ScriptDir 'CJ_B53_WINDOWS_PREFLIGHT_R3.ps1'
    Assert-ExactPath $r3
    if ((Get-FileHash -LiteralPath $r3 -Algorithm SHA256).Hash -ne $R3Sha256) { throw 'ORIGINAL_R3_HASH_MISMATCH' }
    $Checks.original_r3 = 'MATCH'
    $r31 = Join-Path $ScriptDir 'CJ_B53_WINDOWS_PREFLIGHT_R3_1.ps1'
    Assert-ExactPath $r31
    if ((Get-FileHash -LiteralPath $r31 -Algorithm SHA256).Hash -ne $PriorR31Hash) { throw 'ORIGINAL_R31_HASH_MISMATCH' }
    $priorReport = Join-Path $ProjectRoot ('Testing\Runs\' + $PriorRun + '\FINAL_REPORT.json')
    Assert-ExactPath $priorReport
    if ((Get-Item -LiteralPath $priorReport).Length -ne 9003 -or (Get-FileHash -LiteralPath $priorReport -Algorithm SHA256).Hash -ne $PriorReportHash) { throw 'PRIOR_REPORT_IDENTITY_MISMATCH' }
    $prior = Get-Content -LiteralPath $priorReport -Raw | ConvertFrom-Json
    if ($prior.LL_RETEST -ne 'PASS_SCOPED_GIT_WRAPPER' -or $prior.checks.wrapper_positive -ne 'PASS' -or $prior.checks.wrapper_negative -ne 'PASS_EXPECTED_NONZERO' -or $prior.source_sha256 -ne $PriorR31Hash -or $prior.git_sha256_observed -ne $ExpectedGitSha256 -or $prior.pwsh_sha256_observed -ne $ExpectedPwshSha256) { throw 'PRIOR_RETEST_EVIDENCE_MISMATCH' }
    $Checks.prior_r31_source = 'MATCH'
    $Checks.prior_r31_report = 'MATCH'
    $Retest = 'REUSED_PASS_SCOPED_GIT_WRAPPER_PR65'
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
    $Stage = 'CURRENT_GIT_RUNTIME_IDENTITY'
    # This is required fresh identity verification, not repetition of the regression suite.
    $versionOutput = @(Invoke-CheckedGit @('--version'))
    if ($versionOutput.Count -ne 1 -or $versionOutput[0] -isnot [string] -or $versionOutput[0].Trim() -ne $ExpectedGit) { throw 'GIT_RUNTIME_VERSION_MISMATCH' }
    $Checks.git_runtime = $versionOutput[0].Trim()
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
    $Stage = 'LOCAL_SYNC_PRECHECK'
    $Checks.local_head_before = (Invoke-CheckedGit @('rev-parse','HEAD')).Trim()
    $Checks.local_branch = (Invoke-CheckedGit @('branch','--show-current')).Trim()
    if ($Checks.local_branch -ne 'main' -or $Checks.local_head_before -notin @($ExpectedLocal,$GovernanceMain)) { throw 'UNREVIEWED_LOCAL_HEAD_OR_BRANCH' }
    $trackedOutput = Invoke-CheckedGit @('--no-optional-locks','status','--porcelain=v1','--untracked-files=no')
    if (-not [string]::IsNullOrWhiteSpace($trackedOutput)) { throw 'TRACKED_CHANGES_PRESENT' }
    $Checks.tracked_clean_before = $true
    $worktrees = Invoke-CheckedGit @('worktree','list','--porcelain')
    $worktreePaths = @($worktrees -split '\r?\n' | Where-Object { $_ -match '^worktree ' })
    $Checks.worktree_count_before = $worktreePaths.Count
    if ($worktreePaths.Count -ne 7) { throw 'WORKTREE_INVENTORY_CHANGED' }
    foreach ($state in @('MERGE_HEAD','CHERRY_PICK_HEAD','REVERT_HEAD','REBASE_HEAD','rebase-merge','rebase-apply','sequencer','BISECT_LOG','index.lock')) {
        $statePath = (Invoke-CheckedGit @('rev-parse','--git-path',$state)).Trim()
        if (-not [System.IO.Path]::IsPathRooted($statePath)) { $statePath = Join-Path $ProjectRoot $statePath }
        if (Test-Path -LiteralPath $statePath) { throw 'GIT_OPERATION_IN_PROGRESS' }
    }
    # Do not bypass hooks. Stop if a hook that could run during this operation exists.
    foreach ($hook in @('hooks/reference-transaction','hooks/post-merge','hooks/pre-auto-gc','hooks/post-index-change','hooks/fsmonitor-watchman')) {
        $hookPath = (Invoke-CheckedGit @('rev-parse','--git-path',$hook)).Trim()
        if (-not [System.IO.Path]::IsPathRooted($hookPath)) { $hookPath = Join-Path $ProjectRoot $hookPath }
        if (Test-Path -LiteralPath $hookPath) { throw 'LOCAL_HOOK_REVIEW_REQUIRED' }
    }
    $Checks.active_operation = 'NONE_FOUND'
    $Checks.relevant_hooks = 'NONE_FOUND'
    if ($Checks.local_head_before -eq $ExpectedLocal) {
        if ((Invoke-CheckedGit @('rev-parse','HEAD:docs/BASELINE_REGISTRY.json')).Trim() -ne $TechnicalRegistryBlob) { throw 'OLD_REGISTRY_COMMITTED_IDENTITY_MISMATCH' }
        $oldRaw = (Invoke-CheckedGit @('hash-object','--no-filters','--',(Join-Path $ProjectRoot 'docs\BASELINE_REGISTRY.json'))).Trim()
        if ($oldRaw -notin @($TechnicalRegistryBlob,'dad31ec3616ad7fe6341525074be536a30794b1c')) { throw 'OLD_REGISTRY_RAW_IDENTITY_MISMATCH' }
        $Checks.old_registry_raw_blob = $oldRaw
        $Stage = 'FETCH_APPROVED_COMMIT'
        # Fetch only the reviewed object; no remote-tracking update, no tags or submodules.
        $null = Invoke-CheckedGit @('fetch','--no-tags','--no-recurse-submodules','--no-write-fetch-head','--no-auto-maintenance','--refmap=','origin',$GovernanceMain)
        $Checks.fetched_commit = (Invoke-CheckedGit @('rev-parse',"$GovernanceMain^{commit}")).Trim()
        if ($Checks.fetched_commit -ne $GovernanceMain) { throw 'FETCHED_COMMIT_MISMATCH' }
        $Stage = 'DOC_ONLY_SYNC_REVIEW'
        $ancestor = (Invoke-CheckedGit @('merge-base',$ExpectedLocal,$GovernanceMain)).Trim()
        if ($ancestor -ne $ExpectedLocal) { throw 'NOT_FAST_FORWARD' }
        $counts = (Invoke-CheckedGit @('rev-list','--left-right','--count',"$ExpectedLocal...$GovernanceMain")).Trim()
        if ($counts -notmatch '^0\s+10$') { throw 'UNREVIEWED_COMMIT_COUNT' }
        $Checks.commit_relation = 'LOCAL_0_REMOTE_10'
        $delta = @( (Invoke-CheckedGit @('diff','--no-renames','--name-status',$ExpectedLocal,$GovernanceMain,'--')) -split '\r?\n' | Where-Object { $_ -ne '' } )
        if ($delta.Count -ne $ApprovedPaths.Count) { throw 'UNREVIEWED_PATH_COUNT' }
        foreach ($relative in $ApprovedPaths.Keys) {
            $isAdded = $relative -eq 'docs/development/B53_CREATE_IDEMPOTENCY_R1_20261205/DELIVERY_STATUS.md'
            $kind = if ($isAdded) { 'A' } else { 'M' }
            if ($delta -cnotcontains "$kind`t$relative") { throw 'UNREVIEWED_PATH_CHANGE' }
            if ((Invoke-CheckedGit @('rev-parse',"${GovernanceMain}:$relative")).Trim() -ne $ApprovedPaths[$relative]) { throw 'APPROVED_DOC_BLOB_MISMATCH' }
            $path = Join-Path $ProjectRoot $relative
            if ($isAdded) {
                # Includes ignored/untracked files and directories at the target path.
                if (Test-Path -LiteralPath $path) { throw 'UNTRACKED_OR_IGNORED_TARGET_COLLISION' }
                $parent = Split-Path -Parent $path
                while (-not (Test-Path -LiteralPath $parent)) { $parent = Split-Path -Parent $parent }
                if (-not (Test-Path -LiteralPath $parent -PathType Container)) { throw 'TARGET_PARENT_COLLISION' }
                Assert-ExactPath $parent
            } else {
                if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw 'TRACKED_DOCUMENT_MISSING' }
                Assert-ExactPath $path
                $indexState = (Invoke-CheckedGit @('ls-files','-v','--',$relative)).Trim()
                if ($indexState -cne "H $relative") { throw 'TRACKED_DOCUMENT_INDEX_FLAGS_REQUIRE_REVIEW' }
            }
        }
        $Checks.approved_changed_paths = @($ApprovedPaths.Keys)
        $Checks.untracked_target_collision = 'NONE_FOUND_AT_ADDED_PATH'
        $Stage = 'FAST_FORWARD_SYNC'
        if ((Invoke-CheckedGit @('rev-parse','HEAD')).Trim() -ne $ExpectedLocal -or (Invoke-CheckedGit @('branch','--show-current')).Trim() -ne 'main') { throw 'LOCAL_STATE_CHANGED' }
        if (-not [string]::IsNullOrWhiteSpace((Invoke-CheckedGit @('--no-optional-locks','status','--porcelain=v1','--untracked-files=no')))) { throw 'TRACKED_STATE_CHANGED' }
        if ((Invoke-CheckedGit @('ls-remote','--exit-code','origin','refs/heads/main')).Trim() -notmatch "^$GovernanceMain\s+refs/heads/main$") { throw 'REMOTE_MAIN_CHANGED' }
        $SyncStatus = 'ATTEMPTED_NOT_YET_VERIFIED'
        $null = Invoke-CheckedGit @('merge','--ff-only','--no-overwrite-ignore','--no-autostash','--no-edit',$GovernanceMain)
    } else {
        $SyncStatus = 'ALREADY_AT_APPROVED_MAIN'
    }
    $Stage = 'SYNC_READBACK'
    $Checks.local_head = (Invoke-CheckedGit @('rev-parse','HEAD')).Trim()
    if ($Checks.local_head -ne $GovernanceMain -or (Invoke-CheckedGit @('branch','--show-current')).Trim() -ne 'main') { throw 'SYNC_HEAD_MISMATCH' }
    if (-not [string]::IsNullOrWhiteSpace((Invoke-CheckedGit @('--no-optional-locks','status','--porcelain=v1','--untracked-files=no')))) { throw 'SYNC_TRACKED_STATE_NOT_CLEAN' }
    $Checks.tracked_clean = $true
    $afterWorktrees = Invoke-CheckedGit @('worktree','list','--porcelain')
    $afterPaths = @($afterWorktrees -split '\r?\n' | Where-Object { $_ -match '^worktree ' })
    if (($afterPaths -join "`n") -cne ($worktreePaths -join "`n")) { throw 'WORKTREE_PATHS_CHANGED' }
    # Every other worktree's complete porcelain record must be unchanged.
    $beforeBlocks = @($worktrees -split '(?:\r?\n){2,}' | Where-Object { $_ -match '^worktree ' })
    $afterBlocks = @($afterWorktrees -split '(?:\r?\n){2,}' | Where-Object { $_ -match '^worktree ' })
    $rootLine = 'worktree ' + $ProjectRoot.Replace('\','/')
    $beforeOther = @($beforeBlocks | Where-Object { ($_ -split '\r?\n')[0] -ine $rootLine })
    $afterOther = @($afterBlocks | Where-Object { ($_ -split '\r?\n')[0] -ine $rootLine })
    if ($beforeOther.Count -ne 6 -or ($beforeOther -join "`n`n") -cne ($afterOther -join "`n`n")) { throw 'OTHER_WORKTREE_STATE_CHANGED' }
    $Checks.worktree_count = $afterPaths.Count
    $Checks.other_worktrees = 'UNCHANGED'
    foreach ($relative in $ApprovedPaths.Keys) {
        if ((Invoke-CheckedGit @('rev-parse',"HEAD:$relative")).Trim() -ne $ApprovedPaths[$relative]) { throw 'SYNC_DOC_BLOB_MISMATCH' }
        Assert-ExactPath (Join-Path $ProjectRoot $relative)
        if ((Invoke-CheckedGit @('ls-files','-v','--',$relative)).Trim() -cne "H $relative") { throw 'SYNC_DOCUMENT_INDEX_FLAGS_REQUIRE_REVIEW' }
    }
    $reg = Join-Path $ProjectRoot 'docs\BASELINE_REGISTRY.json'
    $Checks.local_registry_blob = (Invoke-CheckedGit @('hash-object','--no-filters','--',$reg)).Trim()
    $Checks.registry_bytes_match = $Checks.local_registry_blob -eq $RegistryBlob
    if ($Checks.local_registry_blob -notin @($RegistryBlob,$RegistryCRLFBlob)) { throw 'SYNC_REGISTRY_RAW_IDENTITY_MISMATCH' }
    $Checks.registry_checkout_representation = if ($Checks.registry_bytes_match) { 'EXACT_LF' } else { 'VERIFIED_CRLF_PROJECTION' }
    $Checks.local_registry_committed_blob = (Invoke-CheckedGit @('rev-parse','HEAD:docs/BASELINE_REGISTRY.json')).Trim()
    if ($Checks.local_registry_committed_blob -ne $RegistryBlob) { throw 'LOCAL_REGISTRY_COMMITTED_MISMATCH' }
    $registry = Get-Content -LiteralPath $reg -Raw | ConvertFrom-Json -AsHashtable
    if ($registry.version -ne '1.90' -or $registry.records.Count -ne 680 -or $registry.records.CJ_B53_WINDOWS_GIT_EXE.value -ne $ExpectedGitSha256 -or $registry.records.CJ_B53_WINDOWS_PWSH_EXE.value -ne $ExpectedPwshSha256) { throw 'LOCAL_REGISTRY_CONTENT_MISMATCH' }
    $Checks.registry_version = $registry.version
    $Checks.registry_count = $registry.records.Count
    $Checks.local_registry_committed_match = $true
    if ((Invoke-CheckedGit @('ls-remote','--exit-code','origin','refs/heads/main')).Trim() -notmatch "^$GovernanceMain\s+refs/heads/main$") { throw 'REMOTE_MAIN_CHANGED' }
    $SyncStatus = 'PASS_SCOPED_DOC_ONLY'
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
    if ((Get-FileHash -LiteralPath $r31 -Algorithm SHA256).Hash -ne $PriorR31Hash -or (Get-FileHash -LiteralPath $priorReport -Algorithm SHA256).Hash -ne $PriorReportHash) { throw 'PRIOR_R31_EVIDENCE_CHANGED' }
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
                scope='DOC_ONLY_SYNC_AND_REMAINING_PREFLIGHT'; source_sha256=$SourceHash; source_bytes=$SourceBytes; prior_r3_sha256=$R3Sha256; prior_r31_sha256=$PriorR31Hash; prior_report_sha256=$PriorReportHash; source_revision='R3.1_RESUME'; sync_status=$SyncStatus
                technical_base=$TechnicalBase; governance_main=$GovernanceMain; ll_version='3.84'; registry_version='1.90'; registry_count=680; registry_blob=$RegistryBlob
                LL_PRECHECK='PASS_SCOPED_RECORD_RECONCILED'; LL_ERROR_RECORD='UPDATED_PR65_CJ_LL_067_RESOLVED_SCOPED'; LL_RETEST=$Retest
                BASELINE_PRECHECK=$BaselineGate; BASELINE_UPDATE='UPDATED_PR65'; baseline_keys=@('CJ_B53_WINDOWS_GIT_EXE','CJ_B53_WINDOWS_PWSH_EXE'); expected_git_sha256=$ExpectedGitSha256; expected_pwsh_sha256=$ExpectedPwshSha256; independent_review=6204870734; preflight_authorization='OWNER_APPROVED_PR65_DOC_ONLY_FF'
                git_sha256_observed=$GitHash; pwsh_sha256_observed=$PwshHash; checks=$Checks; git_calls=$GitCalls.ToArray()
                limitations=@('Only owner-approved four document paths may change via fast-forward; no force/reset/stash; raw registry checkout hash reported separately','Inventory only; no dependency execution or lockfile validation','Added target collision checked; no general untracked scan or isolated worktree creation','Prior R3.1 wrapper regression reused; no negative retest','No product source modification, push, Docker, database, F-drive, backend test, Taro build or release')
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
    Write-Host "SYNC_STATUS=$SyncStatus"
    Write-Host "LL_RETEST=$Retest"
    Write-Host "BASELINE_PRECHECK=$BaselineGate"
    Write-Host 'FULL_INTEGRATION=BLOCKED'
    Write-Host 'RELEASE_GATE=V1_NO_GO'
}
exit $ExitCode
