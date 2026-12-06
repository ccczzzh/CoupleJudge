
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
'BlockedReport',
'WrongBlockedReport',
                    'Sync'
                )]
                [string]$Mode,

                [Parameter(Mandatory)]
                [string]$SourceHash,

[string]$DependencyHash = '',

[string]$SyntheticHash = ''
            )

            $ErrorActionPreference = 'Stop'
            $PSNativeCommandUseErrorActionPreference = $false
            Set-StrictMode -Version Latest

            $Root = 'E:\Code\Unity Hub\Code\CoupleJudge'
            $Pwsh = 'C:\Program Files\PowerShell\7\pwsh.exe'
            $GitExe = 'D:\Program Files\Git\cmd\git.exe'

            $Target = 'ace3b6557f4ab0919fbbd88a76fafbba90c9a04b'
            $OriginalPin = '1d3dbb63d88f4ce8c2c559178567f785d558199c'

            $AllowedHeads = @(
                '4cd0bf4866561021882f3c8f5a651b97ad7a50e0',
                '9e6cdd4e947f2334a7af193ce9718a0ddccf63bf',
                '3fab22b2b20257401dd9a6aff5183ad0d60e9422',
                'bff149a4374b0ea3e0d1d678a9ef3cb2c0137b63',
                $Target
            )

            if (
                $RunId -cnotmatch
                '^CJ_L3P2_R2A1_R3_[0-9]{8}_[0-9]{6}_[0-9a-f]{12}$'
            ) {
                throw 'INVALID_RUN_ID'
            }

            $ScriptDir = Join-Path $Root "Testing\Scripts\$RunId"
            $RunDir = Join-Path $Root "Testing\Runs\$RunId"
            $ReportDir = Join-Path $Root "Testing\Reports\$RunId"

            $SourceFile = Join-Path $ScriptDir 'r2a1_r3.ps1'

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

            function Get-CJDependencyIdentity {
    param(
        [ValidateSet('PowerShell', 'Git')]
        [string]$Kind
    )

    if ($Kind -eq 'PowerShell') {
        $path = 'C:\Program Files\PowerShell\7\pwsh.exe'
    }
    else {
        $path = 'D:\Program Files\Git\cmd\git.exe'
    }

    Need (
        [IO.Path]::GetFullPath($path) -ieq $path
    ) 'DEPENDENCY_PATH_NOT_CANONICAL'

    Need (
        -not $path.Substring(3).Contains(':')
    ) 'DEPENDENCY_ADS_BLOCKED'

    $current = $path.Substring(0, 3)

    $item = Get-Item -LiteralPath $current -Force

    Need (
        ($item.Attributes -band
            [IO.FileAttributes]::ReparsePoint) -eq 0
    ) 'DEPENDENCY_ROOT_REPARSE_BLOCKED'

    foreach ($part in $path.Substring(3).Split('\')) {
        Need $item.PSIsContainer `
            'DEPENDENCY_PARENT_NOT_DIRECTORY'

        $current = Join-Path $current $part

        $item = Get-Item -LiteralPath $current -Force

        Need (
            ($item.Attributes -band
                [IO.FileAttributes]::ReparsePoint) -eq 0
        ) "DEPENDENCY_REPARSE_BLOCKED: $current"
    }

    Need (
        -not $item.PSIsContainer
    ) 'DEPENDENCY_NOT_FILE'

    Need (
        $item.FullName -ieq $path
    ) 'DEPENDENCY_RESOLVED_PATH_MISMATCH'

    $v = $item.VersionInfo

    $version = '{0}.{1}.{2}.{3}' -f `
        $v.FileMajorPart, `
        $v.FileMinorPart, `
        $v.FileBuildPart, `
        $v.FilePrivatePart

    $sha256 = (
        Get-FileHash -LiteralPath $path -Algorithm SHA256
    ).Hash.ToLowerInvariant()

    Need (
        $sha256 -cmatch '^[0-9a-f]{64}$'
    ) 'DEPENDENCY_HASH_INVALID'

    return [ordered]@{
        kind = $Kind
        path = $path
        version = $version
        size = $item.Length
        sha256 = $sha256
    }
}

function Test-CJIdentity {
    param($Actual, $Expected)

    if ($Actual.path -ine $Expected.path) {
        return 'PATH_MISMATCH'
    }

    if ($Actual.version -cne $Expected.version) {
        return 'VERSION_MISMATCH'
    }

    if ($Actual.sha256 -cne $Expected.sha256) {
        return 'HASH_MISMATCH'
    }

    if ($Actual.size -ne $Expected.size) {
        return 'SIZE_MISMATCH'
    }

    return 'PASS'
}

function Assert-CJDependency {
    param(
        [ValidateSet('PowerShell', 'Git')]
        [string]$Kind
    )

    $actual = Get-CJDependencyIdentity $Kind

    $gate = Test-CJIdentity `
        $actual `
        $DependencyPins[$Kind]

    Need (
        $gate -ceq 'PASS'
    ) "DEPENDENCY_IDENTITY_CHANGED: $Kind / $gate"
}

function Read-CJFailedReport {
    param(
        $ProcessResult,
        [string]$ExpectedMode,
        [string]$ResultPath
    )

    $answer = [ordered]@{
        verified = $false
        reason = 'UNVERIFIED'
        report = $null
        sha256 = $null
    }

    try {
        if (
            -not $ProcessResult.started -or
            $ProcessResult.timed_out -or
            $null -ne $ProcessResult.error -or
            $null -eq $ProcessResult.exit_code -or
            $ProcessResult.exit_code -eq 0
        ) {
            $answer.reason = 'PROCESS_NOT_VALID_FAILED_TRANSACTION'
            return $answer
        }

        if (-not (
            Test-Path -LiteralPath $ResultPath -PathType Leaf
        )) {
            $answer.reason = 'REPORT_MISSING'
            return $answer
        }

        Assert-File $ResultPath
        Assert-File $ProcessResult.stdout_path
        Assert-File $ProcessResult.stderr_path

        if (
            $ProcessResult.stderr_bytes -ne 0 -or
            (Get-Item -LiteralPath `
                $ProcessResult.stderr_path).Length -ne 0
        ) {
            $answer.reason = 'STDERR_NOT_EMPTY'
            return $answer
        }

        if (
            (Get-Item -LiteralPath `
                $ProcessResult.stdout_path).Length `
                -ne $ProcessResult.stdout_bytes
        ) {
            $answer.reason = 'STDOUT_SIZE_MISMATCH'
            return $answer
        }

        $reportHash = Hash-File $ResultPath

        if (
            $reportHash -cne
                (Hash-File $ProcessResult.stdout_path)
        ) {
            $answer.reason = 'REPORT_STDOUT_MISMATCH'
            return $answer
        }

        $report = Read-StrictJson $ResultPath

        if (
            $report.RUN_ID -cne $RunId -or
            $report.MODE -cne $ExpectedMode -or
            $report.SOURCE_SHA256 -cne $SourceHash
        ) {
            $answer.reason = 'REPORT_ID_MISMATCH'
            return $answer
        }

        if ($report.STATUS -cne 'BLOCKED') {
            $answer.reason = 'REPORT_STATUS_NOT_BLOCKED'
            return $answer
        }

        if (
            -not $report.Contains('ERROR') -or
            -not $report.Contains('FAILURE_STAGE') -or
            [string]::IsNullOrWhiteSpace(
                [string]$report.ERROR
            ) -or
            [string]::IsNullOrWhiteSpace(
                [string]$report.FAILURE_STAGE
            )
        ) {
            $answer.reason = 'FAILURE_FIELDS_MISSING'
            return $answer
        }

        if (
            (Hash-File $ResultPath) -cne $reportHash
        ) {
            $answer.reason = 'REPORT_CHANGED_DURING_READ'
            return $answer
        }

        if ($ExpectedMode -eq 'Sync') {
            foreach ($key in @(
                'LOCAL_SYNC',
                'GOVERNANCE_BLOBS',
                'LOCAL_HEAD_BEFORE',
                'LOCAL_HEAD_AFTER',
                'REMOTE_MAIN',
                'GIT_CALLS',
                'ALLOWLIST_STATUS'
            )) {
                if (-not $report.Contains($key)) {
                    $answer.reason = 'SYNC_FAILURE_FIELDS_MISSING'
                    return $answer
                }
            }

            if (
                $report.GIT_CALLS -isnot [int] -and
                $report.GIT_CALLS -isnot [long]
            ) {
                $answer.reason = 'INVALID_GIT_CALL_COUNT'
                return $answer
            }

            if ($report.GIT_CALLS -lt 0) {
                $answer.reason = 'INVALID_GIT_CALL_COUNT'
                return $answer
            }
        }

        $answer.verified = $true
        $answer.reason = 'VERIFIED_FAILURE_DIAGNOSTIC'
        $answer.report = $report
        $answer.sha256 = $reportHash
    }
    catch {
        $answer.reason = 'FAILURE_REPORT_VALIDATION_ERROR'
    }

    return $answer
}

function Invoke-Child {
    param([string]$ChildMode)

    Assert-CJDependency 'PowerShell'

    $caseDir = Join-Path $RunDir $ChildMode

    New-Directory $caseDir

    $result = Run-Process `
        -Executable $Pwsh `
        -Arguments @(
            '-NoProfile',
            '-NonInteractive',
            '-File', $SourceFile,
            '-RunId', $RunId,
            '-Mode', $ChildMode,
            '-SourceHash', $SourceHash,
            '-DependencyHash', $DependencyHash,
            '-SyntheticHash', $SyntheticHash
        ) `
        -LogDir $caseDir `
        -TimeoutMs 600000

    Assert-CJDependency 'PowerShell'

    return $result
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

            if ($Mode -ne 'Controller') {
    $dependencyFile = Join-Path $ScriptDir 'DEPENDENCIES.json'

    Need (
        $DependencyHash -cmatch '^[0-9a-f]{64}$' -and
        (Hash-File $dependencyFile) -ceq $DependencyHash
    ) 'DEPENDENCY_MANIFEST_HASH_MISMATCH'

    $DependencyPins = Read-StrictJson $dependencyFile

    Need (
        $DependencyPins.PowerShell.path -ieq $Pwsh -and
        $DependencyPins.Git.path -ieq $GitExe
    ) 'DEPENDENCY_MANIFEST_PATH_MISMATCH'

    Need (
        $DependencyPins.Git.version -ceq '2.55.0.4'
    ) 'DEPENDENCY_GIT_FILE_VERSION_MISMATCH'

    Need (
        $DependencyPins.GitRuntime -cmatch
            '^git version 2\.55\.0(?:\.windows\.4)?$'
    ) 'DEPENDENCY_GIT_RUNTIME_VERSION_MISMATCH'

    Assert-CJDependency 'PowerShell'
    Assert-CJDependency 'Git'
}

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
    'BlockedReport' {
        $r.STATUS = 'BLOCKED'
        $r.ERROR = 'DELIBERATE_SYNTHETIC_FAILURE'
        $r.FAILURE_STAGE = 'SYNTHETIC_STAGE'

        Publish-ChildReport $caseDir $r
        exit 23
    }

    'WrongBlockedReport' {
        $r.RUN_ID = 'DELIBERATE_WRONG_RUN'
        $r.STATUS = 'BLOCKED'
        $r.ERROR = 'DELIBERATE_SYNTHETIC_FAILURE'
        $r.FAILURE_STAGE = 'SYNTHETIC_STAGE'

        Publish-ChildReport $caseDir $r
        exit 23
    }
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
FAILURE_STAGE = 'INITIAL_PRECHECK'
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

                    $R.FAILURE_STAGE = $Tag

Assert-CJDependency 'Git'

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

Assert-CJDependency 'Git'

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
                    $R.FAILURE_STAGE = 'SYNTHETIC_GATE'

$testPath = Join-Path $ReportDir 'SYNTHETIC_TESTS.json'

Need (
    $SyntheticHash -cmatch '^[0-9a-f]{64}$' -and
    (Hash-File $testPath) -ceq $SyntheticHash
) 'SYNTHETIC_REPORT_HASH_MISMATCH'

$tests = @(Read-StrictJson $testPath)

$expectedNames = @(
    'DependencyPowerShell',
    'DependencyGit',
    'DependencyWrongPath',
    'DependencyWrongVersion',
    'DependencyHashDrift',
    'Good',
    'NoReport',
    'Nonzero',
    'WrongRun',
    'FalsePass',
    'Stderr',
    'DeliberateStartFailure',
    'MissingStderr',
    'StaleExitZero',
    'FailureDiagnosticVerified',
    'FailureRemainsRejected',
    'FailureWrongRunRejected',
    'FailureMissingReportRejected',
    'FailureFalsePassRejected'
)

Need (
    $tests.Count -eq 19
) 'SYNTHETIC_REPORT_COUNT_MISMATCH'

foreach ($testName in $expectedNames) {
    $rows = @(
        $tests | Where-Object {
            $_.name -ceq $testName
        }
    )

    Need (
        $rows.Count -eq 1
    ) "SYNTHETIC_TEST_ID_MISMATCH: $testName"

    Need (
        $rows[0].status -ceq 'PASS' -and
        $rows[0].expected -ceq $rows[0].actual
    ) "SYNTHETIC_TEST_NOT_ACCEPTED: $testName"
}

$R.FAILURE_STAGE = 'DEPENDENCY_PRECHECK'

Assert-CJDependency 'PowerShell'
Assert-CJDependency 'Git'

$R.FAILURE_STAGE = 'REPOSITORY_PRECHECK'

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

Need (
    $R.GIT_VERSION -ceq $DependencyPins.GitRuntime
) 'GIT_RUNTIME_VERSION_CHANGED'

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
                            'ece26864fb30031e5ffe3da218a4b6372f20316b'

                        'docs/LESSONS_LEARNED.md' =
                            '9921b907dcfe7f6c67d1533d5d9d72c7c65980d6'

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
                        $ll -match '(?m)^\*\*Version:\*\*\s*3\.68\s*$'
                    ) 'LL_VERSION_MISMATCH'

                    Need (
                        $std -match '(?m)^\*\*Version:\*\*\s*1\.9\s*$'
                    ) 'STANDARD_VERSION_MISMATCH'

                    foreach ($id in @(
                        '049', '050', '051', '052', '053', '054', '055'
                    )) {
                        Need (
                            $ll -match "(?m)^### CJ-LL-$id .*?\(OPEN\)"
                        ) "OPEN_LL_RECORD_MISSING: $id"
                    }

                    $R.FAILURE_STAGE = 'REGISTRY_VALIDATION'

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

                    $R.LL_PRECHECK = 'PASS_SCOPED_DOCUMENT_BINDING_3.68'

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

                    $R.FAILURE_STAGE = 'ALLOWLIST_METADATA'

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

                    $R.FAILURE_STAGE = 'FINAL_INTEGRITY'

Assert-CJDependency 'PowerShell'
Assert-CJDependency 'Git'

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
                SYNTHETIC_TESTS_PLANNED = 19
DEPENDENCY_STATUS = 'NOT_CHECKED'
DEPENDENCY_MANIFEST_SHA256 = $null
POWERSHELL_SHA256 = $null
GIT_SHA256 = $null
GIT_FILE_VERSION = 'NOT_VERIFIED'
GIT_RUNTIME_VERSION = 'NOT_VERIFIED'
GIT_VERSION_PROBE_ATTEMPTS = 0
GIT_VERSION_PROBE_STARTED = $false
GIT_VERSION_PROBE_EXIT = $null
GIT_CALLS = 'NOT_EXECUTED'
SYNC_PRIMARY_ERROR = 'NOT_AVAILABLE'
SYNC_FAILURE_STAGE = 'NOT_AVAILABLE'
SYNC_FAILED_REPORT_VALIDATION = 'NOT_EXECUTED'
SYNC_FAILED_REPORT_SHA256 = $null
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
CJ_LL_055 = 'OPEN'
LL_VERSION = '3.68'
REGISTRY_VERSION = '1.87'
REGISTRY_RECORDS = 663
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
                $F.DEPENDENCY_STATUS = 'CHECKING'

$DependencyPins = [ordered]@{
    PowerShell = Get-CJDependencyIdentity 'PowerShell'
    Git = Get-CJDependencyIdentity 'Git'
}

$F.POWERSHELL_SHA256 = $DependencyPins.PowerShell.sha256
$F.GIT_SHA256 = $DependencyPins.Git.sha256
$F.GIT_FILE_VERSION = $DependencyPins.Git.version

Write-NewJson (
    Join-Path $ReportDir 'DEPENDENCY_FILE_IDENTITIES.json'
) $DependencyPins

Need (
    $DependencyPins.PowerShell.version -cmatch
        '^7\.6\.10\.[0-9]+$'
) 'POWERSHELL_FILE_VERSION_MISMATCH'

Need (
    $DependencyPins.Git.version -ceq '2.55.0.4'
) 'GIT_FILE_VERSION_MISMATCH'

$versionDir = Join-Path $RunDir 'GitVersionProbe'

New-Directory $versionDir

Assert-CJDependency 'Git'

$F.GIT_VERSION_PROBE_ATTEMPTS = 1

$versionProcess = Run-Process `
    -Executable $GitExe `
    -Arguments @('--version') `
    -LogDir $versionDir `
    -TimeoutMs 15000

$F.GIT_VERSION_PROBE_STARTED = $versionProcess.started
$F.GIT_VERSION_PROBE_EXIT = $versionProcess.exit_code

Assert-CJDependency 'Git'

Need (
    $versionProcess.started -and
    -not $versionProcess.timed_out -and
    $null -eq $versionProcess.error -and
    $null -ne $versionProcess.exit_code -and
    $versionProcess.exit_code -eq 0 -and
    $versionProcess.stderr_bytes -eq 0
) 'GIT_RUNTIME_PROBE_FAILED'

Assert-File $versionProcess.stdout_path

$runtimeVersion = [IO.File]::ReadAllText(
    $versionProcess.stdout_path
).Trim()

$F.GIT_RUNTIME_VERSION = $runtimeVersion

Need (
    $runtimeVersion -cmatch
        '^git version 2\.55\.0(?:\.windows\.4)?$'
) 'GIT_RUNTIME_VERSION_UNEXPECTED'

$DependencyPins.GitRuntime = $runtimeVersion

$DependencyFile = Join-Path $ScriptDir 'DEPENDENCIES.json'

Write-NewJson $DependencyFile $DependencyPins

$DependencyHash = Hash-File $DependencyFile

$F.DEPENDENCY_MANIFEST_SHA256 = $DependencyHash
$F.DEPENDENCY_STATUS = 'PASS_SCOPED'

Record-Test 'DependencyPowerShell' 'PASS' (
    Test-CJIdentity `
        (Get-CJDependencyIdentity 'PowerShell') `
        $DependencyPins.PowerShell
)

Record-Test 'DependencyGit' 'PASS' (
    Test-CJIdentity `
        (Get-CJDependencyIdentity 'Git') `
        $DependencyPins.Git
)

$fixture = @{}

foreach ($key in $DependencyPins.Git.Keys) {
    $fixture[$key] = $DependencyPins.Git[$key]
}

$fixture.path = 'UNAPPROVED_SYNTHETIC_PATH'

Record-Test 'DependencyWrongPath' 'PATH_MISMATCH' (
    Test-CJIdentity $fixture $DependencyPins.Git
)

$fixture.path = $DependencyPins.Git.path
$fixture.version = '0.0.0.0'

Record-Test 'DependencyWrongVersion' 'VERSION_MISMATCH' (
    Test-CJIdentity $fixture $DependencyPins.Git
)

$fixture.version = $DependencyPins.Git.version
$fixture.sha256 = '0' * 64

if ($fixture.sha256 -ceq $DependencyPins.Git.sha256) {
    $fixture.sha256 = '1' * 64
}

Record-Test 'DependencyHashDrift' 'HASH_MISMATCH' (
    Test-CJIdentity $fixture $DependencyPins.Git
)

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

$failedProcess = Invoke-Child 'BlockedReport'

$failedPath = Join-Path $RunDir 'BlockedReport\RESULT.json'

$failedEvidence = Read-CJFailedReport `
    $failedProcess 'BlockedReport' $failedPath

Record-Test 'FailureDiagnosticVerified' `
    'VERIFIED_FAILURE_DIAGNOSTIC' `
    $failedEvidence.reason

Need (
    $failedEvidence.verified -and
    $failedEvidence.report.ERROR -ceq
        'DELIBERATE_SYNTHETIC_FAILURE' -and
    $failedEvidence.report.FAILURE_STAGE -ceq
        'SYNTHETIC_STAGE'
) 'FAILED_REPORT_FIELDS_NOT_PROPAGATED'

Record-Test 'FailureRemainsRejected' 'NONZERO_EXIT' (
    Test-Transaction `
        $failedProcess `
        'BlockedReport' `
        $failedPath `
        $failedProcess.stderr_path
)

$wrongProcess = Invoke-Child 'WrongBlockedReport'

$wrongEvidence = Read-CJFailedReport `
    $wrongProcess `
    'WrongBlockedReport' `
    (Join-Path $RunDir 'WrongBlockedReport\RESULT.json')

Record-Test 'FailureWrongRunRejected' `
    'REPORT_ID_MISMATCH' `
    $wrongEvidence.reason

$missingEvidence = Read-CJFailedReport `
    $failedProcess `
    'BlockedReport' `
    (Join-Path $RunDir 'BlockedReport\ABSENT_REPORT.json')

Record-Test 'FailureMissingReportRejected' `
    'REPORT_MISSING' `
    $missingEvidence.reason

$nonzeroProcess = Read-StrictJson (
    Join-Path $RunDir 'Nonzero\PROCESS.json'
)

$falseEvidence = Read-CJFailedReport `
    $nonzeroProcess `
    'Nonzero' `
    (Join-Path $RunDir 'Nonzero\RESULT.json')

Record-Test 'FailureFalsePassRejected' `
    'REPORT_STATUS_NOT_BLOCKED' `
    $falseEvidence.reason

                Need (
                    $Tests.Count -eq 19
                ) 'SYNTHETIC_TEST_COUNT_MISMATCH'

                Write-NewJson (
                    Join-Path $ReportDir 'SYNTHETIC_TESTS.json'
                ) @($Tests.ToArray())

                $SyntheticHash = Hash-File (
    Join-Path $ReportDir 'SYNTHETIC_TESTS.json'
)

$F.SYNTHETIC_REPORT_SHA256 = $SyntheticHash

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

                if ($gate -cne 'PASS') {
    $F.GIT_CALLS = 'UNKNOWN_PENDING_FAILED_REPORT'

    $failure = Read-CJFailedReport `
        $sync 'Sync' $syncReport

    $F.SYNC_FAILED_REPORT_VALIDATION = $failure.reason

    if ($failure.verified) {
        $failed = $failure.report

        $F.SYNC_PRIMARY_ERROR = $failed.ERROR
        $F.SYNC_FAILURE_STAGE = $failed.FAILURE_STAGE
        $F.SYNC_FAILED_REPORT_SHA256 = $failure.sha256

        $F.SYNC_WORKER_REPORTED_LOCAL_SYNC = $failed.LOCAL_SYNC
        $F.GOVERNANCE_BLOBS = $failed.GOVERNANCE_BLOBS
        $F.LOCAL_HEAD_BEFORE = $failed.LOCAL_HEAD_BEFORE
        $F.LOCAL_HEAD_AFTER = $failed.LOCAL_HEAD_AFTER
        $F.REMOTE_MAIN = $failed.REMOTE_MAIN
        $F.GIT_CALLS = $failed.GIT_CALLS
        $F.ALLOWLIST_STATUS = $failed.ALLOWLIST_STATUS

        if (
            $failed.LOCAL_SYNC -ceq 'NOT_EXECUTED' -and
            $failed.GIT_CALLS -eq 0
        ) {
            $F.LOCAL_SYNC = 'NOT_EXECUTED'
        }
        else {
            $F.LOCAL_SYNC = 'NOT_ACCEPTED_SEE_CHILD_STAGE'
        }
    }
}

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

                Assert-CJDependency 'PowerShell'
Assert-CJDependency 'Git'

Need (
    (Hash-File $DependencyFile) -ceq $DependencyHash
) 'FINAL_DEPENDENCY_MANIFEST_CHANGED'

$F.DEPENDENCY_STATUS = 'PASS_SCOPED_PRE_POST_MATCH'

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
                    19 - $Tests.Count
            }

            $finalPath = Join-Path $ReportDir 'FINAL_REPORT.json'

            Write-NewJson $finalPath $F

            return [pscustomobject]@{
                report_path = $finalPath
                report_sha256 = Hash-File $finalPath
            }
        