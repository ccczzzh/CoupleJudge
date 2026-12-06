
            param(
                [Parameter(Mandatory)]
                [string]$RunId,

                [Parameter(Mandatory)]
                [ValidateSet(
                    'Controller',
                    'Good',
                    'NoReport',
                    'Nonzero',
                    'WrongRun',
                    'FalsePass',
                    'Stderr',
                    'Sync'
                )]
                [string]$Mode,

                [Parameter(Mandatory)]
                [string]$SourceHash
            )

            $ErrorActionPreference = 'Stop'
            $PSNativeCommandUseErrorActionPreference = $false
            Set-StrictMode -Version Latest

            $Root = 'E:\Code\Unity Hub\Code\CoupleJudge'
            $Pwsh = 'C:\Program Files\PowerShell\7\pwsh.exe'
            $GitExe = 'C:\Program Files\Git\cmd\git.exe'

            $Target = 'bff149a4374b0ea3e0d1d678a9ef3cb2c0137b63'
            $OriginalPin = '1d3dbb63d88f4ce8c2c559178567f785d558199c'

            $AllowedHeads = @(
                '4cd0bf4866561021882f3c8f5a651b97ad7a50e0',
                '9e6cdd4e947f2334a7af193ce9718a0ddccf63bf',
                '3fab22b2b20257401dd9a6aff5183ad0d60e9422',
                $Target
            )

            if (
                $RunId -cnotmatch
                '^CJ_L3P2_R2A1_R2_[0-9]{8}_[0-9]{6}_[0-9a-f]{12}$'
            ) {
                throw 'INVALID_RUN_ID'
            }

            $ScriptDir = Join-Path $Root "Testing\Scripts\$RunId"
            $RunDir = Join-Path $Root "Testing\Runs\$RunId"
            $ReportDir = Join-Path $Root "Testing\Reports\$RunId"

            $SourceFile = Join-Path $ScriptDir 'r2a1_r2.ps1'

            function Need {
                param([bool]$Condition, [string]$Message)

                if (-not $Condition) {
                    throw $Message
                }
            }

            function Assert-Directory {
                param([string]$Path)

                $full = [IO.Path]::GetFullPath($Path)

                Need (
                    $full.StartsWith(
                        'E:\',
                        [StringComparison]::OrdinalIgnoreCase
                    )
                ) 'PATH_OUTSIDE_E_DRIVE'

                Need (
                    -not $full.Substring(3).Contains(':')
                ) 'ADS_PATH_BLOCKED'

                $current = 'E:\'

                $parts = $full.Substring(3).Split(
                    '\', [StringSplitOptions]::RemoveEmptyEntries
                )

                foreach ($part in @('') + $parts) {
                    if ($part) {
                        $current = Join-Path $current $part
                    }

                    $item = Get-Item -LiteralPath $current -Force

                    Need $item.PSIsContainer `
                        "EXPECTED_DIRECTORY: $current"

                    Need (
                        ($item.Attributes -band
                            [IO.FileAttributes]::ReparsePoint) -eq 0
                    ) "REPARSE_DIRECTORY_BLOCKED: $current"
                }
            }

            function Assert-File {
                param([string]$Path)

                Assert-Directory (
                    [IO.Path]::GetDirectoryName($Path)
                )

                $item = Get-Item -LiteralPath $Path -Force

                Need (
                    -not $item.PSIsContainer
                ) "EXPECTED_FILE: $Path"

                Need (
                    ($item.Attributes -band
                        [IO.FileAttributes]::ReparsePoint) -eq 0
                ) "REPARSE_FILE_BLOCKED: $Path"
            }

            function Assert-RelativePath {
                param([string]$Path)

                Need (
                    -not [string]::IsNullOrWhiteSpace($Path)
                ) 'EMPTY_PATH'

                Need (
                    -not [IO.Path]::IsPathRooted($Path)
                ) 'ABSOLUTE_PATH_BLOCKED'

                Need (
                    $Path -notmatch '[:\x00-\x1f]'
                ) 'INVALID_PATH_OR_ADS'

                foreach ($part in ($Path -split '[\\/]')) {
                    Need (
                        $part -ne '' -and
                        $part -ne '.' -and
                        $part -ne '..' -and
                        -not $part.EndsWith('.') -and
                        -not $part.EndsWith(' ')
                    ) "UNSAFE_PATH_COMPONENT: $Path"
                }
            }

            function Hash-File {
                param([string]$Path)

                Assert-File $Path

                return (
                    Get-FileHash -LiteralPath $Path -Algorithm SHA256
                ).Hash.ToLowerInvariant()
            }

            function New-Directory {
                param([string]$Path)

                Assert-Directory (
                    [IO.Path]::GetDirectoryName($Path)
                )

                Need (
                    -not (Test-Path -LiteralPath $Path)
                ) "DIRECTORY_ALREADY_EXISTS: $Path"

                New-Item -ItemType Directory -Path $Path | Out-Null

                Assert-Directory $Path
            }

            function Write-NewText {
                param(
                    [string]$Path,
                    [AllowEmptyString()]
                    [string]$Text
                )

                Assert-Directory (
                    [IO.Path]::GetDirectoryName($Path)
                )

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

                Assert-File $Path

                Need (
                    [IO.File]::ReadAllText($Path) -ceq $Text
                ) "FILE_WRITE_READBACK_MISMATCH: $Path"
            }

            function Write-NewJson {
                param([string]$Path, $Value)

                $json = ConvertTo-Json -InputObject $Value -Depth 40

                Write-NewText $Path $json
            }

            function Assert-JsonElement {
                param([System.Text.Json.JsonElement]$Element)

                if (
                    $Element.ValueKind -eq
                    [System.Text.Json.JsonValueKind]::Object
                ) {
                    $seen = [Collections.Generic.HashSet[string]]::new(
                        [StringComparer]::Ordinal
                    )

                    foreach ($property in $Element.EnumerateObject()) {
                        Need (
                            $seen.Add($property.Name)
                        ) 'JSON_DUPLICATE_KEY'

                        Assert-JsonElement $property.Value
                    }
                }
                elseif (
                    $Element.ValueKind -eq
                    [System.Text.Json.JsonValueKind]::Array
                ) {
                    foreach ($value in $Element.EnumerateArray()) {
                        Assert-JsonElement $value
                    }
                }
            }

            function Read-StrictJson {
                param([string]$Path)

                Assert-File $Path

                $text = [IO.File]::ReadAllText($Path)
                $document = [System.Text.Json.JsonDocument]::Parse($text)

                try {
                    Assert-JsonElement $document.RootElement
                }
                finally {
                    $document.Dispose()
                }

                return (
                    ConvertFrom-Json -InputObject $text -AsHashtable
                )
            }

            function Run-Process {
                param(
                    [string]$Executable,
                    [string[]]$Arguments,
                    [string]$LogDir,
                    [int]$TimeoutMs = 120000,
                    [AllowEmptyString()]
                    [string]$InputText = ''
                )

                Assert-Directory $LogDir

                $stdout = Join-Path $LogDir 'PROCESS.stdout'
                $stderr = Join-Path $LogDir 'PROCESS.stderr'

                $result = [ordered]@{
                    executable = $Executable
                    argv = @($Arguments)
                    started = $false
                    exit_code = $null
                    timed_out = $false
                    error = $null
                    stdout_path = $stdout
                    stderr_path = $stderr
                    stdout_bytes = $null
                    stderr_bytes = $null
                    duration_ms = 0
                }

                $process = $null
                $outStream = $null
                $errStream = $null

                $timer = [Diagnostics.Stopwatch]::StartNew()

                try {
                    $outStream = [IO.File]::Open(
                        $stdout,
                        [IO.FileMode]::CreateNew,
                        [IO.FileAccess]::Write,
                        [IO.FileShare]::Read
                    )

                    $errStream = [IO.File]::Open(
                        $stderr,
                        [IO.FileMode]::CreateNew,
                        [IO.FileAccess]::Write,
                        [IO.FileShare]::Read
                    )

                    $psi = [Diagnostics.ProcessStartInfo]::new()

                    $psi.FileName = $Executable
                    $psi.WorkingDirectory = $Root
                    $psi.UseShellExecute = $false
                    $psi.CreateNoWindow = $true
                    $psi.RedirectStandardOutput = $true
                    $psi.RedirectStandardError = $true

                    if ($InputText.Length -gt 0) {
                        $psi.RedirectStandardInput = $true
                        $psi.StandardInputEncoding =
                            [Text.UTF8Encoding]::new($false)
                    }

                    $psi.Environment['GIT_TERMINAL_PROMPT'] = '0'
                    $psi.Environment['GCM_INTERACTIVE'] = 'Never'
                    $psi.Environment['GIT_OPTIONAL_LOCKS'] = '0'
                    $psi.Environment['GIT_NO_REPLACE_OBJECTS'] = '1'

                    foreach ($argument in $Arguments) {
                        $psi.ArgumentList.Add($argument)
                    }

                    $process = [Diagnostics.Process]::new()
                    $process.StartInfo = $psi

                    if (-not $process.Start()) {
                        throw 'PROCESS_START_RETURNED_FALSE'
                    }

                    $result.started = $true

                    $outTask = $process.StandardOutput.BaseStream.CopyToAsync(
                        $outStream
                    )

                    $errTask = $process.StandardError.BaseStream.CopyToAsync(
                        $errStream
                    )

                    if ($InputText.Length -gt 0) {
                        $process.StandardInput.Write($InputText)
                        $process.StandardInput.Close()
                    }

                    if (-not $process.WaitForExit($TimeoutMs)) {
                        $result.timed_out = $true
                        $process.Kill($true)
                        $process.WaitForExit()
                    }

                    $null = $outTask.GetAwaiter().GetResult()
                    $null = $errTask.GetAwaiter().GetResult()

                    $result.exit_code = $process.ExitCode
                }
                catch {
                    $result.error = $_.Exception.Message

                    if ($result.started -and $null -ne $process) {
                        try {
                            if (-not $process.HasExited) {
                                $process.Kill($true)
                                $process.WaitForExit()
                            }

                            $result.exit_code = $process.ExitCode
                        }
                        catch {
                            $result.error +=
                                ' | PROCESS_CLEANUP_UNCONFIRMED'
                        }
                    }
                }
                finally {
                    $timer.Stop()

                    if ($null -ne $outStream) {
                        $outStream.Dispose()
                    }

                    if ($null -ne $errStream) {
                        $errStream.Dispose()
                    }

                    if ($null -ne $process) {
                        $process.Dispose()
                    }

                    $result.duration_ms = $timer.ElapsedMilliseconds

                    if (Test-Path -LiteralPath $stdout -PathType Leaf) {
                        $result.stdout_bytes = (
                            Get-Item -LiteralPath $stdout
                        ).Length
                    }

                    if (Test-Path -LiteralPath $stderr -PathType Leaf) {
                        $result.stderr_bytes = (
                            Get-Item -LiteralPath $stderr
                        ).Length
                    }

                    if (-not $result.started) {
                        $result.exit_code = $null
                    }
                }

                Write-NewJson (
                    Join-Path $LogDir 'PROCESS.json'
                ) $result

                return $result
            }

            function Test-Transaction {
                param(
                    $ProcessResult,
                    [string]$ExpectedMode,
                    [string]$ResultPath,
                    [string]$ExpectedStderr
                )

                if (-not $ProcessResult.started) {
                    return 'NOT_STARTED'
                }

                if ($ProcessResult.timed_out) {
                    return 'TIMEOUT'
                }

                if ($null -ne $ProcessResult.error) {
                    return 'PROCESS_ERROR'
                }

                if ($null -eq $ProcessResult.exit_code) {
                    return 'EXIT_CODE_MISSING'
                }

                if ($ProcessResult.exit_code -ne 0) {
                    return 'NONZERO_EXIT'
                }

                if (-not (
                    Test-Path -LiteralPath $ExpectedStderr -PathType Leaf
                )) {
                    return 'STDERR_MISSING'
                }

                Assert-File $ExpectedStderr

                if ((Get-Item -LiteralPath $ExpectedStderr).Length -ne 0) {
                    return 'STDERR_NOT_EMPTY'
                }

                if (-not (
                    Test-Path -LiteralPath `
                        $ProcessResult.stdout_path -PathType Leaf
                )) {
                    return 'STDOUT_MISSING'
                }

                if (-not (
                    Test-Path -LiteralPath $ResultPath -PathType Leaf
                )) {
                    return 'REPORT_MISSING'
                }

                try {
                    $report = Read-StrictJson $ResultPath

                    if (
                        $report.RUN_ID -cne $RunId -or
                        $report.MODE -cne $ExpectedMode
                    ) {
                        return 'REPORT_ID_MISMATCH'
                    }

                    if ($report.SOURCE_SHA256 -cne $SourceHash) {
                        return 'REPORT_SOURCE_MISMATCH'
                    }

                    if ($report.STATUS -cne 'PASS_SCOPED') {
                        return 'REPORT_STATUS_NOT_PASS'
                    }

                    Assert-File $ProcessResult.stdout_path

                    $saved = [IO.File]::ReadAllText($ResultPath)

                    $printed = [IO.File]::ReadAllText(
                        $ProcessResult.stdout_path
                    )

                    if ($saved -cne $printed) {
                        return 'REPORT_STDOUT_MISMATCH'
                    }

                    return 'PASS'
                }
                catch {
                    return 'REPORT_VALIDATION_ERROR'
                }
            }

            function Invoke-Child {
                param([string]$ChildMode)

                $caseDir = Join-Path $RunDir $ChildMode

                New-Directory $caseDir

                return (
                    Run-Process -Executable $Pwsh -Arguments @(
                        '-NoProfile',
                        '-NonInteractive',
                        '-File', $SourceFile,
                        '-RunId', $RunId,
                        '-Mode', $ChildMode,
                        '-SourceHash', $SourceHash
                    ) -LogDir $caseDir -TimeoutMs 600000
                )
            }

            function Publish-ChildReport {
                param(
                    [string]$CaseDir,
                    $Report,
                    [bool]$SaveReport = $true
                )

                $json = ConvertTo-Json -InputObject $Report -Depth 30

                if ($SaveReport) {
                    Write-NewText (
                        Join-Path $CaseDir 'RESULT.json'
                    ) $json
                }

                [Console]::Out.Write($json)
            }

            Assert-Directory $Root
            Assert-Directory $ScriptDir
            Assert-Directory $RunDir
            Assert-Directory $ReportDir

            Need (
                (Hash-File $SourceFile) -ceq $SourceHash
            ) 'SOURCE_HASH_MISMATCH'

            $manifest = Read-StrictJson (
                Join-Path $ScriptDir 'SOURCE_MANIFEST.json'
            )

            Need (
                $manifest.sha256 -ceq $SourceHash -and
                $manifest.run_id -ceq $RunId -and
                $manifest.size -eq (Get-Item -LiteralPath $SourceFile).Length
            ) 'SOURCE_MANIFEST_MISMATCH'

            Need (
                $PSVersionTable.PSVersion.ToString() -eq '7.6.10'
            ) 'UNEXPECTED_CHILD_POWERSHELL_VERSION'

            # Synthetic child modes.
            # These do not invoke Git.

            if ($Mode -notin @('Controller', 'Sync')) {
                $caseDir = Join-Path $RunDir $Mode

                Assert-Directory $caseDir

                $r = [ordered]@{
                    RUN_ID = $RunId
                    MODE = $Mode
                    SOURCE_SHA256 = $SourceHash
                    STATUS = 'PASS_SCOPED'
                }

                switch ($Mode) {
                    'Good' {
                        Publish-ChildReport $caseDir $r
                        exit 0
                    }

                    'NoReport' {
                        Publish-ChildReport $caseDir $r $false
                        exit 0
                    }

                    'Nonzero' {
                        Publish-ChildReport $caseDir $r
                        exit 23
                    }

                    'WrongRun' {
                        $r.RUN_ID = 'DELIBERATE_WRONG_RUN'
                        Publish-ChildReport $caseDir $r
                        exit 0
                    }

                    'FalsePass' {
                        $r.STATUS = 'BLOCKED'

                        Write-NewJson (
                            Join-Path $caseDir 'RESULT.json'
                        ) $r

                        $r.STATUS = 'PASS_SCOPED'

                        [Console]::Out.Write(
                            (ConvertTo-Json -InputObject $r -Depth 5)
                        )

                        exit 0
                    }

                    'Stderr' {
                        Publish-ChildReport $caseDir $r

                        [Console]::Error.Write(
                            'DELIBERATE_SYNTHETIC_STDERR'
                        )

                        exit 0
                    }
                }
            }

            # Actual synchronization worker.
            # Called only after synthetic acceptance.

            if ($Mode -eq 'Sync') {
                $CaseDir = Join-Path $RunDir 'Sync'

                Assert-Directory $CaseDir

                $GitCalls = [Collections.Generic.List[object]]::new()
                $Blobs = [Collections.Generic.List[object]]::new()

                $R = [ordered]@{
                    RUN_ID = $RunId
                    MODE = 'Sync'
                    SOURCE_SHA256 = $SourceHash
                    STATUS = 'BLOCKED'
                    MAIN_COMMIT_EXPECTED = $Target
                    ORIGINAL_TECHNICAL_BASELINE = $OriginalPin
                    LOCAL_HEAD_BEFORE = 'NOT_VERIFIED'
                    LOCAL_HEAD_AFTER = 'NOT_VERIFIED'
                    REMOTE_MAIN = 'NOT_VERIFIED'
                    LOCAL_SYNC = 'NOT_EXECUTED'
                    GOVERNANCE_BLOBS = '0/10'
                    LL_PRECHECK = 'PENDING'
                    BASELINE_PRECHECK = 'PENDING'
                    ALLOWLIST_STATUS = 'NOT_PREPARED'
                    BOUNDED_EVIDENCE_REVIEW = 'NOT_EXECUTED'
                    HISTORICAL_EVIDENCE_INTEGRITY = 'NOT_REVERIFIED'
                    LL_ERROR_RECORD = 'NO_NEW_ERROR'
                    LL_RETEST = 'NOT_EXECUTED'
                    BASELINE_UPDATE = 'NO_CHANGE'
                    SOURCE_INTEGRITY = 'PENDING'
                    ERROR = $null
                    RELEASE_GATE = 'V1_NO_GO'
                }

                function Git {
                    param(
                        [string]$Tag,
                        [string[]]$Arguments,
                        [AllowEmptyString()]
                        [string]$InputText = ''
                    )

                    $name = '{0:D3}_{1}' -f (
                        $GitCalls.Count + 1
                    ), $Tag

                    $dir = Join-Path $CaseDir $name

                    New-Directory $dir

                    $argv = @(
                        '--no-replace-objects',
                        '--no-optional-locks',
                        '-C', $Root,
                        '-c', 'core.fsmonitor=false',
                        '-c', "core.hooksPath=$EmptyHooks",
                        '-c', 'maintenance.auto=false',
                        '-c', 'gc.auto=0',
                        '-c', 'submodule.recurse=false',
                        '-c', 'fetch.recurseSubmodules=false',
                        '-c', 'merge.autoStash=false',
                        '-c', 'core.quotePath=false'
                    ) + $Arguments

                    $p = Run-Process `
                        -Executable $GitExe `
                        -Arguments $argv `
                        -LogDir $dir `
                        -InputText $InputText `
                        -TimeoutMs 120000

                    $GitCalls.Add([ordered]@{
                        tag = $Tag
                        evidence_directory = $dir
                        started = $p.started
                        exit_code = $p.exit_code
                        timed_out = $p.timed_out
                        stderr_bytes = $p.stderr_bytes
                        error = $p.error
                    })

                    Need (
                        $p.started -and
                        -not $p.timed_out -and
                        $null -eq $p.error -and
                        $null -ne $p.exit_code -and
                        $p.exit_code -eq 0
                    ) "GIT_TRANSACTION_FAILED: $Tag"

                    Assert-File $p.stdout_path

                    return [IO.File]::ReadAllText($p.stdout_path)
                }

                function Remote-Main {
                    $text = (
                        Git 'remote_main' @(
                            'ls-remote',
                            '--exit-code',
                            'origin',
                            'refs/heads/main'
                        )
                    ).Trim()

                    $match = [regex]::Match(
                        $text,
                        '^([0-9a-f]{40})[ \t]+refs/heads/main$'
                    )

                    Need $match.Success 'INVALID_REMOTE_RESPONSE'

                    return $match.Groups[1].Value
                }

                $workerExit = 1

                try {
                    Assert-Directory (Join-Path $Root '.git')
                    Assert-Directory (Join-Path $Root '.git\objects')
                    Assert-Directory (Join-Path $Root '.git\refs')

                    Assert-File (Join-Path $Root '.git\config')
                    Assert-File (Join-Path $Root '.git\index')

                    Need (
                        Test-Path -LiteralPath $GitExe -PathType Leaf
                    ) 'GIT_EXECUTABLE_NOT_FOUND'

                    foreach ($name in @(
                        'GIT_DIR',
                        'GIT_WORK_TREE',
                        'GIT_INDEX_FILE',
                        'GIT_COMMON_DIR',
                        'GIT_OBJECT_DIRECTORY',
                        'GIT_ALTERNATE_OBJECT_DIRECTORIES',
                        'GIT_CONFIG',
                        'GIT_CONFIG_GLOBAL',
                        'GIT_CONFIG_SYSTEM',
                        'GIT_CONFIG_COUNT',
                        'GIT_CONFIG_PARAMETERS',
                        'GIT_EXEC_PATH',
                        'GIT_NAMESPACE',
                        'GIT_REPLACE_REF_BASE',
                        'GIT_SSH_COMMAND'
                    )) {
                        Need (
                            [string]::IsNullOrEmpty(
                                [Environment]::GetEnvironmentVariable($name)
                            )
                        ) "UNEXPECTED_GIT_ENVIRONMENT: $name"
                    }

                    Need (
                        -not (Test-Path -LiteralPath (
                            Join-Path $Root '.git\objects\info\alternates'
                        ))
                    ) 'GIT_ALTERNATE_OBJECT_STORE_BLOCKED'

                    foreach ($name in @(
                        'MERGE_HEAD',
                        'CHERRY_PICK_HEAD',
                        'REVERT_HEAD',
                        'rebase-merge',
                        'rebase-apply',
                        'index.lock',
                        'HEAD.lock'
                    )) {
                        Need (
                            -not (Test-Path -LiteralPath (
                                Join-Path $Root ".git\$name"
                            ))
                        ) "ACTIVE_GIT_OPERATION: $name"
                    }

                    $EmptyHooks = Join-Path $CaseDir 'EmptyHooks'

                    New-Directory $EmptyHooks

                    $R.GIT_VERSION = (Git 'version' @('--version')).Trim()

                    $repo = (
                        Git 'repository_root' @(
                            'rev-parse', '--show-toplevel'
                        )
                    ).Trim()

                    Need (
                        [IO.Path]::GetFullPath(
                            $repo.Replace('/', '\')
                        ) -ieq $Root
                    ) 'REPOSITORY_ROOT_MISMATCH'

                    $gitDir = (
                        Git 'git_directory' @(
                            'rev-parse', '--absolute-git-dir'
                        )
                    ).Trim()

                    Need (
                        [IO.Path]::GetFullPath(
                            $gitDir.Replace('/', '\')
                        ) -ieq (Join-Path $Root '.git')
                    ) 'GIT_DIRECTORY_MISMATCH'

                    Need (
                        (Git 'branch' @(
                            'branch', '--show-current'
                        )).Trim() -ceq 'main'
                    ) 'LOCAL_BRANCH_NOT_MAIN'

                    $origin = (
                        Git 'origin' @('remote', 'get-url', 'origin')
                    ).Trim()

                    Need (
                        $origin -cin @(
                            'https://github.com/ccczzzh/CoupleJudge.git',
                            'https://github.com/ccczzzh/CoupleJudge'
                        )
                    ) 'UNEXPECTED_ORIGIN_URL'

                    $before = (
                        Git 'head_before' @('rev-parse', 'HEAD')
                    ).Trim()

                    $R.LOCAL_HEAD_BEFORE = $before

                    Need (
                        $before -cin $AllowedHeads
                    ) 'UNAPPROVED_LOCAL_HEAD'

                    $flags = Git 'index_flags' @('ls-files', '-v')

                    Need (
                        $flags -cnotmatch '(?m)^[a-zS] '
                    ) 'HIDDEN_INDEX_STATE_BLOCKED'

                    # Fixed Git index inventory, not a filesystem search.
                    # Reject symlinks, submodules and unmerged index rows.

                    $index = Git 'index_inventory' @(
                        'ls-files', '--stage', '-z'
                    )

                    $tracked = [Collections.Generic.List[string]]::new()

                    $seen = [Collections.Generic.HashSet[string]]::new(
                        [StringComparer]::OrdinalIgnoreCase
                    )

                    foreach ($entry in ($index -split "`0")) {
                        if ($entry.Length -eq 0) {
                            continue
                        }

                        $m = [regex]::Match(
                            $entry,
                            '^(100644|100755) [0-9a-f]{40} 0\t(.+)$'
                        )

                        Need $m.Success 'UNSAFE_INDEX_ENTRY'

                        $path = $m.Groups[2].Value

                        Assert-RelativePath $path

                        Need (
                            $seen.Add($path)
                        ) 'DUPLICATE_OR_CASE_COLLIDING_INDEX_PATH'

                        Assert-File (Join-Path $Root $path)

                        $tracked.Add($path)
                    }

                    Need (
                        $tracked.Count -gt 0
                    ) 'EMPTY_TRACKED_INVENTORY'

                    $R.TRACKED_PATHS_CHECKED = $tracked.Count

                    # Verify filters/encoding before native status/hash.
                    # Uses only the fixed tracked-index paths.

                    $attrInput = ($tracked.ToArray() -join "`0") + "`0"

                    $attrs = Git 'tracked_attributes' @(
                        'check-attr',
                        '--cached',
                        '-z',
                        '--stdin',
                        'filter',
                        'working-tree-encoding'
                    ) $attrInput

                    $attrFields = $attrs -split "`0"

                    Need (
                        $attrFields.Count -eq
                            (($tracked.Count * 6) + 1)
                    ) 'ATTRIBUTE_RESPONSE_COUNT_MISMATCH'

                    for ($i = 0; $i -lt ($attrFields.Count - 1); $i += 3) {
                        Need (
                            $attrFields[$i + 1] -cin @(
                                'filter',
                                'working-tree-encoding'
                            )
                        ) 'UNEXPECTED_ATTRIBUTE_NAME'

                        Need (
                            $attrFields[$i + 2] -cin @(
                                'unspecified',
                                'unset'
                            )
                        ) 'EXTERNAL_FILTER_OR_ENCODING_BLOCKED'
                    }

                    Need (
                        [string]::IsNullOrWhiteSpace(
                            (Git 'status_before' @(
                                'status', '--porcelain=v1', '-uno'
                            ))
                        )
                    ) 'TRACKED_WORKTREE_DIRTY'

                    $remote = Remote-Main
                    $R.REMOTE_MAIN = $remote

                    Need ($remote -ceq $Target) 'REMOTE_MAIN_MOVED'

                    $null = Git 'fetch_exact' @(
                        'fetch',
                        '--no-tags',
                        '--no-write-fetch-head',
                        'origin',
                        $Target
                    )

                    Need (
                        (Git 'target_type' @(
                            'cat-file', '-t', $Target
                        )).Trim() -ceq 'commit'
                    ) 'TARGET_NOT_COMMIT'

                    $null = Git 'ancestor_local' @(
                        'merge-base',
                        '--is-ancestor',
                        $before,
                        $Target
                    )

                    $null = Git 'ancestor_original_pin' @(
                        'merge-base',
                        '--is-ancestor',
                        $OriginalPin,
                        $Target
                    )

                    $ExpectedBlobs = [ordered]@{
                        'AGENTS.md' =
                            'f416254d4d8add025fd9965a28a6bc423b480381'

                        'TODOLIST.md' =
                            '84959951c1002a61b8b2d278d276816fab5a16f7'

                        'docs/LESSONS_LEARNED.md' =
                            '7fbf7d8734530e6809c3991a2799a9c643da640c'

                        'docs/BASELINE_REGISTRY.json' =
                            '8f9459952eb0d97e4f395eaa2a39c6df0e86cb99'

                        'docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md' =
                            'ebbeaccf263826656178f5c85b8854c5325d5138'

                        'docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md' =
                            '41b7377a435d3cbf95fc3c3251b7a5955c3e7e76'

                        'docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md' =
                            'ed854d226d7c014ee4145483c6e9f5e32db4686f'

                        'docs/BTWN_V1_0_Daily_Handover_2026-12-01_FINAL.md' =
                            '6317e4c3723002a6fcf7e069c34fc250c37a9391'

                        'docs/INDEX.md' =
                            'a30bf6e08cd66d5d6e925960e1bb27b5e0f2a98c'

                        'docs/BTWN_Docker_Collector_V1_1_Layered_Baseline_Contract.md' =
                            '1e84db578908f5cbaee0cb9179a7b22b01a27e55'
                    }

                    foreach ($path in $ExpectedBlobs.Keys) {
                        Need (
                            (Git 'target_blob' @(
                                'rev-parse', "${Target}:$path"
                            )).Trim() -ceq $ExpectedBlobs[$path]
                        ) "TARGET_BLOB_MISMATCH: $path"

                        Assert-File (Join-Path $Root $path)
                    }

                    if ($before -cne $Target) {
                        $diff = (
                            Git 'exact_sync_scope' @(
                                'diff',
                                '--name-status',
                                '--no-renames',
                                $before,
                                $Target
                            )
                        ).Trim()

                        $expected = @(
                            "M`tTODOLIST.md",
                            "M`tdocs/LESSONS_LEARNED.md"
                        )

                        if (
                            $before -ceq
                            '4cd0bf4866561021882f3c8f5a651b97ad7a50e0'
                        ) {
                            $expected += "M`tdocs/BASELINE_REGISTRY.json"
                        }

                        $actual = @(
                            $diff -split '\r?\n' | Sort-Object
                        )

                        $expected = @($expected | Sort-Object)

                        Need (
                            ($actual -join "`n") -ceq
                            ($expected -join "`n")
                        ) 'SYNC_SCOPE_NOT_EXACT_GOVERNANCE_ONLY'

                        Need (
                            [string]::IsNullOrWhiteSpace(
                                (Git 'status_before_merge' @(
                                    'status', '--porcelain=v1', '-uno'
                                ))
                            )
                        ) 'WORKTREE_CHANGED_BEFORE_SYNC'

                        Need (
                            (Git 'head_before_merge' @(
                                'rev-parse', 'HEAD'
                            )).Trim() -ceq $before
                        ) 'LOCAL_HEAD_MOVED'

                        Need (
                            (Remote-Main) -ceq $Target
                        ) 'REMOTE_MOVED_BEFORE_SYNC'

                        $R.LOCAL_SYNC = 'FF_ONLY_ATTEMPTED'

                        $null = Git 'fast_forward_only' @(
                            'merge',
                            '--ff-only',
                            '--no-overwrite-ignore',
                            '--no-autostash',
                            '--no-edit',
                            $Target
                        )

                        $R.LOCAL_SYNC = 'FF_ONLY_EXECUTED'
                    }
                    else {
                        $R.LOCAL_SYNC = 'ALREADY_AT_TARGET'
                    }

                    $after = (
                        Git 'head_after' @('rev-parse', 'HEAD')
                    ).Trim()

                    $R.LOCAL_HEAD_AFTER = $after

                    Need (
                        $after -ceq $Target
                    ) 'POST_SYNC_HEAD_MISMATCH'

                    foreach ($path in $ExpectedBlobs.Keys) {
                        $file = Join-Path $Root $path

                        Assert-File $file

                        $headBlob = (
                            Git 'head_blob' @(
                                'rev-parse', "HEAD:$path"
                            )
                        ).Trim()

                        $worktreeBlob = (
                            Git 'worktree_blob' @(
                                'hash-object',
                                "--path=$path",
                                '--',
                                $file
                            )
                        ).Trim()

                        Need (
                            $headBlob -ceq $ExpectedBlobs[$path] -and
                            $worktreeBlob -ceq $ExpectedBlobs[$path]
                        ) "GOVERNANCE_BLOB_MISMATCH: $path"

                        $Blobs.Add([ordered]@{
                            path = $path
                            expected_blob = $ExpectedBlobs[$path]
                            head_blob = $headBlob
                            normalized_worktree_blob = $worktreeBlob
                            raw_sha256 = Hash-File $file
                            size = (Get-Item -LiteralPath $file).Length
                            status = 'MATCH'
                        })

                        $R.GOVERNANCE_BLOBS =
                            "$($Blobs.Count)/10 MATCH"
                    }

                    $ll = [IO.File]::ReadAllText(
                        (Join-Path $Root 'docs\LESSONS_LEARNED.md')
                    )

                    $std = [IO.File]::ReadAllText(
                        (Join-Path $Root `
                            'docs\standards\DEVELOPMENT_FILE_STORAGE_STANDARD.md')
                    )

                    Need (
                        $ll -match '(?m)^\*\*Version:\*\*\s*3\.67\s*$'
                    ) 'LL_VERSION_MISMATCH'

                    Need (
                        $std -match '(?m)^\*\*Version:\*\*\s*1\.9\s*$'
                    ) 'STANDARD_VERSION_MISMATCH'

                    foreach ($id in @(
                        '049', '050', '051', '052', '053', '054'
                    )) {
                        Need (
                            $ll -match "(?m)^### CJ-LL-$id .*?\(OPEN\)"
                        ) "OPEN_LL_RECORD_MISSING: $id"
                    }

                    $registry = Read-StrictJson (
                        Join-Path $Root 'docs\BASELINE_REGISTRY.json'
                    )

                    Need (
                        $registry.registry_id -ceq 'CJ-BASELINE-001'
                    ) 'REGISTRY_ID_MISMATCH'

                    Need (
                        $registry.version -ceq '1.87'
                    ) 'REGISTRY_VERSION_MISMATCH'

                    Need (
                        $registry.records.Count -eq 663 -and
                        $registry.scope.total_records -eq 663
                    ) 'REGISTRY_COUNT_MISMATCH'

                    $R.LL_PRECHECK = 'PASS_SCOPED_DOCUMENT_BINDING_3.67'

                    $R.BASELINE_PRECHECK =
                        'PASS_SCOPED_DOCUMENT_BINDING_1.87_663'

                    # Proposed allowlist only.
                    # No historical artifact is opened.

                    $Keys = @(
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

                    $allowlist = foreach ($key in $Keys) {
                        Need (
                            $registry.records.Contains($key)
                        ) "REGISTERED_KEY_MISSING: $key"

                        $record = $registry.records[$key]

                        Need (
                            ([string]$record.value) -cmatch
                                '^[0-9a-f]{64}$'
                        ) "INVALID_REGISTERED_SHA256: $key"

                        $path = [string]$record.object

                        $size = $null

                        if ($record.Contains('size')) {
                            $size = $record.size
                        }

                        $disposition = 'PATH_UNRESOLVED'

                        if ($path -match '^[Ff]:') {
                            $disposition = 'EXCLUDED_F_DRIVE'
                        }
                        elseif (
                            [IO.Path]::IsPathRooted($path) -or
                            $path.Contains(':')
                        ) {
                            $disposition = 'EXCLUDED_ABSOLUTE_OR_ADS'
                        }
                        elseif (
                            $path -match '(^|[\\/])\.\.([\\/]|$)'
                        ) {
                            $disposition = 'EXCLUDED_TRAVERSAL'
                        }
                        elseif (
                            $path -match '^Testing/(Reports|Runs|Scripts)/'
                        ) {
                            $disposition =
                                'REGISTERED_PATH_PENDING_REVIEW'
                        }

                        if (
                            $key.StartsWith('CJ_L3_P2_ABC_R1_') -and
                            $disposition -eq
                                'REGISTERED_PATH_PENDING_REVIEW'
                        ) {
                            $disposition =
                                'HISTORICAL_PACKAGE_LOCATION_PENDING'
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
                            file_access_authorized = $false
                            file_access_performed = $false
                        }
                    }

                    Write-NewJson (
                        Join-Path $ReportDir `
                            'PROPOSED_EVIDENCE_ALLOWLIST.json'
                    ) @($allowlist)

                    $R.ALLOWLIST_STATUS =
                        'PROPOSED_16_KEYS_NO_FILE_ACCESS'

                    Need (
                        [string]::IsNullOrWhiteSpace(
                            (Git 'final_status' @(
                                'status', '--porcelain=v1', '-uno'
                            ))
                        )
                    ) 'POST_SYNC_TRACKED_WORKTREE_DIRTY'

                    Need (
                        (Git 'final_head' @(
                            'rev-parse', 'HEAD'
                        )).Trim() -ceq $Target
                    ) 'FINAL_LOCAL_HEAD_MOVED'

                    Need (
                        (Remote-Main) -ceq $Target
                    ) 'REMOTE_MOVED_AFTER_SYNC'

                    Need (
                        (Hash-File $SourceFile) -ceq $SourceHash
                    ) 'SOURCE_CHANGED_DURING_EXECUTION'

                    $R.SOURCE_INTEGRITY = 'MATCH'
                    $R.LOCAL_SYNC = 'PASS_SCOPED'
                    $R.STATUS = 'PASS_SCOPED'

                    $workerExit = 0
                }
                catch {
                    $R.STATUS = 'BLOCKED'
                    $R.ERROR = $_.Exception.Message
                    $R.LL_ERROR_RECORD = 'PENDING_SYNC'

                    $workerExit = 1
                }
                finally {
                    $R.GIT_CALLS = $GitCalls.Count

                    Write-NewJson (
                        Join-Path $ReportDir 'GOVERNANCE_BLOBS.json'
                    ) @($Blobs.ToArray())

                    Write-NewJson (
                        Join-Path $CaseDir 'GIT_CALLS.json'
                    ) @($GitCalls.ToArray())
                }

                Publish-ChildReport $CaseDir $R

                exit $workerExit
            }

            # Controller.
            # Runs all synthetic gates before the actual Sync child.

            $Tests = [Collections.Generic.List[object]]::new()

            $F = [ordered]@{
                RUN_ID = $RunId
                FINAL_GATE = 'BLOCKED'
                MAIN_COMMIT_EXPECTED = $Target
                ORIGINAL_TECHNICAL_BASELINE = $OriginalPin
                POWERSHELL_VERSION = $PSVersionTable.PSVersion.ToString()
                SOURCE_SHA256 = $SourceHash
                SOURCE_INTEGRITY = 'PENDING'
                SYNTHETIC_TESTS_PLANNED = 9
                SYNTHETIC_TESTS_EXECUTED = 0
                SYNTHETIC_TESTS_PASSED = 0
                SYNTHETIC_TESTS_FAILED = 0
                LOCAL_SYNC = 'NOT_EXECUTED'
                SYNC_CHILD_STARTED = $false
                SYNC_CHILD_EXIT_CODE = $null
                SYNC_CHILD_STDERR_BYTES = $null
                GOVERNANCE_BLOBS = 'NOT_VERIFIED'
                LL_PRECHECK = 'PENDING'
                LL_ERROR_RECORD = 'NO_NEW_ERROR'
                LL_RETEST = 'NOT_EXECUTED'
                BASELINE_PRECHECK = 'PENDING'
                BASELINE_UPDATE = 'NO_CHANGE'
                ALLOWLIST_STATUS = 'NOT_PREPARED'
                BOUNDED_EVIDENCE_REVIEW = 'NOT_EXECUTED'
                HISTORICAL_IDENTITY_STATUS = '17/17 INHERITED_SCOPED'
                HISTORICAL_UNKNOWN_STATUS = '0/8 INHERITED'
                HISTORICAL_EVIDENCE_INTEGRITY = 'NOT_REVERIFIED'
                CJ_LL_049 = 'OPEN_UNKNOWN'
                CJ_LL_052 = 'OPEN'
                CJ_LL_054 = 'OPEN'
                R2_TECHNICAL_OFFLINE_TESTS = 0
                OUTER_INTERACTIVE_PROCESS_EXIT = 'NOT_MEASURED'
                DOCKER_CALLS = 0
                DATABASE_CALLS = 0
                F_DRIVE_DIRECT_OPERATIONS = 0
                BUSINESS_SOURCE_MERGE = 'NO'
                OPERATIONAL_BASELINE_APPROVED = 'NO'
                P2_D_APPROVAL_READY = 'NO'
                RELEASE_GATE = 'V1_NO_GO'
                NEXT_ACTION = 'REVIEW_FAILURE_BEFORE_RETRY'
                ERROR = $null
            }

            function Record-Test {
                param(
                    [string]$Name,
                    [string]$Expected,
                    [string]$Actual
                )

                $ok = $Expected -ceq $Actual

                $Tests.Add([ordered]@{
                    name = $Name
                    expected = $Expected
                    actual = $Actual
                    status = if ($ok) { 'PASS' } else { 'FAIL' }
                })

                Need $ok "SYNTHETIC_TEST_FAILED: $Name"
            }

            try {
                $ExpectedCases = [ordered]@{
                    Good = 'PASS'
                    NoReport = 'REPORT_MISSING'
                    Nonzero = 'NONZERO_EXIT'
                    WrongRun = 'REPORT_ID_MISMATCH'
                    FalsePass = 'REPORT_STATUS_NOT_PASS'
                    Stderr = 'STDERR_NOT_EMPTY'
                }

                $GoodProcess = $null

                foreach ($case in $ExpectedCases.Keys) {
                    $p = Invoke-Child $case

                    $reportPath = Join-Path $RunDir "$case\RESULT.json"

                    $actual = Test-Transaction `
                        $p $case $reportPath $p.stderr_path

                    Record-Test $case $ExpectedCases[$case] $actual

                    if ($case -eq 'Good') {
                        $GoodProcess = $p
                    }
                }

                $failureDir = Join-Path $RunDir 'StartFailure'

                New-Directory $failureDir

                $missingExe = Join-Path $failureDir 'absent_executable.exe'

                Need (
                    -not (Test-Path -LiteralPath $missingExe)
                ) 'INVALID_START_FAILURE_FIXTURE'

                $p = Run-Process `
                    -Executable $missingExe `
                    -Arguments @() `
                    -LogDir $failureDir `
                    -TimeoutMs 5000

                $actual = Test-Transaction `
                    $p 'Good' `
                    (Join-Path $failureDir 'RESULT.json') `
                    $p.stderr_path

                Record-Test `
                    'DeliberateStartFailure' 'NOT_STARTED' $actual

                $missingStream = Join-Path $failureDir 'absent.stderr'

                $actual = Test-Transaction `
                    $GoodProcess 'Good' `
                    (Join-Path $RunDir 'Good\RESULT.json') `
                    $missingStream

                Record-Test `
                    'MissingStderr' 'STDERR_MISSING' $actual

                $stale = @{
                    started = $false
                    exit_code = 0
                }

                $actual = Test-Transaction `
                    $stale 'Good' `
                    (Join-Path $RunDir 'Good\RESULT.json') `
                    $GoodProcess.stderr_path

                Record-Test `
                    'StaleExitZero' 'NOT_STARTED' $actual

                Need (
                    $Tests.Count -eq 9
                ) 'SYNTHETIC_TEST_COUNT_MISMATCH'

                Write-NewJson (
                    Join-Path $ReportDir 'SYNTHETIC_TESTS.json'
                ) @($Tests.ToArray())

                $F.LL_RETEST =
                    'SYNTHETIC_LAUNCHER_PASS_SCOPED'

                # The real worker cannot start before all 9 gates pass.

                $F.LOCAL_SYNC = 'ATTEMPT_PENDING_CHILD_RESULT'

                $sync = Invoke-Child 'Sync'

                $F.SYNC_CHILD_STARTED = $sync.started
                $F.SYNC_CHILD_EXIT_CODE = $sync.exit_code
                $F.SYNC_CHILD_STDERR_BYTES = $sync.stderr_bytes

                $syncReport = Join-Path $RunDir 'Sync\RESULT.json'

                if (-not $sync.started) {
                    $F.LOCAL_SYNC = 'NOT_EXECUTED_CHILD_NOT_STARTED'
                }
                else {
                    $F.LOCAL_SYNC = 'UNKNOWN_PENDING_VALIDATED_REPORT'
                }

                $gate = Test-Transaction `
                    $sync 'Sync' $syncReport $sync.stderr_path

                $F.SYNC_TRANSACTION_GATE = $gate

                Need ($gate -ceq 'PASS') "SYNC_GATE_FAILED: $gate"

                $r = Read-StrictJson $syncReport

                Need (
                    $r.LOCAL_SYNC -ceq 'PASS_SCOPED' -and
                    $r.LOCAL_HEAD_AFTER -ceq $Target -and
                    $r.REMOTE_MAIN -ceq $Target -and
                    $r.GOVERNANCE_BLOBS -ceq '10/10 MATCH' -and
                    $r.ALLOWLIST_STATUS -ceq
                        'PROPOSED_16_KEYS_NO_FILE_ACCESS'
                ) 'SYNC_REPORT_ACCEPTANCE_FIELDS_MISMATCH'

                Need (
                    (Hash-File $SourceFile) -ceq $SourceHash
                ) 'FINAL_SOURCE_HASH_MISMATCH'

                $F.SOURCE_INTEGRITY = 'MATCH'
                $F.LOCAL_SYNC = $r.LOCAL_SYNC
                $F.LOCAL_HEAD_BEFORE = $r.LOCAL_HEAD_BEFORE
                $F.LOCAL_HEAD_AFTER = $r.LOCAL_HEAD_AFTER
                $F.REMOTE_MAIN = $r.REMOTE_MAIN
                $F.GOVERNANCE_BLOBS = $r.GOVERNANCE_BLOBS
                $F.LL_PRECHECK = $r.LL_PRECHECK
                $F.BASELINE_PRECHECK = $r.BASELINE_PRECHECK
                $F.ALLOWLIST_STATUS = $r.ALLOWLIST_STATUS
                $F.GIT_CALLS = $r.GIT_CALLS

                $F.SYNC_REPORT_SHA256 = Hash-File $syncReport

                $F.FINAL_GATE =
                    'PASS_SCOPED_AWAITING_INDEPENDENT_REVIEW'

                $F.NEXT_ACTION =
                    'REVIEW_PREFLIGHT_AND_ALLOWLIST_BEFORE_HISTORY_ACCESS'
            }
            catch {
                $F.FINAL_GATE = 'BLOCKED'
                $F.ERROR = $_.Exception.Message
                $F.LL_ERROR_RECORD = 'PENDING_SYNC'

                if (-not (
                    Test-Path -LiteralPath (
                        Join-Path $ReportDir 'SYNTHETIC_TESTS.json'
                    )
                )) {
                    Write-NewJson (
                        Join-Path $ReportDir 'SYNTHETIC_TESTS.json'
                    ) @($Tests.ToArray())
                }
            }
            finally {
                $F.SYNTHETIC_TESTS_EXECUTED = $Tests.Count

                $F.SYNTHETIC_TESTS_PASSED = @(
                    $Tests | Where-Object { $_.status -eq 'PASS' }
                ).Count

                $F.SYNTHETIC_TESTS_FAILED = @(
                    $Tests | Where-Object { $_.status -eq 'FAIL' }
                ).Count

                $F.SYNTHETIC_TESTS_NOT_EXECUTED =
                    9 - $Tests.Count
            }

            $finalPath = Join-Path $ReportDir 'FINAL_REPORT.json'

            Write-NewJson $finalPath $F

            return [pscustomobject]@{
                report_path = $finalPath
                report_sha256 = Hash-File $finalPath
            }
        