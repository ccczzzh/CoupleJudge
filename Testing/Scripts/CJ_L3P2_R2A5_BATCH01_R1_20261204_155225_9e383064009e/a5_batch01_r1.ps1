
            param(
                [Parameter(Mandatory)]
                [string]$RunId,

                [Parameter(Mandatory)]
                [string]$SourceHash
            )

            $ErrorActionPreference = 'Stop'
            Set-StrictMode -Version Latest

            $Root = 'E:\Code\Unity Hub\Code\CoupleJudge'
            $Pwsh = 'C:\Program Files\PowerShell\7\pwsh.exe'
            $GitExe = 'D:\Program Files\Git\cmd\git.exe'

            $Target = 'ec0504a0ee6895cc3e6d6d5d140dbcc14eeb2ee8'
            $PreviousMain = 'ace3b6557f4ab0919fbbd88a76fafbba90c9a04b'
            $TechnicalPin = '1d3dbb63d88f4ce8c2c559178567f785d558199c'

            $ScriptDir = Join-Path $Root "Testing\Scripts\$RunId"
            $RunDir = Join-Path $Root "Testing\Runs\$RunId"
            $ReportDir = Join-Path $Root "Testing\Reports\$RunId"

            $SourceFile = Join-Path $ScriptDir 'a5_batch01_r1.ps1'

            $ExpectedPwshHash =
                'e94166ed9f376559c1359bafb08bc49e463a494c330f67644ec1d9f1ffeb5ee5'

            $ExpectedGitHash =
                'c470d205517c7a53ceca321df16a6e4549fcd52b576ab4d09536d36f26fda5a9'

            $MaxReportBytes = 4194304

            $Calls = [Collections.Generic.List[object]]::new()
            $Tests = [Collections.Generic.List[object]]::new()
            $Blobs = [Collections.Generic.List[object]]::new()
            $Evidence = [Collections.Generic.List[object]]::new()
            $AttemptedPaths = [Collections.Generic.List[string]]::new()

            $R = [ordered]@{
                RUN_ID = $RunId
                FINAL_GATE = 'BLOCKED'
                MAIN_COMMIT_EXPECTED = $Target
                ORIGINAL_TECHNICAL_BASELINE = $TechnicalPin
                LL_VERSION = '3.69'
                REGISTRY_VERSION = '1.88'
                REGISTRY_RECORDS = 674
                STANDARD_VERSION = '1.9'
                SOURCE_SHA256 = $SourceHash
                SOURCE_INTEGRITY = 'PENDING'
                DEPENDENCY_STATUS = 'PENDING'
                LOCAL_HEAD_BEFORE = 'NOT_VERIFIED'
                LOCAL_HEAD_AFTER = 'NOT_VERIFIED'
                REMOTE_MAIN = 'NOT_VERIFIED'
                LOCAL_SYNC = 'NOT_EXECUTED'
                GOVERNANCE_BLOBS = '0/10'
                LL_PRECHECK = 'PENDING'
                BASELINE_PRECHECK = 'PENDING'
                BASELINE_UPDATE = 'NO_CHANGE'
                CJ_LL_054 = 'RESOLVED_SCOPED'
                CJ_LL_055 = 'RESOLVED_SCOPED'
                CJ_LL_049 = 'OPEN_UNKNOWN'
                CJ_LL_050_053 = 'OPEN'
                LL_ERROR_RECORD = 'NO_NEW_ERROR'
                LL_RETEST = 'R3_HISTORICAL_19_OF_19'
                NEW_SAFETY_TESTS_PLANNED = 10
                NEW_SAFETY_TESTS_EXECUTED = 0
                NEW_SAFETY_TESTS_PASSED = 0
                NEW_SAFETY_TESTS_FAILED = 0
                ALLOWLIST_STATUS = 'NOT_BOUND'
                HISTORICAL_REPORTS_PLANNED = 2
                HISTORICAL_REPORTS_ATTEMPTED = 0
                HISTORICAL_REPORTS_READ = 0
                HISTORICAL_REPORTS_HASH_MATCH = 0
                HISTORICAL_JSON_ACCEPTED = 0
                HISTORICAL_EVIDENCE_INTEGRITY = 'NOT_REVERIFIED'
                HISTORICAL_IDENTITY_STATUS = '17/17 INHERITED_SCOPED'
                HISTORICAL_UNKNOWN_STATUS = '0/8 INHERITED'
                HISTORICAL_SEMANTICS_NEWLY_ACCEPTED = 0
                SIX_HISTORICAL_GATES = 'OPEN'
                HISTORICAL_OTHER_14 = 'NOT_ACCESSED'
                BOUNDED_EVIDENCE_REVIEW = 'NOT_EXECUTED'
                R2_TECHNICAL_OFFLINE_TESTS = 0
                P2_D_APPROVAL_READY = 'NO'
                OPERATIONAL_BASELINE_APPROVED = 'NO'
                DOCKER_CALLS = 0
                DATABASE_CALLS = 0
                F_DRIVE_DIRECT_OPERATIONS = 0
                RECURSIVE_FILESYSTEM_SEARCH = 0
                HISTORICAL_SOURCE_EXECUTIONS = 0
                BUSINESS_SOURCE_MERGE = 'NO'
                RELEASE_GATE = 'V1_NO_GO'
                EXECUTION_STAGE = 'INITIAL'
                FAILURE_STAGE = $null
                ERROR = $null
                NEXT_ACTION = 'REVIEW_FAILURE_BEFORE_RETRY'
            }

            function Need {
                param([bool]$Condition, [string]$Reason)

                if (-not $Condition) {
                    throw $Reason
                }
            }

            function Assert-ExactPath {
                param(
                    [string]$Path,
                    [string]$AllowedDrive,
                    [bool]$Directory
                )

                Need (
                    $AllowedDrive -cin @('C:', 'D:', 'E:')
                ) 'DRIVE_NOT_AUTHORIZED'

                Need (
                    $Path.StartsWith(
                        "$AllowedDrive\",
                        [StringComparison]::OrdinalIgnoreCase
                    ) -and
                    [IO.Path]::GetFullPath($Path) -ieq $Path -and
                    -not $Path.Substring(3).Contains(':')
                ) 'UNSAFE_ABSOLUTE_PATH'

                $current = "$AllowedDrive\"

                $item = Get-Item -LiteralPath $current -Force

                Need (
                    ($item.Attributes -band
                        [IO.FileAttributes]::ReparsePoint) -eq 0
                ) 'ROOT_REPARSE_BLOCKED'

                foreach ($part in $Path.Substring(3).Split('\')) {
                    Need (
                        $part -ne '' -and
                        $part -ne '.' -and
                        $part -ne '..' -and
                        -not $part.EndsWith(' ') -and
                        -not $part.EndsWith('.')
                    ) 'UNSAFE_PATH_COMPONENT'

                    Need $item.PSIsContainer `
                        'PARENT_NOT_DIRECTORY'

                    $current = Join-Path $current $part

                    $item = Get-Item -LiteralPath $current -Force

                    Need (
                        ($item.Attributes -band
                            [IO.FileAttributes]::ReparsePoint) -eq 0
                    ) 'REPARSE_POINT_BLOCKED'
                }

                Need (
                    $item.PSIsContainer -eq $Directory
                ) 'PATH_TYPE_MISMATCH'

                return $item
            }

            function Assert-ProjectPath {
                param([string]$Path, [bool]$Directory)

                Need (
                    $Path -ieq $Root -or
                    $Path.StartsWith(
                        $Root + '\',
                        [StringComparison]::OrdinalIgnoreCase
                    )
                ) 'OUTSIDE_APPROVED_PROJECT_ROOT'

                return (
                    Assert-ExactPath $Path 'E:' $Directory
                )
            }

            function Test-RelativePath {
                param([string]$Path)

                if (
                    [string]::IsNullOrWhiteSpace($Path) -or
                    [IO.Path]::IsPathRooted($Path) -or
                    $Path -match '[:*?\x00-\x1f]'
                ) {
                    return $false
                }

                foreach ($part in ($Path -split '[\\/]')) {
                    if (
                        $part -in @('', '.', '..') -or
                        $part.EndsWith('.') -or
                        $part.EndsWith(' ')
                    ) {
                        return $false
                    }
                }

                return $true
            }

            function Hash-ProjectFile {
                param([string]$Path)

                $null = Assert-ProjectPath $Path $false

                return (
                    Get-FileHash -LiteralPath $Path -Algorithm SHA256
                ).Hash.ToLowerInvariant()
            }

            function Save-Text {
                param(
                    [string]$Path,
                    [AllowEmptyString()]
                    [string]$Text
                )

                $null = Assert-ProjectPath (
                    [IO.Path]::GetDirectoryName($Path)
                ) $true

                $bytes = [Text.UTF8Encoding]::new($false).GetBytes(
                    $Text
                )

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

                $null = Assert-ProjectPath $Path $false

                Need (
                    [IO.File]::ReadAllText($Path) -ceq $Text
                ) 'WRITE_READBACK_MISMATCH'
            }

            function Save-Json {
                param([string]$Path, $Value)

                Save-Text $Path (
                    ConvertTo-Json -InputObject $Value -Depth 40
                )
            }

            function Read-BoundedBytes {
                param(
                    [string]$Path,
                    [long]$Limit
                )

                $item = Assert-ProjectPath $Path $false

                Need (
                    $item.Length -gt 0 -and
                    $item.Length -le $Limit
                ) 'FILE_SIZE_LIMIT_REJECTED'

                $stream = [IO.File]::Open(
                    $Path,
                    [IO.FileMode]::Open,
                    [IO.FileAccess]::Read,
                    [IO.FileShare]::Read
                )

                try {
                    $length = $stream.Length

                    Need (
                        $length -gt 0 -and
                        $length -le $Limit -and
                        $length -eq $item.Length
                    ) 'FILE_LENGTH_CHANGED'

                    $bytes = [byte[]]::new([int]$length)
                    $offset = 0

                    while ($offset -lt $length) {
                        $n = $stream.Read(
                            $bytes,
                            $offset,
                            [int]($length - $offset)
                        )

                        Need ($n -gt 0) 'UNEXPECTED_END_OF_FILE'

                        $offset += $n
                    }

                    Need (
                        $stream.ReadByte() -eq -1
                    ) 'FILE_GREW_DURING_READ'

                    return ,$bytes
                }
                finally {
                    $stream.Dispose()
                }
            }

            function Get-BytesHash {
                param([byte[]]$Bytes)

                return [Convert]::ToHexString(
                    [Security.Cryptography.SHA256]::HashData($Bytes)
                ).ToLowerInvariant()
            }

            function Read-StrictDocument {
                param([byte[]]$Bytes)

                $decoder = [Text.UTF8Encoding]::new($false, $true)
                $text = $decoder.GetString($Bytes)

                $options = [System.Text.Json.JsonDocumentOptions]::new()

                $options.AllowTrailingCommas = $false
                $options.MaxDepth = 64

                $doc = [System.Text.Json.JsonDocument]::Parse(
                    $text,
                    $options
                )

                try {
                    $queue = [Collections.Generic.Queue[
                        System.Text.Json.JsonElement
                    ]]::new()

                    $queue.Enqueue($doc.RootElement)

                    $count = 0

                    while ($queue.Count -gt 0) {
                        $element = $queue.Dequeue()

                        $count++

                        Need (
                            $count -le 100000
                        ) 'JSON_NODE_LIMIT_EXCEEDED'

                        if (
                            $element.ValueKind -eq
                            [System.Text.Json.JsonValueKind]::Object
                        ) {
                            $keys = [Collections.Generic.HashSet[string]]::new(
                                [StringComparer]::Ordinal
                            )

                            foreach ($p in $element.EnumerateObject()) {
                                Need (
                                    $keys.Add($p.Name)
                                ) 'JSON_DUPLICATE_KEY'

                                $queue.Enqueue($p.Value)
                            }
                        }
                        elseif (
                            $element.ValueKind -eq
                            [System.Text.Json.JsonValueKind]::Array
                        ) {
                            foreach ($v in $element.EnumerateArray()) {
                                $queue.Enqueue($v)
                            }
                        }
                    }

                    return $doc
                }
                catch {
                    $doc.Dispose()
                    throw
                }
            }

            function Read-StrictHashtable {
                param([string]$Path, [long]$Limit = 4194304)

                $bytes = Read-BoundedBytes $Path $Limit
                $doc = Read-StrictDocument $bytes

                try {
                    Need (
                        $doc.RootElement.ValueKind -eq
                        [System.Text.Json.JsonValueKind]::Object
                    ) 'EXPECTED_JSON_OBJECT'

                    return (
                        ConvertFrom-Json `
                            -InputObject $doc.RootElement.GetRawText() `
                            -AsHashtable `
                            -NoEnumerate
                    )
                }
                finally {
                    $doc.Dispose()
                }
            }

            function Assert-Dependencies {
                $ps = Assert-ExactPath $Pwsh 'C:' $false
                $git = Assert-ExactPath $GitExe 'D:' $false

                Need (
                    $PSVersionTable.PSVersion.ToString() -ceq '7.6.10'
                ) 'POWERSHELL_RUNTIME_VERSION_CHANGED'

                Need (
                    (Join-Path $PSHOME 'pwsh.exe') -ieq $Pwsh
                ) 'POWERSHELL_RUNTIME_PATH_CHANGED'

                Need (
                    $ps.Length -eq 301384 -and
                    $git.Length -eq 46920
                ) 'DEPENDENCY_SIZE_CHANGED'

                Need (
                    (Get-FileHash -LiteralPath $Pwsh -Algorithm SHA256).
                        Hash.ToLowerInvariant() -ceq $ExpectedPwshHash
                ) 'POWERSHELL_HASH_CHANGED'

                Need (
                    (Get-FileHash -LiteralPath $GitExe -Algorithm SHA256).
                        Hash.ToLowerInvariant() -ceq $ExpectedGitHash
                ) 'GIT_HASH_CHANGED'

                $v = $git.VersionInfo

                $version = '{0}.{1}.{2}.{3}' -f `
                    $v.FileMajorPart, $v.FileMinorPart, `
                    $v.FileBuildPart, $v.FilePrivatePart

                Need (
                    $version -ceq '2.55.0.4'
                ) 'GIT_FILE_VERSION_CHANGED'
            }

            function Record-Test {
                param(
                    [string]$Name,
                    [bool]$Passed
                )

                $Tests.Add([ordered]@{
                    name = $Name
                    status = if ($Passed) { 'PASS' } else { 'FAIL' }
                })

                Need $Passed "SAFETY_TEST_FAILED: $Name"
            }

            function Test-JsonRejection {
                param([string]$Text)

                try {
                    $doc = Read-StrictDocument (
                        [Text.Encoding]::UTF8.GetBytes($Text)
                    )

                    $doc.Dispose()

                    return $false
                }
                catch {
                    return $true
                }
            }

            function Invoke-Git {
                param(
                    [string]$Tag,
                    [string[]]$Arguments,
                    [AllowEmptyString()]
                    [string]$InputText = ''
                )

                $R.EXECUTION_STAGE = "GIT_$Tag"

                Assert-Dependencies

                $id = '{0:D3}_{1}' -f ($Calls.Count + 1), $Tag

                $dir = Join-Path $RunDir $id

                Need (
                    -not (Test-Path -LiteralPath $dir)
                ) 'GIT_EVIDENCE_DIRECTORY_EXISTS'

                New-Item -ItemType Directory -Path $dir |
                    Out-Null

                $null = Assert-ProjectPath $dir $true

                $outPath = Join-Path $dir 'PROCESS.stdout'
                $errPath = Join-Path $dir 'PROCESS.stderr'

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

                $call = [ordered]@{
                    tag = $Tag
                    executable = $GitExe
                    argv = $argv
                    started = $false
                    exit_code = $null
                    timed_out = $false
                    error = $null
                    stdout_path = $outPath
                    stderr_path = $errPath
                    stdout_bytes = $null
                    stderr_bytes = $null
                }

                $p = $null
                $out = $null
                $err = $null

                try {
                    $out = [IO.File]::Open(
                        $outPath,
                        [IO.FileMode]::CreateNew,
                        [IO.FileAccess]::Write,
                        [IO.FileShare]::Read
                    )

                    $err = [IO.File]::Open(
                        $errPath,
                        [IO.FileMode]::CreateNew,
                        [IO.FileAccess]::Write,
                        [IO.FileShare]::Read
                    )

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
                    $psi.Environment['GIT_NO_REPLACE_OBJECTS'] = '1'

                    foreach ($arg in $argv) {
                        $psi.ArgumentList.Add($arg)
                    }

                    if ($InputText.Length -gt 0) {
                        $psi.RedirectStandardInput = $true

                        $psi.StandardInputEncoding =
                            [Text.UTF8Encoding]::new($false)
                    }

                    $p = [Diagnostics.Process]::new()
                    $p.StartInfo = $psi

                    Need ($p.Start()) 'GIT_PROCESS_NOT_STARTED'

                    $call.started = $true

                    $o = $p.StandardOutput.BaseStream.CopyToAsync($out)
                    $e = $p.StandardError.BaseStream.CopyToAsync($err)

                    if ($InputText.Length -gt 0) {
                        $p.StandardInput.Write($InputText)
                        $p.StandardInput.Close()
                    }

                    if (-not $p.WaitForExit(120000)) {
                        $call.timed_out = $true

                        $p.Kill($true)

                        Need (
                            $p.WaitForExit(10000)
                        ) 'GIT_TIMEOUT_CLEANUP_UNCONFIRMED'
                    }

                    Need (
                        $o.Wait(10000) -and $e.Wait(10000)
                    ) 'GIT_STREAM_COMPLETION_TIMEOUT'

                    $call.exit_code = $p.ExitCode
                }
                catch {
                    $call.error = $_.Exception.GetType().Name

                    if ($call.started -and $null -ne $p) {
                        try {
                            if (-not $p.HasExited) {
                                $p.Kill($true)

                                $null = $p.WaitForExit(10000)
                            }

                            if ($p.HasExited) {
                                $call.exit_code = $p.ExitCode
                            }
                        }
                        catch {
                            $call.error += '_CLEANUP_UNCONFIRMED'
                        }
                    }
                }
                finally {
                    if ($null -ne $out) { $out.Dispose() }
                    if ($null -ne $err) { $err.Dispose() }
                    if ($null -ne $p) { $p.Dispose() }

                    if (Test-Path -LiteralPath $outPath -PathType Leaf) {
                        $call.stdout_bytes = (
                            Get-Item -LiteralPath $outPath
                        ).Length
                    }

                    if (Test-Path -LiteralPath $errPath -PathType Leaf) {
                        $call.stderr_bytes = (
                            Get-Item -LiteralPath $errPath
                        ).Length
                    }

                    $Calls.Add($call)

                    Save-Json (
                        Join-Path $dir 'PROCESS.json'
                    ) $call
                }

                Assert-Dependencies

                Need (
                    $call.started -and
                    -not $call.timed_out -and
                    $null -eq $call.error -and
                    $null -ne $call.exit_code -and
                    $call.exit_code -eq 0
                ) "GIT_CALL_FAILED: $Tag"

                $null = Assert-ProjectPath $outPath $false
                $null = Assert-ProjectPath $errPath $false

                Need (
                    $call.stdout_bytes -le 16777216
                ) 'GIT_OUTPUT_READ_LIMIT'

                return [IO.File]::ReadAllText($outPath)
            }

            function Remote-Main {
                $value = (
                    Invoke-Git 'remote_main' @(
                        'ls-remote',
                        '--exit-code',
                        'origin',
                        'refs/heads/main'
                    )
                ).Trim()

                $m = [regex]::Match(
                    $value,
                    '^([0-9a-f]{40})[ \t]+refs/heads/main$'
                )

                Need $m.Success 'REMOTE_MAIN_RESPONSE_INVALID'

                return $m.Groups[1].Value
            }

            # Exact registered targets.
            # No directory enumeration or alternative path guessing.

            $Targets = @(
                [ordered]@{
                    key = 'R1_1_INSPECT_FIELDS_REPORT'
                    path = 'Testing/Reports/RECOVERY_R1_1_INSPECT_FIELDS_20261128_205012_a8b75ff2.json'
                    sha256 = '01a646e0caea61ea266261b3948e25f99e958cb1fc36e064f04ec4f618e784c8'
                    registry_size = $null
                    reviewed_size = 9322
                },
                [ordered]@{
                    key = 'R1_D4_REPORT'
                    path = 'Testing/Reports/RECOVERY_R1_2_D4_20261128_213908_44bf1186.json'
                    sha256 = 'd1eae0686eca2da937b7533fe110f739ec8a254b544cb011ce53989a5d483062'
                    registry_size = $null
                    reviewed_size = $null
                }
            )

            $KnownRoles = [ordered]@{
                SOURCE = @(
                    'a9e21e31e37099aa281625901f645315cfe4a673b2fbad02fa8bacab187f8c68',
                    'btwn-r1-c8be371179f1-db'
                )

                FAILED_FIXTURE = @(
                    '9fd9e6f48607e16f78f8b2b73434653896abdd941164889134f0e08c2b9e0ce8',
                    'btwn-r1-c8be371179f1-cold-fixture-20261130_213035_f289dcc3'
                )

                DEPENDENCY_HELPER = @(
                    '4767e5ca16627ee208604f66f8ce2b61aaac5b9bd05761d9c2daa01f6676ca67',
                    'btwn-cold-dependency-20261130_221911_a7561718'
                )
            }

            $ProbeScriptHash =
                'b71ceb10608c596f944928e450b63fa6db9cf0fe3b80ff8cc16c09330b7a96f5'

            $SourceVolume =
                'btwn-r1-c8be371179f1-mysql-data'

            # Redacted projection.
            # Traversal is of parsed in-memory JSON, never filesystem.
            # Arbitrary strings and raw command arguments are not emitted.

            $AllowedFields = @(
                'id', 'name', 'containerid', 'containername',
                'image', 'imageid', 'status', 'running',
                'exitcode', 'oomkilled', 'startedat', 'finishedat',
                'mounts', 'mount', 'destination', 'source', 'rw',
                'type', 'driver', 'mysqltmpfs', 'tmpfs',
                'ports', 'portbindings', 'hostport',
                'networkmode', 'networks', 'networkdisabled',
                'readonlyrootfs', 'privileged',
                'capadd', 'capdrop', 'securityopt',
                'restartpolicy', 'restart', 'maximumretrycount',
                'healthcheck', 'user', 'devices',
                'cmd', 'entrypoint', 'argv',
                'cmdhash', 'scriptsha256', 'cmdsha256',
                'scripthash', 'script', 'command',
                'sourcevolume', 'runtime',
                'config', 'hostconfig', 'state',
                'containers', 'fields', 'errors',
                'inspected', 'count'
            )

            function Normalize-Field {
                param([string]$Name)

                return (
                    $Name.ToLowerInvariant() -replace '[_.-]', ''
                )
            }

            function Find-Role {
                param([System.Text.Json.JsonElement]$Node)

                if (
                    $Node.ValueKind -ne
                    [System.Text.Json.JsonValueKind]::Object
                ) {
                    return 'UNBOUND'
                }

                $found = [Collections.Generic.HashSet[string]]::new(
                    [StringComparer]::Ordinal
                )

                foreach ($p in $Node.EnumerateObject()) {
                    $field = Normalize-Field $p.Name

                    if (
                        $field -notin @(
                            'id', 'name', 'containerid', 'containername'
                        ) -or
                        $p.Value.ValueKind -ne
                            [System.Text.Json.JsonValueKind]::String
                    ) {
                        continue
                    }

                    $value = $p.Value.GetString().TrimStart('/')

                    foreach ($role in $KnownRoles.Keys) {
                        if ($value -cin $KnownRoles[$role]) {
                            $null = $found.Add($role)
                        }
                    }
                }

                if ($found.Count -gt 1) {
                    return 'AMBIGUOUS'
                }

                if ($found.Count -eq 1) {
                    return @($found)[0]
                }

                return 'UNBOUND'
            }

            function Project-Report {
                param(
                    [System.Text.Json.JsonElement]$RootElement
                )

                $rows = [Collections.Generic.List[object]]::new()

                $queue = [Collections.Generic.Queue[object]]::new()

                $queue.Enqueue([pscustomobject]@{
                    node = $RootElement
                    locator = '$'
                    role = 'UNBOUND'
                    field = ''
                })

                $visited = 0

                while ($queue.Count -gt 0) {
                    $entry = $queue.Dequeue()
                    $node = $entry.node
                    $visited++

                    Need (
                        $visited -le 50000
                    ) 'PROJECTION_NODE_LIMIT'

                    $role = $entry.role

                    if (
                        $node.ValueKind -eq
                        [System.Text.Json.JsonValueKind]::Object
                    ) {
                        $localRole = Find-Role $node

                        if ($localRole -ne 'UNBOUND') {
                            if (
                                $role -notin @('UNBOUND', $localRole)
                            ) {
                                $role = 'AMBIGUOUS'
                            }
                            else {
                                $role = $localRole
                            }
                        }

                        $i = 0

                        foreach ($p in $node.EnumerateObject()) {
                            $field = Normalize-Field $p.Name

                            # Unknown property names may contain private data.
                            # Use an opaque property ordinal instead.

                            $safeName = "property_$i"

                            if ($field -cin $AllowedFields) {
                                $safeName = $field
                            }

                            $queue.Enqueue([pscustomobject]@{
                                node = $p.Value
                                locator = $entry.locator + '/' + $safeName
                                role = $role
                                field = $field
                            })

                            $i++
                        }
                    }
                    elseif (
                        $node.ValueKind -eq
                        [System.Text.Json.JsonValueKind]::Array
                    ) {
                        $i = 0

                        foreach ($v in $node.EnumerateArray()) {
                            $queue.Enqueue([pscustomobject]@{
                                node = $v
                                locator = $entry.locator + '/' + $i
                                role = $role
                                field = $entry.field
                            })

                            $i++
                        }
                    }

                    if ($entry.field -cnotin $AllowedFields) {
                        continue
                    }

                    Need (
                        $rows.Count -lt 4096
                    ) 'PROJECTION_ROW_LIMIT'

                    $row = [ordered]@{
                        locator = $entry.locator
                        field = $entry.field
                        role_context = $role
                        json_type = $node.ValueKind.ToString()
                        observation = 'PRESENT_REDACTED'
                        value = $null
                    }

                    switch ($node.ValueKind.ToString()) {
                        'True' {
                            $row.observation = 'TYPED_BOOLEAN'
                            $row.value = $true
                        }

                        'False' {
                            $row.observation = 'TYPED_BOOLEAN'
                            $row.value = $false
                        }

                        'Null' {
                            $row.observation = 'EXPLICIT_NULL'
                        }

                        'Array' {
                            $row.observation = 'ARRAY_LENGTH_ONLY'
                            $row.value = $node.GetArrayLength()
                        }

                        'Object' {
                            $row.observation = 'OBJECT_PRESENT'
                        }

                        'Number' {
                            if (
                                $entry.field -cin @(
                                    'exitcode', 'count',
                                    'maximumretrycount'
                                )
                            ) {
                                $n = [long]0

                                if ($node.TryGetInt64([ref]$n)) {
                                    if ($n -ge -1 -and $n -le 1000000) {
                                        $row.observation = 'TYPED_INTEGER'
                                        $row.value = $n
                                    }
                                }
                            }
                        }

                        'String' {
                            $v = $node.GetString()

                            if ($v.Length -eq 0) {
                                $row.observation = 'EMPTY_STRING'
                            }
                            elseif (
                                $entry.field -cin @(
                                    'id', 'name',
                                    'containerid', 'containername'
                                )
                            ) {
                                foreach ($k in $KnownRoles.Keys) {
                                    if (
                                        $v.TrimStart('/') -cin
                                            $KnownRoles[$k]
                                    ) {
                                        $row.observation =
                                            'REGISTERED_ROLE_REFERENCE_MATCH'

                                        $row.value = $k
                                    }
                                }
                            }
                            elseif (
                                $entry.field -cin @(
                                    'status', 'networkmode',
                                    'type', 'restartpolicy',
                                    'restart', 'user',
                                    'capadd', 'capdrop',
                                    'securityopt', 'healthcheck'
                                ) -and
                                $v -cin @(
                                    'running', 'exited', 'created',
                                    'paused', 'dead', 'none',
                                    'bridge', 'host',
                                    'volume', 'bind', 'tmpfs',
                                    'no', 'always', 'unless-stopped',
                                    'on-failure', '0', '0:0', 'root',
                                    'ALL', 'CHOWN', 'DAC_OVERRIDE',
                                    'DAC_READ_SEARCH', 'FOWNER',
                                    'SETGID', 'SETUID',
                                    'no-new-privileges',
                                    'no-new-privileges:true',
                                    'NONE'
                                )
                            ) {
                                $row.observation = 'ALLOWLISTED_ENUM'
                                $row.value = $v
                            }
                            elseif (
                                $entry.field -cin @(
                                    'startedat', 'finishedat'
                                ) -and
                                $v -cmatch
                                    '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?Z$'
                            ) {
                                $row.observation = 'TIMESTAMP_STRING'
                                $row.value = $v
                            }
                            elseif (
                                $entry.field -cin @(
                                    'source', 'sourcevolume',
                                    'mounts', 'mount'
                                ) -and
                                $v -ceq $SourceVolume
                            ) {
                                $row.observation = 'SOURCE_VOLUME_MATCH'
                                $row.value = 'REGISTERED_SOURCE_VOLUME'
                            }
                            elseif (
                                $entry.field -ceq 'destination' -and
                                $v -ceq '/var/lib/mysql'
                            ) {
                                $row.observation = 'KNOWN_DESTINATION'
                                $row.value = '/var/lib/mysql'
                            }
                            elseif (
                                $entry.field -cin @(
                                    'cmdhash', 'scriptsha256',
                                    'cmdsha256', 'scripthash'
                                ) -and
                                $v -ceq $ProbeScriptHash
                            ) {
                                $row.observation =
                                    'DECLARED_PROBE_HASH_MATCH'

                                $row.value = 'REGISTERED_PROBE_HASH'
                            }
                            elseif (
                                $entry.field -cin @(
                                    'cmd', 'argv', 'script', 'command'
                                )
                            ) {
                                $h = Get-BytesHash (
                                    [Text.Encoding]::UTF8.GetBytes($v)
                                )

                                if ($h -ceq $ProbeScriptHash) {
                                    $row.observation =
                                        'EXACT_UTF8_STRING_HASH_MATCH'

                                    $row.value = 'REGISTERED_PROBE_HASH'
                                }
                                else {
                                    $row.observation =
                                        'COMMAND_STRING_REDACTED'
                                }
                            }
                        }
                    }

                    $rows.Add($row)
                }

                return [ordered]@{
                    visited_json_nodes = $visited
                    projected_rows = $rows.Count
                    rows = @($rows.ToArray())
                    complete_historical_schema_verified = $false
                    semantic_acceptance = 'PENDING_INDEPENDENT_REVIEW'
                }
            }

            $ExpectedBlobs = [ordered]@{
                'AGENTS.md' =
                    'f416254d4d8add025fd9965a28a6bc423b480381'

                'TODOLIST.md' =
                    '23a15537baa0db187e33e808aced3242b4067cc3'

                'docs/LESSONS_LEARNED.md' =
                    'f7b837eb9d558e16e916176d999fb8a08e86b345'

                'docs/BASELINE_REGISTRY.json' =
                    '7ffed106305a012d6a84a9cc41e51f2da01ba06b'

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

            $exitCode = 1

            try {
                $R.EXECUTION_STAGE = 'SOURCE_BINDING'

                Need (
                    $RunId -cmatch
                    '^CJ_L3P2_R2A5_BATCH01_R1_\d{8}_\d{6}_[0-9a-f]{12}$'
                ) 'INVALID_RUN_ID'

                Need (
                    (Hash-ProjectFile $SourceFile) -ceq $SourceHash
                ) 'SOURCE_HASH_MISMATCH'

                $manifest = Read-StrictHashtable (
                    Join-Path $ScriptDir 'SOURCE_MANIFEST.json'
                )

                Need (
                    $manifest.run_id -ceq $RunId -and
                    $manifest.sha256 -ceq $SourceHash -and
                    $manifest.governance_main -ceq $Target -and
                    $manifest.original_technical_main -ceq $TechnicalPin
                ) 'SOURCE_MANIFEST_MISMATCH'

                $R.EXECUTION_STAGE = 'DEPENDENCY_PREFLIGHT'

                Assert-Dependencies

                $R.DEPENDENCY_STATUS = 'PRECHECK_MATCH'

                # ---------------------------------------------
                # New A.5 safety tests, not historical R3 reruns.
                # ---------------------------------------------

                $R.EXECUTION_STAGE = 'A5_SAFETY_TESTS'

                Record-Test 'ExactRelativePath' (
                    Test-RelativePath $Targets[0].path
                )

                Record-Test 'RejectTraversal' (
                    -not (Test-RelativePath 'Testing/../private.json')
                )

                Record-Test 'RejectAbsolute' (
                    -not (Test-RelativePath 'E:\private.json')
                )

                Record-Test 'RejectUNC' (
                    -not (Test-RelativePath '\\server\share\a.json')
                )

                Record-Test 'RejectADS' (
                    -not (Test-RelativePath 'Testing/a.json:secret')
                )

                Record-Test 'RejectFDrive' (
                    -not (Test-RelativePath 'F:/backup/report.json')
                )

                Record-Test 'RejectDuplicateJsonKey' (
                    Test-JsonRejection '{"x":1,"x":2}'
                )

                Record-Test 'RejectMalformedJson' (
                    Test-JsonRejection '{"x":'
                )

                $fixture = Read-StrictDocument (
                    [Text.Encoding]::UTF8.GetBytes(
                        '{"containerid":"synthetic","Cmd":["PRIVATE_FIXTURE"],"status":"exited"}'
                    )
                )

                try {
                    $projection = Project-Report $fixture.RootElement

                    $encoded = ConvertTo-Json `
                        -InputObject $projection `
                        -Depth 20

                    Record-Test 'RedactCommandStrings' (
                        -not $encoded.Contains('PRIVATE_FIXTURE')
                    )

                    Record-Test 'DoNotInferUnknownIdentity' (
                        @(
                            $projection.rows |
                                Where-Object {
                                    $_.role_context -ne 'UNBOUND'
                                }
                        ).Count -eq 0
                    )
                }
                finally {
                    $fixture.Dispose()
                }

                Need (
                    $Tests.Count -eq 10
                ) 'A5_TEST_COUNT_MISMATCH'

                Save-Json (
                    Join-Path $ReportDir 'SAFETY_TESTS.json'
                ) @($Tests.ToArray())

                # ---------------------------------------------
                # Fresh governance preflight.
                # ---------------------------------------------

                $R.EXECUTION_STAGE = 'GIT_ENVIRONMENT'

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

                foreach ($path in @(
                    '.git',
                    '.git\objects',
                    '.git\refs'
                )) {
                    $null = Assert-ProjectPath (
                        Join-Path $Root $path
                    ) $true
                }

                foreach ($path in @('.git\config', '.git\index')) {
                    $null = Assert-ProjectPath (
                        Join-Path $Root $path
                    ) $false
                }

                Need (
                    -not (Test-Path -LiteralPath (
                        Join-Path $Root '.git\objects\info\alternates'
                    ))
                ) 'GIT_ALTERNATE_STORE_BLOCKED'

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

                $EmptyHooks = Join-Path $RunDir 'EmptyHooks'

                Need (
                    -not (Test-Path -LiteralPath $EmptyHooks)
                ) 'HOOK_DIRECTORY_EXISTS'

                New-Item -ItemType Directory -Path $EmptyHooks |
                    Out-Null

                $null = Assert-ProjectPath $EmptyHooks $true

                Need (
                    (Invoke-Git 'version' @('--version')).Trim() -ceq
                        'git version 2.55.0.windows.4'
                ) 'GIT_RUNTIME_VERSION_CHANGED'

                $repo = (
                    Invoke-Git 'repository_root' @(
                        'rev-parse', '--show-toplevel'
                    )
                ).Trim().Replace('/', '\')

                Need (
                    $repo -ieq $Root
                ) 'REPOSITORY_ROOT_MISMATCH'

                $gitdir = (
                    Invoke-Git 'git_directory' @(
                        'rev-parse', '--absolute-git-dir'
                    )
                ).Trim().Replace('/', '\')

                Need (
                    $gitdir -ieq (Join-Path $Root '.git')
                ) 'GIT_DIRECTORY_MISMATCH'

                Need (
                    (Invoke-Git 'branch' @(
                        'branch', '--show-current'
                    )).Trim() -ceq 'main'
                ) 'LOCAL_BRANCH_NOT_MAIN'

                $origin = (
                    Invoke-Git 'origin' @(
                        'remote', 'get-url', 'origin'
                    )
                ).Trim()

                Need (
                    $origin -cin @(
                        'https://github.com/ccczzzh/CoupleJudge.git',
                        'https://github.com/ccczzzh/CoupleJudge'
                    )
                ) 'ORIGIN_URL_MISMATCH'

                $before = (
                    Invoke-Git 'head_before' @(
                        'rev-parse', 'HEAD'
                    )
                ).Trim()

                $R.LOCAL_HEAD_BEFORE = $before

                Need (
                    $before -cin @($PreviousMain, $Target)
                ) 'UNAPPROVED_LOCAL_HEAD'

                $flags = Invoke-Git 'index_flags' @(
                    'ls-files', '-v'
                )

                Need (
                    $flags -cnotmatch '(?m)^[a-zS] '
                ) 'HIDDEN_INDEX_STATE_BLOCKED'

                # Fixed Git index inventory only.
                # No filesystem recursive enumeration.

                $index = Invoke-Git 'index_inventory' @(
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

                    Need $m.Success 'UNSAFE_GIT_INDEX_ENTRY'

                    $path = $m.Groups[2].Value

                    Need (
                        Test-RelativePath $path
                    ) 'UNSAFE_TRACKED_PATH'

                    Need (
                        $seen.Add($path)
                    ) 'DUPLICATE_TRACKED_PATH'

                    $null = Assert-ProjectPath (
                        Join-Path $Root $path
                    ) $false

                    $tracked.Add($path)
                }

                Need (
                    $tracked.Count -gt 0
                ) 'EMPTY_TRACKED_INVENTORY'

                $R.TRACKED_PATHS_CHECKED = $tracked.Count

                $attrs = Invoke-Git 'tracked_attributes' @(
                    'check-attr',
                    '--cached',
                    '-z',
                    '--stdin',
                    'filter',
                    'working-tree-encoding'
                ) (
                    ($tracked.ToArray() -join "`0") + "`0"
                )

                $fields = $attrs -split "`0"

                Need (
                    $fields.Count -eq (($tracked.Count * 6) + 1)
                ) 'TRACKED_ATTRIBUTE_COUNT_MISMATCH'

                for ($i = 0; $i -lt $fields.Count - 1; $i += 3) {
                    Need (
                        $seen.Contains($fields[$i]) -and
                        $fields[$i + 1] -cin @(
                            'filter', 'working-tree-encoding'
                        ) -and
                        $fields[$i + 2] -cin @(
                            'unspecified', 'unset'
                        )
                    ) 'UNSAFE_TRACKED_ATTRIBUTE'
                }

                Need (
                    [string]::IsNullOrWhiteSpace(
                        (Invoke-Git 'status_before' @(
                            'status', '--porcelain=v1', '-uno'
                        ))
                    )
                ) 'TRACKED_WORKTREE_DIRTY'

                $remote = Remote-Main

                $R.REMOTE_MAIN = $remote

                Need (
                    $remote -ceq $Target
                ) 'REMOTE_MAIN_CHANGED'

                $null = Invoke-Git 'fetch_exact' @(
                    'fetch',
                    '--no-tags',
                    '--no-write-fetch-head',
                    'origin',
                    $Target
                )

                Need (
                    (Invoke-Git 'target_type' @(
                        'cat-file', '-t', $Target
                    )).Trim() -ceq 'commit'
                ) 'TARGET_NOT_COMMIT'

                $null = Invoke-Git 'ancestor_local' @(
                    'merge-base',
                    '--is-ancestor',
                    $before,
                    $Target
                )

                $null = Invoke-Git 'ancestor_technical' @(
                    'merge-base',
                    '--is-ancestor',
                    $TechnicalPin,
                    $Target
                )

                foreach ($path in $ExpectedBlobs.Keys) {
                    Need (
                        (Invoke-Git 'target_blob' @(
                            'rev-parse', "${Target}:$path"
                        )).Trim() -ceq $ExpectedBlobs[$path]
                    ) 'REMOTE_TARGET_BLOB_MISMATCH'
                }

                if ($before -cne $Target) {
                    $actual = @(
                        (
                            Invoke-Git 'exact_diff' @(
                                'diff',
                                '--name-status',
                                '--no-renames',
                                $before,
                                $Target
                            )
                        ).Trim() -split '\r?\n' |
                            Sort-Object
                    )

                    $expected = @(
                        "M`tTODOLIST.md",
                        "M`tdocs/LESSONS_LEARNED.md",
                        "M`tdocs/BASELINE_REGISTRY.json"
                    ) | Sort-Object

                    Need (
                        ($actual -join "`n") -ceq
                            ($expected -join "`n")
                    ) 'SYNC_DIFF_NOT_EXACT_GOVERNANCE_ONLY'

                    Need (
                        [string]::IsNullOrWhiteSpace(
                            (Invoke-Git 'status_before_sync' @(
                                'status', '--porcelain=v1', '-uno'
                            ))
                        )
                    ) 'TRACKED_WORKTREE_CHANGED'

                    Need (
                        (Invoke-Git 'head_before_sync' @(
                            'rev-parse', 'HEAD'
                        )).Trim() -ceq $before
                    ) 'LOCAL_HEAD_MOVED'

                    Need (
                        (Remote-Main) -ceq $Target
                    ) 'REMOTE_MOVED_BEFORE_SYNC'

                    $R.LOCAL_SYNC = 'FF_ONLY_ATTEMPTED'

                    $null = Invoke-Git 'fast_forward_only' @(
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

                $R.LOCAL_HEAD_AFTER = (
                    Invoke-Git 'head_after' @(
                        'rev-parse', 'HEAD'
                    )
                ).Trim()

                Need (
                    $R.LOCAL_HEAD_AFTER -ceq $Target
                ) 'POST_SYNC_HEAD_MISMATCH'

                foreach ($path in $ExpectedBlobs.Keys) {
                    $file = Join-Path $Root $path

                    $null = Assert-ProjectPath $file $false

                    $headBlob = (
                        Invoke-Git 'head_blob' @(
                            'rev-parse', "HEAD:$path"
                        )
                    ).Trim()

                    $worktreeBlob = (
                        Invoke-Git 'worktree_blob' @(
                            'hash-object',
                            "--path=$path",
                            '--',
                            $file
                        )
                    ).Trim()

                    Need (
                        $headBlob -ceq $ExpectedBlobs[$path] -and
                        $worktreeBlob -ceq $ExpectedBlobs[$path]
                    ) 'GOVERNANCE_FILE_BLOB_MISMATCH'

                    $Blobs.Add([ordered]@{
                        path = $path
                        expected_blob = $ExpectedBlobs[$path]
                        head_blob = $headBlob
                        worktree_blob = $worktreeBlob
                        raw_sha256 = Hash-ProjectFile $file
                        status = 'MATCH'
                    })

                    $R.GOVERNANCE_BLOBS = "$($Blobs.Count)/10 MATCH"
                }

                $R.EXECUTION_STAGE = 'GOVERNANCE_SCHEMA'

                $llPath = Join-Path $Root 'docs\LESSONS_LEARNED.md'
                $registryPath = Join-Path $Root 'docs\BASELINE_REGISTRY.json'

                $ll = [IO.File]::ReadAllText($llPath)

                Need (
                    $ll -match '(?m)^\*\*Version:\*\*\s*3\.69\s*$'
                ) 'LL_VERSION_MISMATCH'

                foreach ($id in @('049', '050', '051', '052', '053')) {
                    Need (
                        $ll -match "(?m)^### CJ-LL-$id .*?\(OPEN\)"
                    ) "EXPECTED_OPEN_LL_MISSING: $id"
                }

                foreach ($id in @('054', '055')) {
                    Need (
                        $ll -match "(?m)^### CJ-LL-$id .*?\(RESOLVED_SCOPED\)"
                    ) "EXPECTED_RESOLVED_LL_MISSING: $id"
                }

                $std = [IO.File]::ReadAllText(
                    (Join-Path $Root `
                        'docs\standards\DEVELOPMENT_FILE_STORAGE_STANDARD.md')
                )

                Need (
                    $std -match '(?m)^\*\*Version:\*\*\s*1\.9\s*$'
                ) 'STANDARD_VERSION_MISMATCH'

                $registry = Read-StrictHashtable $registryPath

                Need (
                    $registry.registry_id -ceq 'CJ-BASELINE-001' -and
                    $registry.version -ceq '1.88' -and
                    $registry.scope.total_records -eq 674 -and
                    $registry.records.Count -eq 674
                ) 'REGISTRY_BINDING_FAILED'

                $R.LL_PRECHECK = 'PASS_SCOPED_3.69'
                $R.BASELINE_PRECHECK = 'PASS_SCOPED_1.88_674'

                Need (
                    [string]::IsNullOrWhiteSpace(
                        (Invoke-Git 'post_sync_status' @(
                            'status', '--porcelain=v1', '-uno'
                        ))
                    )
                ) 'POST_SYNC_TRACKED_WORKTREE_DIRTY'

                Need (
                    (Remote-Main) -ceq $Target
                ) 'POST_SYNC_REMOTE_MOVED'

                $R.LOCAL_SYNC = 'PASS_SCOPED'

                # ---------------------------------------------
                # Bind the finite two-report allowlist.
                # Do not touch the other 14 historical paths.
                # ---------------------------------------------

                $R.EXECUTION_STAGE = 'ALLOWLIST_BINDING'

                $allowlist = foreach ($entry in $Targets) {
                    Need (
                        $registry.records.Contains($entry.key)
                    ) 'HISTORICAL_KEY_NOT_REGISTERED'

                    $record = $registry.records[$entry.key]

                    Need (
                        $record.object -ceq $entry.path -and
                        $record.value -ceq $entry.sha256 -and
                        $record.type -ceq 'REPORT_SHA256' -and
                        $record.status -ceq
                            'REFERENCE_CURRENT_RECHECK_REQUIRED'
                    ) 'HISTORICAL_REFERENCE_BINDING_MISMATCH'

                    Need (
                        -not $record.Contains('size') -or
                        $null -eq $record.size
                    ) 'UNEXPECTED_REGISTERED_SIZE'

                    Need (
                        (Test-RelativePath $entry.path) -and
                        $entry.path.StartsWith(
                            'Testing/Reports/',
                            [StringComparison]::Ordinal
                        )
                    ) 'HISTORICAL_PATH_NOT_ALLOWED'

                    [ordered]@{
                        key = $entry.key
                        path = $entry.path
                        expected_sha256 = $entry.sha256
                        registry_size = $null
                        previously_reviewed_size = $entry.reviewed_size
                        read_limit_bytes = $MaxReportBytes
                        source_refs = $record.source_refs
                        access_scope = 'READ_ONLY_EXACT_REGISTERED_REPORT'
                    }
                }

                Need (
                    @($allowlist).Count -eq 2
                ) 'FINITE_ALLOWLIST_COUNT_MISMATCH'

                $identityPins = [ordered]@{
                    R1_SOURCE_CONTAINER =
                        $KnownRoles.SOURCE[0]

                    R1_FAILED_FIXTURE_CONTAINER =
                        $KnownRoles.FAILED_FIXTURE[0]

                    R1_D4_DEPENDENCY_HELPER =
                        $KnownRoles.DEPENDENCY_HELPER[0]

                    R1_D4_DEPENDENCY_PROBE_SCRIPT =
                        $ProbeScriptHash

                    R1_SOURCE_VOLUME =
                        $SourceVolume
                }

                foreach ($key in $identityPins.Keys) {
                    Need (
                        $registry.records.Contains($key) -and
                        $registry.records[$key].value -ceq
                            $identityPins[$key]
                    ) 'HISTORICAL_IDENTITY_PIN_MISMATCH'
                }

                $allowlistPath = Join-Path $ReportDir `
                    'APPROVED_BATCH01_ALLOWLIST.json'

                Save-Json $allowlistPath @($allowlist)

                $allowlistHash = Hash-ProjectFile $allowlistPath

                $R.ALLOWLIST_SHA256 = $allowlistHash
                $R.ALLOWLIST_STATUS = 'EXACT_2_KEYS_BOUND'

                # ---------------------------------------------
                # Actual historical evidence access starts here.
                # ---------------------------------------------

                foreach ($entry in $Targets) {
                    $R.EXECUTION_STAGE = 'HISTORICAL_' + $entry.key

                    Need (
                        (Hash-ProjectFile $allowlistPath) -ceq
                            $allowlistHash
                    ) 'ALLOWLIST_CHANGED'

                    foreach ($blob in $Blobs) {
                        Need (
                            (Hash-ProjectFile (
                                Join-Path $Root $blob.path
                            )) -ceq $blob.raw_sha256
                        ) 'GOVERNANCE_FILE_CHANGED_DURING_REVIEW'
                    }

                    $path = Join-Path $Root $entry.path

                    $AttemptedPaths.Add($entry.path)

                    $R.HISTORICAL_REPORTS_ATTEMPTED =
                        $AttemptedPaths.Count

                    $row = [ordered]@{
                        key = $entry.key
                        registered_path = $entry.path
                        expected_sha256 = $entry.sha256
                        registered_size = $null
                        previously_reviewed_size = $entry.reviewed_size
                        observed_size = $null
                        observed_sha256 = $null
                        status = 'PENDING'
                        projection = $null
                        error = $null
                    }

                    $Evidence.Add($row)

                    try {
                        $item = Assert-ProjectPath $path $false

                        Need (
                            $item.Length -gt 0 -and
                            $item.Length -le $MaxReportBytes
                        ) 'HISTORICAL_SIZE_LIMIT_REJECTED'

                        if ($null -ne $entry.reviewed_size) {
                            Need (
                                $item.Length -eq $entry.reviewed_size
                            ) 'PREVIOUSLY_REVIEWED_SIZE_MISMATCH'
                        }

                        $bytes = Read-BoundedBytes `
                            $path $MaxReportBytes

                        $R.HISTORICAL_REPORTS_READ++

                        $row.observed_size = $bytes.Length
                        $row.observed_sha256 = Get-BytesHash $bytes

                        Need (
                            $row.observed_sha256 -ceq $entry.sha256
                        ) 'HISTORICAL_SHA256_MISMATCH'

                        $R.HISTORICAL_REPORTS_HASH_MATCH++

                        $doc = Read-StrictDocument $bytes

                        try {
                            Need (
                                $doc.RootElement.ValueKind -in @(
                                    [System.Text.Json.JsonValueKind]::Object,
                                    [System.Text.Json.JsonValueKind]::Array
                                )
                            ) 'HISTORICAL_JSON_ROOT_TYPE_INVALID'

                            $row.projection = Project-Report `
                                $doc.RootElement

                            $R.HISTORICAL_JSON_ACCEPTED++
                        }
                        finally {
                            $doc.Dispose()
                        }

                        $postBytes = Read-BoundedBytes `
                            $path $MaxReportBytes

                        Need (
                            $postBytes.Length -eq $row.observed_size -and
                            (Get-BytesHash $postBytes) -ceq $entry.sha256
                        ) 'HISTORICAL_BYTES_CHANGED'

                        $row.status =
                            'HASH_MATCH_STRICT_JSON_REDACTED_PROJECTION'

                        $row.historical_equivalence =
                            'NOT_ESTABLISHED'

                        $row.semantic_disposition =
                            'UNKNOWN_HISTORICAL_PENDING_REVIEW'
                    }
                    catch {
                        $row.status = 'BLOCKED'
                        $row.error = $_.Exception.GetType().Name

                        throw
                    }
                }

                # ---------------------------------------------
                # Final source, dependency, governance integrity.
                # ---------------------------------------------

                $R.EXECUTION_STAGE = 'FINAL_INTEGRITY'

                Assert-Dependencies

                $R.DEPENDENCY_STATUS =
                    'PASS_SCOPED_PRE_POST_MATCH'

                foreach ($blob in $Blobs) {
                    Need (
                        (Hash-ProjectFile (
                            Join-Path $Root $blob.path
                        )) -ceq $blob.raw_sha256
                    ) 'FINAL_GOVERNANCE_HASH_CHANGED'
                }

                Need (
                    (Invoke-Git 'final_head' @(
                        'rev-parse', 'HEAD'
                    )).Trim() -ceq $Target
                ) 'FINAL_HEAD_CHANGED'

                Need (
                    [string]::IsNullOrWhiteSpace(
                        (Invoke-Git 'final_status' @(
                            'status', '--porcelain=v1', '-uno'
                        ))
                    )
                ) 'FINAL_TRACKED_WORKTREE_DIRTY'

                Need (
                    (Remote-Main) -ceq $Target
                ) 'FINAL_REMOTE_CHANGED'

                Need (
                    (Hash-ProjectFile $SourceFile) -ceq $SourceHash
                ) 'FINAL_SOURCE_CHANGED'

                Need (
                    (Hash-ProjectFile $allowlistPath) -ceq
                        $allowlistHash
                ) 'FINAL_ALLOWLIST_CHANGED'

                Need (
                    $Evidence.Count -eq 2 -and
                    $R.HISTORICAL_REPORTS_HASH_MATCH -eq 2 -and
                    $R.HISTORICAL_JSON_ACCEPTED -eq 2
                ) 'HISTORICAL_BATCH_INCOMPLETE'

                $R.SOURCE_INTEGRITY = 'MATCH'

                $R.HISTORICAL_EVIDENCE_INTEGRITY =
                    '2_OF_2_EXACT_HASH_MATCH'

                $R.BOUNDED_EVIDENCE_REVIEW =
                    'PASS_SCOPED_PROJECTION_AWAITING_REVIEW'

                $R.FINAL_GATE =
                    'PASS_SCOPED_AWAITING_INDEPENDENT_REVIEW'

                $R.EXECUTION_STAGE = 'COMPLETE'
                $R.FAILURE_STAGE = $null

                $R.NEXT_ACTION =
                    'REVIEW_REDACTED_EVIDENCE_AND_REGISTER_DISPOSITIONS'

                $exitCode = 0
            }
            catch {
                $R.FINAL_GATE = 'BLOCKED'

                $R.FAILURE_STAGE = $R.EXECUTION_STAGE

                $R.ERROR = $_.Exception.Message

                $R.LL_ERROR_RECORD = 'PENDING_SYNC'

                $exitCode = 1
            }
            finally {
                $R.GIT_CALLS = $Calls.Count

                $R.NEW_SAFETY_TESTS_EXECUTED = $Tests.Count

                $R.NEW_SAFETY_TESTS_PASSED = @(
                    $Tests | Where-Object { $_.status -eq 'PASS' }
                ).Count

                $R.NEW_SAFETY_TESTS_FAILED = @(
                    $Tests | Where-Object { $_.status -eq 'FAIL' }
                ).Count

                $R.NEW_SAFETY_TESTS_NOT_EXECUTED =
                    10 - $Tests.Count
            }

            try {
                $evidencePath = Join-Path $ReportDir `
                    'HISTORICAL_EVIDENCE_REVIEW.json'

                Save-Json $evidencePath ([ordered]@{
                    run_id = $RunId
                    governance_main = $Target
                    original_technical_main = $TechnicalPin
                    historical_report_count = $Evidence.Count
                    evidence = @($Evidence.ToArray())
                    other_14_accessed = $false
                    historical_semantics_newly_accepted = 0
                    historical_unknowns_retained = $true
                    full_configuration_established = $false
                    historical_equivalence_established = $false
                    operational_baseline_approved = $false
                    release_gate = 'V1_NO_GO'
                })

                Save-Json (
                    Join-Path $ReportDir 'GOVERNANCE_BLOBS.json'
                ) @($Blobs.ToArray())

                Save-Json (
                    Join-Path $RunDir 'GIT_CALLS.json'
                ) @($Calls.ToArray())

                Save-Json (
                    Join-Path $ReportDir 'ATTEMPTED_PATHS.json'
                ) @($AttemptedPaths.ToArray())

                $testsPath = Join-Path $ReportDir 'SAFETY_TESTS.json'

                if (-not (Test-Path -LiteralPath $testsPath)) {
                    Save-Json $testsPath @($Tests.ToArray())
                }

                $R.SAFETY_TEST_REPORT_SHA256 =
                    Hash-ProjectFile $testsPath

                $R.GOVERNANCE_REPORT_SHA256 = Hash-ProjectFile (
                    Join-Path $ReportDir 'GOVERNANCE_BLOBS.json'
                )

                $R.GIT_CALL_REPORT_SHA256 = Hash-ProjectFile (
                    Join-Path $RunDir 'GIT_CALLS.json'
                )

                $R.HISTORICAL_REVIEW_REPORT_PATH = $evidencePath

                $R.HISTORICAL_REVIEW_REPORT_SHA256 =
                    Hash-ProjectFile $evidencePath

                foreach ($row in $Evidence) {
                    $R["$($row.key)_STATUS"] = $row.status
                    $R["$($row.key)_SIZE"] = $row.observed_size
                    $R["$($row.key)_SHA256"] = $row.observed_sha256

                    if ($null -ne $row.projection) {
                        $R["$($row.key)_PROJECTED_ROWS"] =
                            $row.projection.projected_rows
                    }
                }

                $finalPath = Join-Path $ReportDir 'FINAL_REPORT.json'

                $json = ConvertTo-Json -InputObject $R -Depth 30

                Save-Text $finalPath $json

                [Console]::Out.Write($json)
            }
            catch {
                [Console]::Error.Write(
                    'FINAL_EVIDENCE_WRITE_OR_READBACK_FAILED'
                )

                exit 1
            }

            exit $exitCode
        