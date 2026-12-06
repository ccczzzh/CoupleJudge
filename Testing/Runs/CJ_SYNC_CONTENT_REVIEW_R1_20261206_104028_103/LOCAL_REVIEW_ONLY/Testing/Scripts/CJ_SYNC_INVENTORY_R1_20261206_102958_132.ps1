param([string]$RunId, [string]$ExpectedHash)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false

$Root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$Git = 'D:\Program Files\Git\cmd\git.exe'
$Main = '52dbf83421ed1de4021e38ce3dceb5d05bcada81'
$RunDir = Join-Path $Root "Testing\Runs\$RunId"

$Result = [ordered]@{
    RUN_ID = $RunId
    STATUS = 'PENDING'
    POWERSHELL = $PSVersionTable.PSVersion.ToString()
    SOURCE_PATH = $PSCommandPath
    SOURCE_SHA256 = $ExpectedHash
    REVIEWED_MAIN = $Main
    REGISTRY_BLOB = 'acb6b2ad8f5a7e1c9d5b81c7b9559b3005219828'
    LL_BLOB = '1fe3478103285946ef95881619edc2158f83e3ab'
    REMOTE_BRANCHES = 0
    REMOTE_HEADS_AVAILABLE = 0
    REMOTE_HEADS_MISSING = 0
    PATHS_LISTED = 0
    FILES_HASHED = 0
    MATCH_MAIN = 0
    MATCH_REMOTE_HISTORY = 0
    UNMATCHED_PATHS = 0
    UNMATCHED_UNIQUE_CONTENT = 0
    DUPLICATE_UNMATCHED_PATHS = 0
    EXCLUDED_OR_SKIPPED = 0
    READ_ERRORS = 0
    INVENTORY_COVERAGE = 'SCOPED'
    CONTENT_REVIEW = 'PENDING'
    PUSH = 'NOT_EXECUTED'
    MERGE = 'NOT_EXECUTED'
    ERROR = ''
    EXIT_STATUS = 1
}

$Rows = [System.Collections.Generic.List[object]]::new()
$Logs = [System.Collections.Generic.List[string]]::new()

function Invoke-Git {
    param([string[]]$ArgsList)

    $Output = @(& $Git @ArgsList 2>&1)
    $Code = $LASTEXITCODE

    $Logs.Add("git $($ArgsList -join ' ') EXIT=$Code")

    if ($Code -ne 0) {
        throw "Git command failed: $($ArgsList[0]); EXIT=$Code"
    }

    $Output | ForEach-Object { [string]$_ }
}

function Get-FileDigests {
    param([string]$Path)

    $Before = Get-Item -LiteralPath $Path -Force

    $SHA1 = [Security.Cryptography.IncrementalHash]::CreateHash(
        [Security.Cryptography.HashAlgorithmName]::SHA1
    )

    $SHA256 = [Security.Cryptography.IncrementalHash]::CreateHash(
        [Security.Cryptography.HashAlgorithmName]::SHA256
    )

    $Stream = $null

    try {
        $Header = "blob $($Before.Length)" + [char]0
        $SHA1.AppendData([Text.Encoding]::ASCII.GetBytes($Header))

        $Stream = [IO.File]::Open(
            $Path,
            [IO.FileMode]::Open,
            [IO.FileAccess]::Read,
            [IO.FileShare]::Read
        )

        $Buffer = [byte[]]::new(65536)

        while (($Count = $Stream.Read($Buffer, 0, $Buffer.Length)) -gt 0) {
            $SHA1.AppendData($Buffer, 0, $Count)
            $SHA256.AppendData($Buffer, 0, $Count)
        }

        $After = Get-Item -LiteralPath $Path -Force

        if ($Before.Length -ne $After.Length -or
            $Before.LastWriteTimeUtc -ne $After.LastWriteTimeUtc) {
            throw 'File changed during hashing.'
        }

        [pscustomobject]@{
            Size = $Before.Length
            Blob = [Convert]::ToHexString(
                $SHA1.GetHashAndReset()
            ).ToLowerInvariant()
            SHA256 = [Convert]::ToHexString(
                $SHA256.GetHashAndReset()
            ).ToLowerInvariant()
        }
    }
    finally {
        if ($null -ne $Stream) {
            $Stream.Dispose()
        }
        $SHA1.Dispose()
        $SHA256.Dispose()
    }
}

try {
    if ((Get-FileHash -LiteralPath $PSCommandPath).Hash -ne $ExpectedHash) {
        throw 'Source hash mismatch.'
    }

    if ((Get-FileHash -LiteralPath $Git).Hash -ne
        'C470D205517C7A53CECA321DF16A6E4549FCD52B576AB4D09536D36F26FDA5A9') {
        throw 'Git executable identity changed.'
    }

    Set-Location -LiteralPath $Root

    if (((Invoke-Git @('rev-parse', '--show-toplevel')) -join '').Replace('/', '\') -ne $Root) {
        throw 'Unexpected repository root.'
    }

    if ((Invoke-Git @('branch', '--show-current')) -ne 'main') {
        throw 'Current branch is not main.'
    }

    $Origin = (Invoke-Git @('remote', 'get-url', 'origin')) -join ''

    if ($Origin -notin @(
        'https://github.com/ccczzzh/CoupleJudge.git',
        'https://github.com/ccczzzh/CoupleJudge',
        'git@github.com:ccczzzh/CoupleJudge.git',
        'git@github.com:ccczzzh/CoupleJudge'
    )) {
        throw 'Unexpected origin.'
    }

    if ((Invoke-Git @('rev-parse', 'HEAD')) -ne $Main) {
        throw 'Local main baseline changed.'
    }

    if (@(Invoke-Git @('status', '--porcelain', '--untracked-files=no')).Count -ne 0) {
        throw 'Tracked working tree is not clean.'
    }

    $RemoteLines = @(Invoke-Git @('ls-remote', '--heads', 'origin'))

    $Heads = @(
        foreach ($Line in $RemoteLines) {
            if ($Line -match '^([0-9a-f]{40})\s+(refs/heads/.+)$') {
                [pscustomobject]@{
                    Sha = $Matches[1]
                    Ref = $Matches[2]
                }
            }
        }
    )

    $Result.REMOTE_BRANCHES = $Heads.Count

    $RemoteMain = @($Heads | Where-Object Ref -eq 'refs/heads/main')

    if ($RemoteMain.Count -ne 1 -or $RemoteMain[0].Sha -ne $Main) {
        throw 'Remote main changed.'
    }

    $UniqueHeads = @($Heads.Sha | Sort-Object -Unique)

    $ObjectChecks = @(
        $UniqueHeads | & $Git cat-file '--batch-check=%(objectname) %(objecttype)' 2>&1
    )

    if ($LASTEXITCODE -ne 0) {
        throw 'Remote object availability check failed.'
    }

    $Available = @(
        foreach ($Line in $ObjectChecks) {
            if ([string]$Line -match '^([0-9a-f]{40}) commit$') {
                $Matches[1]
            }
        }
    )

    $Result.REMOTE_HEADS_AVAILABLE = $Available.Count
    $Result.REMOTE_HEADS_MISSING = $UniqueHeads.Count - $Available.Count

    $MainBlobs = [System.Collections.Generic.HashSet[string]]::new()
    $RemoteObjects = [System.Collections.Generic.HashSet[string]]::new()

    foreach ($Line in (Invoke-Git @('ls-tree', '-r', $Main))) {
        if ($Line -match '^\d+ blob ([0-9a-f]{40})\s') {
            [void]$MainBlobs.Add($Matches[1])
        }
    }

    $History = @(
        $Available | & $Git rev-list --objects --stdin 2>&1
    )

    if ($LASTEXITCODE -ne 0) {
        throw 'Remote history enumeration failed.'
    }

    foreach ($Line in $History) {
        if ([string]$Line -match '^([0-9a-f]{40})(?:\s|$)') {
            [void]$RemoteObjects.Add($Matches[1])
        }
    }

    $Paths = @(Invoke-Git @(
        '-c', 'core.quotepath=false',
        'ls-files', '--others', '--exclude-standard',
        '--',
        'Development',
        'Documentation',
        'Testing/Scripts',
        'Tools',
        ':(exclude)Development/Stage/B53_INT_d43591484b76/**',
        ':(exclude)Documentation/Archive/**'
    ))

    $Result.PATHS_LISTED = $Paths.Count

    $Extensions = @(
        '.ps1', '.psm1', '.py', '.cs',
        '.js', '.cjs', '.mjs', '.ts', '.tsx',
        '.sh', '.bat', '.cmd', '.sql',
        '.md', '.patch', '.diff'
    )

    $UniqueUnmatched = [System.Collections.Generic.HashSet[string]]::new()

    foreach ($Relative in $Paths) {
        $Row = [ordered]@{
            Path = $Relative
            Size = ''
            SHA256 = ''
            GitBlob = ''
            Classification = ''
        }

        try {
            $Extension = [IO.Path]::GetExtension($Relative).ToLowerInvariant()

            if ($Extension -notin $Extensions -or
                $Relative.StartsWith('"') -or
                $Relative.EndsWith('/') -or
                $Relative -match '(?i)(^|/)(logs?|secrets?|credentials?|node_modules|\.venv|backups?|evidence)(/|$)') {
                $Row.Classification = 'EXCLUDED_SCOPE'
                $Result.EXCLUDED_OR_SKIPPED++
                continue
            }

            $FullPath = Join-Path $Root $Relative
            $File = Get-Item -LiteralPath $FullPath -Force

            if ($File.PSIsContainer -or
                ($File.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                $Row.Classification = 'SKIPPED_LINK_OR_DIRECTORY'
                $Result.EXCLUDED_OR_SKIPPED++
                continue
            }

            $Parent = $File.Directory
            $UnsafeParent = $false

            while ($null -ne $Parent -and $Parent.FullName -ne $Root) {
                if (($Parent.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
                    (Test-Path -LiteralPath (Join-Path $Parent.FullName '.git'))) {
                    $UnsafeParent = $true
                    break
                }

                $Parent = $Parent.Parent
            }

            if ($UnsafeParent -or $null -eq $Parent) {
                $Row.Classification = 'SKIPPED_NESTED_REPOSITORY_OR_LINK'
                $Result.EXCLUDED_OR_SKIPPED++
                continue
            }

            if ($File.Length -gt 10MB) {
                $Row.Classification = 'SKIPPED_LARGE_FILE'
                $Result.EXCLUDED_OR_SKIPPED++
                continue
            }

            $Digest = Get-FileDigests -Path $FullPath

            $Row.Size = $Digest.Size
            $Row.SHA256 = $Digest.SHA256
            $Row.GitBlob = $Digest.Blob

            $Result.FILES_HASHED++

            if ($MainBlobs.Contains($Digest.Blob)) {
                $Row.Classification = 'MATCH_MAIN'
                $Result.MATCH_MAIN++
            }
            elseif ($RemoteObjects.Contains($Digest.Blob)) {
                $Row.Classification = 'MATCH_REMOTE_HISTORY'
                $Result.MATCH_REMOTE_HISTORY++
            }
            else {
                $Row.Classification = 'UNMATCHED_REVIEW_REQUIRED'
                $Result.UNMATCHED_PATHS++

                if ($UniqueUnmatched.Add($Digest.SHA256)) {
                    $Result.UNMATCHED_UNIQUE_CONTENT++
                }
                else {
                    $Result.DUPLICATE_UNMATCHED_PATHS++
                }
            }
        }
        catch {
            $Row.Classification = 'READ_ERROR'
            $Result.READ_ERRORS++
        }
        finally {
            $Rows.Add([pscustomobject]$Row)
        }
    }

    if ((Invoke-Git @('rev-parse', 'HEAD')) -ne $Main) {
        throw 'Local HEAD changed during inventory.'
    }

    $RemoteAfter = (
        Invoke-Git @('ls-remote', 'origin', 'refs/heads/main')
    ) -join ''

    if (($RemoteAfter -split '\s+')[0] -ne $Main) {
        throw 'Remote main changed during inventory.'
    }

    if (@(Invoke-Git @('status', '--porcelain', '--untracked-files=no')).Count -ne 0) {
        throw 'Tracked working tree changed.'
    }

    if ($Result.READ_ERRORS -gt 0 -or
        $Result.REMOTE_HEADS_MISSING -gt 0) {
        $Result.STATUS = 'INVENTORY_PARTIAL_REVIEW_REQUIRED'
    }
    else {
        $Result.STATUS = 'PASS_SCOPED_INVENTORY'
        $Result.EXIT_STATUS = 0
    }
}
catch {
    $Result.STATUS = 'BLOCKED_OR_FAILED'
    $Result.ERROR = $_.Exception.Message
}
finally {
    $ReportHash = 'NOT_VERIFIED'
    $InventoryHash = 'NOT_VERIFIED'

    try {
        if (Test-Path -LiteralPath $RunDir) {
            throw 'Run directory already exists.'
        }

        New-Item -ItemType Directory -Path $RunDir | Out-Null

        $InventoryPath = Join-Path $RunDir 'INVENTORY.csv'
        $UnmatchedPath = Join-Path $RunDir 'UNMATCHED.csv'
        $ReportPath = Join-Path $RunDir 'RESULT.json'

        $Rows | Export-Csv -LiteralPath $InventoryPath -NoTypeInformation -Encoding utf8

        $Rows |
            Where-Object Classification -eq 'UNMATCHED_REVIEW_REQUIRED' |
            Export-Csv -LiteralPath $UnmatchedPath -NoTypeInformation -Encoding utf8

        $Logs | Set-Content -LiteralPath (Join-Path $RunDir 'GIT_CALLS.txt') -Encoding utf8

        $Result | ConvertTo-Json -Depth 5 |
            Set-Content -LiteralPath $ReportPath -Encoding utf8

        $ReportHash = (Get-FileHash -LiteralPath $ReportPath).Hash
        $InventoryHash = (Get-FileHash -LiteralPath $InventoryPath).Hash
    }
    catch {
        $Result.STATUS = 'EVIDENCE_FAILED'
        $Result.EXIT_STATUS = 1
        $Result.ERROR += " Evidence: $($_.Exception.Message)"
    }

    Write-Host "`n===== COUPLEJUDGE ASSET INVENTORY FINAL REPORT =====" -ForegroundColor Cyan

    foreach ($Key in $Result.Keys) {
        Write-Host "$Key = $($Result[$Key])"
    }

    Write-Host "EVIDENCE_DIR = $RunDir"
    Write-Host "REPORT_SHA256 = $ReportHash"
    Write-Host "INVENTORY_SHA256 = $InventoryHash"
    Write-Host "PRIVATE_DATA_UPLOAD = NOT_EXECUTED"
    Write-Host "FILE_DELETION = NOT_EXECUTED"
    Write-Host "PRODUCT_TESTS = NOT_EXECUTED"
    Write-Host "===== END FINAL REPORT =====" -ForegroundColor Cyan
}