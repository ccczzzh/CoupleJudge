param(
    [Parameter(Mandatory)]
    [string]$RunId
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
Set-StrictMode -Version Latest

$Root = 'E:\Code\Unity Hub\Code\CoupleJudge'

$Target = '9e6cdd4e947f2334a7af193ce9718a0ddccf63bf'
$PreviousMain = '4cd0bf4866561021882f3c8f5a651b97ad7a50e0'
$OriginalTechnicalPin = '1d3dbb63d88f4ce8c2c559178567f785d558199c'

$RunDir = Join-Path $Root "Testing\Runs\$RunId"
$ReportDir = Join-Path $Root "Testing\Reports\$RunId"
$ScriptDir = Join-Path $Root "Testing\Scripts\$RunId"

$GitExe = 'C:\Program Files\Git\cmd\git.exe'
$GitCalls = [Collections.Generic.List[object]]::new()
$BlobResults = [Collections.Generic.List[object]]::new()

$Report = [ordered]@{
    RUN_ID = $RunId
    STATUS = 'BLOCKED'
    MAIN_COMMIT_EXPECTED = $Target
    ORIGINAL_TECHNICAL_BASELINE = $OriginalTechnicalPin
    LOCAL_HEAD_BEFORE = 'NOT_VERIFIED'
    LOCAL_HEAD_AFTER = 'NOT_VERIFIED'
    REMOTE_MAIN = 'NOT_VERIFIED'
    LOCAL_SYNC = 'NOT_EXECUTED'
    GOVERNANCE_PRECHECK = 'PENDING'
    LL_PRECHECK = 'PENDING'
    LL_ERROR_RECORD = 'NO_NEW_ERROR'
    LL_RETEST = 'NOT_EXECUTED'
    BASELINE_PRECHECK = 'PENDING'
    BASELINE_UPDATE = 'NO_CHANGE_TO_REGISTRY'
    GOVERNANCE_BLOBS = 'NOT_VERIFIED'
    SOURCE_INTEGRITY = 'PENDING'
    HISTORICAL_IDENTITY_STATUS = '17/17 INHERITED_SCOPED'
    HISTORICAL_UNKNOWN_STATUS = '0/8 INHERITED'
    HISTORICAL_EVIDENCE_INTEGRITY = 'NOT_REVERIFIED'
    BOUNDED_EVIDENCE_REVIEW = 'NOT_EXECUTED'
    ALLOWLIST_STATUS = 'NOT_PREPARED'
    CJ_LL_049_STATUS = 'OPEN_UNKNOWN'
    CJ_LL_050_TO_053_STATUS = 'OPEN'
    ALTERNATIVE_CONTRACT_STATUS = 'NOT_IMPLEMENTED'
    OFFLINE_TEST_COUNTS = 0
    DOCKER_CALLS = 0
    DATABASE_CALLS = 0
    F_DRIVE_DIRECT_OPERATIONS = 0
    BUSINESS_SOURCE_MERGE = 'NO'
    OPERATIONAL_BASELINE_APPROVED = 'NO'
    P2_D_APPROVAL_READY = 'NO'
    RELEASE_GATE = 'V1_NO_GO'
    NEXT_ACTION = 'REVIEW_PREFLIGHT'
}

function Assert-SafeDirectory {
    param([string]$Path)

    $full = [IO.Path]::GetFullPath($Path)

    if (-not $full.StartsWith(
        'E:\', [StringComparison]::OrdinalIgnoreCase
    )) {
        throw 'PATH_OUTSIDE_E_DRIVE'
    }

    $current = 'E:\'
    $parts = $full.Substring(3).Split(
        '\', [StringSplitOptions]::RemoveEmptyEntries
    )

    foreach ($part in @('') + $parts) {
        if ($part) {
            $current = Join-Path $current $part
        }

        $item = Get-Item -LiteralPath $current -Force

        if (-not $item.PSIsContainer) {
            throw 'EXPECTED_DIRECTORY'
        }

        if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
            throw "REPARSE_DIRECTORY_BLOCKED: $current"
        }
    }
}

function Assert-SafeFile {
    param([string]$Path)

    Assert-SafeDirectory ([IO.Path]::GetDirectoryName($Path))

    $item = Get-Item -LiteralPath $Path -Force

    if ($item.PSIsContainer) {
        throw 'EXPECTED_FILE'
    }

    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
        throw "REPARSE_FILE_BLOCKED: $Path"
    }
}

function Save-NewText {
    param(
        [string]$Path,
        [AllowEmptyString()]
        [string]$Text
    )

    Assert-SafeDirectory ([IO.Path]::GetDirectoryName($Path))

    $bytes = [Text.UTF8Encoding]::new($false).GetBytes($Text)

    $stream = [IO.File]::Open(
        $Path,
        [IO.FileMode]::CreateNew,
        [IO.FileAccess]::Write,
        [IO.FileShare]::None
    )

    try {
        $stream.Write($bytes, 0, $bytes.Length)
        $stream.Flush()
    }
    finally {
        $stream.Dispose()
    }
}

function Save-NewJson {
    param([string]$Path, $Value)

    Save-NewText $Path (
        ConvertTo-Json -InputObject $Value -Depth 30
    )
}

function Require {
    param([bool]$Condition, [string]$Message)

    if (-not $Condition) {
        throw $Message
    }
}

function Invoke-CJGit {
    param(
        [string]$Tag,
        [string[]]$Arguments
    )

    $prefix = '{0:D3}_{1}' -f ($GitCalls.Count + 1), $Tag
    $outFile = Join-Path $RunDir "$prefix.stdout"
    $errFile = Join-Path $RunDir "$prefix.stderr"

    $allArgs = @(
        '-C', $Root,
        '-c', 'core.fsmonitor=false',
        '-c', "core.hooksPath=$EmptyHooks",
        '-c', 'maintenance.auto=false',
        '-c', 'gc.auto=0',
        '-c', 'submodule.recurse=false',
        '-c', 'fetch.recurseSubmodules=false',
        '-c', 'merge.autoStash=false'
    ) + $Arguments

    $psi = [Diagnostics.ProcessStartInfo]::new()
    $psi.FileName = $GitExe
    $psi.WorkingDirectory = $Root
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true

    $psi.Environment['GIT_TERMINAL_PROMPT'] = '0'
    $psi.Environment['GCM_INTERACTIVE'] = 'Never'
    $psi.Environment['GIT_OPTIONAL_LOCKS'] = '0'

    foreach ($arg in $allArgs) {
        $psi.ArgumentList.Add($arg)
    }

    $process = [Diagnostics.Process]::new()
    $process.StartInfo = $psi

    $timer = [Diagnostics.Stopwatch]::StartNew()

    try {
        if (-not $process.Start()) {
            throw "GIT_START_FAILED: $Tag"
        }

        $stdoutTask = $process.StandardOutput.ReadToEndAsync()
        $stderrTask = $process.StandardError.ReadToEndAsync()

        $timedOut = -not $process.WaitForExit(120000)

        if ($timedOut) {
            $process.Kill($true)
            $process.WaitForExit()
        }

        $stdout = $stdoutTask.GetAwaiter().GetResult()
        $stderr = $stderrTask.GetAwaiter().GetResult()
        $code = $process.ExitCode

        Save-NewText $outFile $stdout
        Save-NewText $errFile $stderr

        $GitCalls.Add([ordered]@{
            tag = $Tag
            executable = $GitExe
            argv = $allArgs
            exit_code = $code
            timed_out = $timedOut
            duration_ms = $timer.ElapsedMilliseconds
            stdout_file = "$prefix.stdout"
            stderr_file = "$prefix.stderr"
            stderr_empty = [string]::IsNullOrEmpty($stderr)
        })

        if ($timedOut) {
            throw "GIT_TIMEOUT: $Tag"
        }

        if ($code -ne 0) {
            throw "GIT_FAILED: $Tag, EXIT=$code"
        }

        return $stdout.Trim()
    }
    finally {
        $timer.Stop()
        $process.Dispose()
    }
}

function Get-RemoteMain {
    $line = Invoke-CJGit 'remote_main' @(
        'ls-remote', '--exit-code', 'origin', 'refs/heads/main'
    )

    Require ($line -match '^([0-9a-f]{40})\s+refs/heads/main$') `
        'INVALID_REMOTE_MAIN_RESPONSE'

    return $Matches[1]
}

$ExitCode = 1

try {
    Assert-SafeDirectory $Root
    Assert-SafeDirectory $RunDir
    Assert-SafeDirectory $ReportDir
    Assert-SafeDirectory $ScriptDir
    Assert-SafeDirectory (Join-Path $Root '.git')
    Assert-SafeFile (Join-Path $Root '.git\config')

    foreach ($name in @(
        'GIT_DIR',
        'GIT_WORK_TREE',
        'GIT_INDEX_FILE',
        'GIT_COMMON_DIR',
        'GIT_OBJECT_DIRECTORY',
        'GIT_ALTERNATE_OBJECT_DIRECTORIES',
        'GIT_CONFIG',
        'GIT_CONFIG_COUNT',
        'GIT_CONFIG_PARAMETERS'
    )) {
        Require (
            [string]::IsNullOrEmpty(
                [Environment]::GetEnvironmentVariable($name)
            )
        ) "UNEXPECTED_GIT_ENVIRONMENT: $name"
    }

    Require (
        -not (Test-Path -LiteralPath (
            Join-Path $Root '.git\objects\info\alternates'
        ))
    ) 'GIT_ALTERNATE_OBJECT_STORE_BLOCKED'

    Require (
        Test-Path -LiteralPath $GitExe -PathType Leaf
    ) 'EXPECTED_GIT_EXE_NOT_FOUND'

    $EmptyHooks = Join-Path $RunDir 'EmptyHooks'

    New-Item -ItemType Directory -Path $EmptyHooks | Out-Null
    Assert-SafeDirectory $EmptyHooks

    $sourceFile = Join-Path $ScriptDir 'r2a1_preflight.ps1'
    $manifestFile = Join-Path $ScriptDir 'SOURCE_MANIFEST.json'

    Assert-SafeFile $sourceFile
    Assert-SafeFile $manifestFile

    $manifest = Get-Content -LiteralPath $manifestFile -Raw |
        ConvertFrom-Json -AsHashtable

    $sourceHash = (
        Get-FileHash -LiteralPath $sourceFile -Algorithm SHA256
    ).Hash.ToLowerInvariant()

    Require ($sourceHash -ceq $manifest.sha256) 'SOURCE_HASH_MISMATCH'

    $Report.SOURCE_SHA256 = $sourceHash

    $Report.GIT_VERSION = Invoke-CJGit 'git_version' @('--version')
    $Report.POWERSHELL_VERSION = $PSVersionTable.PSVersion.ToString()

    $top = Invoke-CJGit 'repository_root' @(
        'rev-parse', '--show-toplevel'
    )

    Require (
        [IO.Path]::GetFullPath($top.Replace('/', '\')) -ieq $Root
    ) 'REPOSITORY_ROOT_MISMATCH'

    $branch = Invoke-CJGit 'branch' @('branch', '--show-current')
    Require ($branch -ceq 'main') 'LOCAL_BRANCH_NOT_MAIN'

    $origin = Invoke-CJGit 'origin' @('remote', 'get-url', 'origin')

    Require (
        $origin -cin @(
            'https://github.com/ccczzzh/CoupleJudge.git',
            'https://github.com/ccczzzh/CoupleJudge'
        )
    ) 'UNEXPECTED_ORIGIN_URL'

    $before = Invoke-CJGit 'head_before' @('rev-parse', 'HEAD')
    $Report.LOCAL_HEAD_BEFORE = $before

    Require (
        $before -cin @($PreviousMain, $Target)
    ) 'UNEXPECTED_LOCAL_HEAD'

    $index = Invoke-CJGit 'index_flags' @('ls-files', '-v')
    Require (
        $index -cnotmatch '(?m)^[a-zS] '
    ) 'HIDDEN_INDEX_STATE_BLOCKED'

    $status = Invoke-CJGit 'tracked_status_before' @(
        'status', '--porcelain=v1', '-uno'
    )

    Require ([string]::IsNullOrEmpty($status)) 'TRACKED_WORKTREE_DIRTY'

    $remote = Get-RemoteMain
    $Report.REMOTE_MAIN = $remote

    Require ($remote -ceq $Target) 'REMOTE_MAIN_MOVED'

    $null = Invoke-CJGit 'fetch_exact_commit' @(
        'fetch',
        '--no-tags',
        '--no-write-fetch-head',
        'origin',
        $Target
    )

    $targetType = Invoke-CJGit 'target_type' @(
        'cat-file', '-t', $Target
    )

    Require ($targetType -ceq 'commit') 'TARGET_NOT_COMMIT'

    $null = Invoke-CJGit 'ancestor_check' @(
        'merge-base', '--is-ancestor', $before, $Target
    )

    $ExpectedBlobs = [ordered]@{
        'AGENTS.md' = 'f416254d4d8add025fd9965a28a6bc423b480381'
        'TODOLIST.md' = 'e974c6ebdbc6c9ca5d8678f33fbf9beed3d080d8'
        'docs/LESSONS_LEARNED.md' = '90bc8b07e43cd35d08c51be8ac0f524dde9402dd'
        'docs/BASELINE_REGISTRY.json' = '8f9459952eb0d97e4f395eaa2a39c6df0e86cb99'
        'docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md' = 'ebbeaccf263826656178f5c85b8854c5325d5138'
        'docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md' = '41b7377a435d3cbf95fc3c3251b7a5955c3e7e76'
        'docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md' = 'ed854d226d7c014ee4145483c6e9f5e32db4686f'
        'docs/BTWN_V1_0_Daily_Handover_2026-12-01_FINAL.md' = '6317e4c3723002a6fcf7e069c34fc250c37a9391'
        'docs/INDEX.md' = 'a30bf6e08cd66d5d6e925960e1bb27b5e0f2a98c'
        'docs/BTWN_Docker_Collector_V1_1_Layered_Baseline_Contract.md' = '1e84db578908f5cbaee0cb9179a7b22b01a27e55'
    }

    foreach ($path in $ExpectedBlobs.Keys) {
        $actual = Invoke-CJGit 'target_blob' @(
            'rev-parse', "${Target}:$path"
        )

        Require (
            $actual -ceq $ExpectedBlobs[$path]
        ) "TARGET_BLOB_MISMATCH: $path"

        Assert-SafeFile (Join-Path $Root $path)
    }

    $attrArgs = @(
        'check-attr',
        '--cached',
        'filter',
        'working-tree-encoding',
        '--'
    ) + @($ExpectedBlobs.Keys)

    $attributes = Invoke-CJGit 'governance_attributes' $attrArgs

    foreach ($line in ($attributes -split '\r?\n')) {
        Require (
            $line -match ': (unspecified|unset)$'
        ) 'UNREVIEWED_GOVERNANCE_FILTER_OR_ENCODING'
    }

    if ($before -cne $Target) {
        $diff = Invoke-CJGit 'sync_scope' @(
            'diff',
            '--name-status',
            '--no-renames',
            $before,
            $Target
        )

        $expectedChanges = @(
            "M`tTODOLIST.md",
            "M`tdocs/BASELINE_REGISTRY.json",
            "M`tdocs/LESSONS_LEARNED.md"
        ) | Sort-Object

        $actualChanges = @($diff -split '\r?\n') | Sort-Object

        Require (
            ($actualChanges -join "`n") -ceq
            ($expectedChanges -join "`n")
        ) 'SYNC_SCOPE_NOT_GOVERNANCE_ONLY'

        $status = Invoke-CJGit 'status_before_merge' @(
            'status', '--porcelain=v1', '-uno'
        )

        Require (
            [string]::IsNullOrEmpty($status)
        ) 'WORKTREE_CHANGED_BEFORE_SYNC'

        Require (
            (Invoke-CJGit 'head_before_merge' @(
                'rev-parse', 'HEAD'
            )) -ceq $before
        ) 'LOCAL_HEAD_MOVED'

        Require (
            (Get-RemoteMain) -ceq $Target
        ) 'REMOTE_MAIN_MOVED_BEFORE_SYNC'

        $null = Invoke-CJGit 'ff_only_sync' @(
            'merge',
            '--ff-only',
            '--no-overwrite-ignore',
            '--no-autostash',
            '--no-edit',
            $Target
        )

        $Report.LOCAL_SYNC = 'FF_ONLY_EXECUTED'
    }
    else {
        $Report.LOCAL_SYNC = 'ALREADY_AT_TARGET'
    }

    $after = Invoke-CJGit 'head_after' @('rev-parse', 'HEAD')
    $Report.LOCAL_HEAD_AFTER = $after

    Require ($after -ceq $Target) 'POST_SYNC_HEAD_MISMATCH'

    $Report.GOVERNANCE_BLOBS = 'CHECKING'

    foreach ($path in $ExpectedBlobs.Keys) {
        $file = Join-Path $Root $path

        Assert-SafeFile $file

        $headBlob = Invoke-CJGit 'head_blob' @(
            'rev-parse', "HEAD:$path"
        )

        $worktreeBlob = Invoke-CJGit 'worktree_blob' @(
            'hash-object', "--path=$path", '--', $file
        )

        Require (
            ($headBlob -ceq $ExpectedBlobs[$path]) -and
            ($worktreeBlob -ceq $ExpectedBlobs[$path])
        ) "GOVERNANCE_READBACK_MISMATCH: $path"

        $BlobResults.Add([ordered]@{
            path = $path
            expected_blob = $ExpectedBlobs[$path]
            head_blob = $headBlob
            normalized_worktree_blob = $worktreeBlob
            raw_sha256 = (
                Get-FileHash -LiteralPath $file -Algorithm SHA256
            ).Hash.ToLowerInvariant()
            size = (Get-Item -LiteralPath $file).Length
            status = 'MATCH'
        })
    }

    $Report.GOVERNANCE_BLOBS = '10/10 MATCH'

    $llPath = Join-Path $Root 'docs\LESSONS_LEARNED.md'
    $registryPath = Join-Path $Root 'docs\BASELINE_REGISTRY.json'
    $standardPath = Join-Path $Root `
        'docs\standards\DEVELOPMENT_FILE_STORAGE_STANDARD.md'

    $ll = Get-Content -LiteralPath $llPath -Raw
    $standard = Get-Content -LiteralPath $standardPath -Raw

    $registry = Get-Content -LiteralPath $registryPath -Raw |
        ConvertFrom-Json -AsHashtable

    Require (
        $ll -match '(?m)^\*\*Version:\*\*\s*3\.65\s*$'
    ) 'LL_VERSION_MISMATCH'

    Require (
        $standard -match '(?m)^\*\*Version:\*\*\s*1\.9\s*$'
    ) 'STANDARD_VERSION_MISMATCH'

    Require (
        $registry.registry_id -ceq 'CJ-BASELINE-001'
    ) 'REGISTRY_ID_MISMATCH'

    Require (
        $registry.version -ceq '1.87'
    ) 'REGISTRY_VERSION_MISMATCH'

    Require (
        $registry.records.Count -eq 663
    ) 'REGISTRY_COUNT_MISMATCH'

    Require (
        $registry.scope.total_records -eq 663
    ) 'REGISTRY_DECLARED_COUNT_MISMATCH'

    foreach ($id in @('049', '050', '051', '052', '053')) {
        Require (
            $ll -match "(?m)^### CJ-LL-$id .*?\(OPEN\)"
        ) "OPEN_LL_RECORD_MISMATCH: $id"
    }

    $Report.LL_PRECHECK = 'DOCUMENTS_VERIFIED_3.65'
    $Report.BASELINE_PRECHECK = 'DOCUMENTS_VERIFIED_1.87_663'
    $Report.STANDARD_VERSION = '1.9'

    # Finite registry key selection only.
    # No historical artifact path is opened below.

    $SelectedKeys = @(
        'R1_1_INSPECT_FIELDS_REPORT',
        'R1_D4_REPORT',
        'R1_PREFLIGHT_REPORT',
        'R1_1_PREFLIGHT_REPORT',
        'R1_1_DIAG_REPORT',
        'R1_FAILED_FIXTURE_SCRIPT',
        'R1_D4_DEPENDENCY_PROBE_SCRIPT',
        'R1_D6_1_FAILED_A_REPORT',
        'CJ_L3_P2_ABC_R1_REPORT',
        'CJ_L3_P2_ABC_R1_OUTER_DISCREPANCY',
        'CJ_L3_P2_ABC_R1_TEST_STDOUT',
        'CJ_L3_P2_ABC_R1_TEST_STDERR',
        'CJ_L3_P2_ABC_R1_TEST_EXIT',
        'CJ_L3_P2_ABC_R1_SOURCE_MANIFEST',
        'CJ_L3_P2_ABC_R1_EVIDENCE_MANIFEST',
        'CJ_L3_P2_ABC_R1_EVIDENCE_ARCHIVE'
    )

    $ProposedAllowlist = foreach ($key in $SelectedKeys) {
        Require (
            $registry.records.Contains($key)
        ) "REGISTERED_KEY_MISSING: $key"

        $record = $registry.records[$key]

        Require (
            ([string]$record.value) -cmatch '^[0-9a-f]{64}$'
        ) "INVALID_REGISTERED_SHA256: $key"

        $path = [string]$record.object
        $size = $null

        if ($record.Contains('size')) {
            $size = $record.size
        }

        $disposition = 'PATH_UNRESOLVED'

        if (
            $path -match '^[A-Za-z]:' -or
            $path.StartsWith('\') -or
            $path -match ':'
        ) {
            $disposition = 'EXCLUDED_ABSOLUTE_OR_ADS'
        }
        elseif ($path -match '(^|[\\/])\.\.([\\/]|$)') {
            $disposition = 'EXCLUDED_TRAVERSAL'
        }
        elseif (
            $path -match '^Testing/(Reports|Runs|Scripts)/'
        ) {
            $disposition = 'REGISTERED_PATH_PENDING_REVIEW'
        }

        if (
            $key -eq 'R1_D6_1_FAILED_A_REPORT'
        ) {
            $disposition = 'EXCLUDED_F_DRIVE'
        }

        if (
            $key.StartsWith('CJ_L3_P2_ABC_R1_')
        ) {
            if ($disposition -eq 'REGISTERED_PATH_PENDING_REVIEW') {
                $disposition = 'HISTORICAL_PACKAGE_LOCATION_PENDING'
            }
        }

        [ordered]@{
            key = $key
            registered_object = $path
            expected_sha256 = $record.value
            registered_size = $size
            type = $record.type
            registry_status = $record.status
            source_refs = $record.source_refs
            disposition = $disposition
            file_access_authorized_by_this_plan = $false
            file_access_performed = $false
        }
    }

    Save-NewJson (
        Join-Path $ReportDir 'PROPOSED_EVIDENCE_ALLOWLIST.json'
    ) @($ProposedAllowlist)

    $Report.ALLOWLIST_STATUS = 'PROPOSED_16_KEYS_NO_FILE_ACCESS'
    $Report.ALLOWLIST_KEYS = @($SelectedKeys).Count

    $status = Invoke-CJGit 'tracked_status_after' @(
        'status', '--porcelain=v1', '-uno'
    )

    Require (
        [string]::IsNullOrEmpty($status)
    ) 'POST_SYNC_TRACKED_WORKTREE_DIRTY'

    Require (
        (Get-RemoteMain) -ceq $Target
    ) 'REMOTE_MAIN_MOVED_AFTER_SYNC'

    $finalSourceHash = (
        Get-FileHash -LiteralPath $sourceFile -Algorithm SHA256
    ).Hash.ToLowerInvariant()

    Require (
        $finalSourceHash -ceq $sourceHash
    ) 'SOURCE_CHANGED_DURING_RUN'

    $Report.SOURCE_INTEGRITY = 'MATCH'
    $Report.LOCAL_SYNC = 'PASS_SCOPED'
    $Report.GOVERNANCE_PRECHECK = 'LOCAL_DOCUMENT_BINDING_PASS_SCOPED'
    $Report.STATUS = 'PASS_SCOPED_AWAITING_REVIEW'
    $Report.NEXT_ACTION = 'REVIEW_ALLOWLIST_BEFORE_HISTORICAL_ACCESS'

    $ExitCode = 0
}
catch {
    $Report.STATUS = 'BLOCKED'
    $Report.LL_ERROR_RECORD = 'PENDING_SYNC'
    $Report.ERROR = $_.Exception.Message
    $Report.NEXT_ACTION = 'PRESERVE_FAILURE_REVIEW_BEFORE_RETRY'

    $ExitCode = 1
}
finally {
    $Report.GIT_CALLS = $GitCalls.Count
    $Report.SCRIPT_EXIT_CODE = $ExitCode

    Save-NewJson (
        Join-Path $RunDir 'GIT_CALLS.json'
    ) @($GitCalls.ToArray())

    Save-NewJson (
        Join-Path $ReportDir 'GOVERNANCE_BLOBS.json'
    ) @($BlobResults.ToArray())

    Save-NewJson (
        Join-Path $ReportDir 'FINAL_REPORT.json'
    ) $Report
}

$Report | ConvertTo-Json -Depth 10

exit $ExitCode