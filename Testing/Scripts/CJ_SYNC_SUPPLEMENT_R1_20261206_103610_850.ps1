param([string]$RunId, [string]$ExpectedHash)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false

$Root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$Git = 'D:\Program Files\Git\cmd\git.exe'
$Main = '52dbf83421ed1de4021e38ce3dceb5d05bcada81'
$InputDir = Join-Path $Root 'Testing\Runs\CJ_SYNC_INVENTORY_R1_20261206_102958_132'
$InputFile = Join-Path $InputDir 'INVENTORY.csv'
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
    ORIGINAL_INVENTORY_VERIFIED = 'NO'
    ORIGINAL_EXCLUDED = 0
    REMOTE_BRANCHES = 0
    SUPPLEMENT_TARGETS = 0
    SUPPLEMENT_HASHED = 0
    SUPPLEMENT_MATCH_MAIN = 0
    SUPPLEMENT_MATCH_HISTORY = 0
    SUPPLEMENT_UNMATCHED = 0
    ARCHIVE_REVIEW = 0
    GIT_INTERNAL_LOCAL = 0
    RUNTIME_LOCAL = 0
    DIRECTORY_REVIEW = 0
    OTHER_REVIEW = 0
    READ_ERRORS = 0
    ORIGINAL_UNMATCHED_PATHS = 0
    COMBINED_UNMATCHED_PATHS = 0
    COMBINED_UNIQUE_CONTENT = 0
    COMBINED_DUPLICATES = 0
    CONTENT_REVIEW = 'PENDING'
    PUSH = 'NOT_EXECUTED'
    MERGE = 'NOT_EXECUTED'
    ERROR = ''
    RESULT_CODE = 1
}

$Rows = [System.Collections.Generic.List[object]]::new()
$Combined = [System.Collections.Generic.List[object]]::new()
$Logs = [System.Collections.Generic.List[string]]::new()

function Invoke-Git {
    param([string[]]$Arguments)

    $Output = @(& $Git @Arguments 2>&1)
    $Code = $LASTEXITCODE

    $Logs.Add("git $($Arguments -join ' ') EXIT=$Code")

    if ($Code -ne 0) {
        foreach ($Line in $Output) {
            $Logs.Add([string]$Line)
        }
        throw "Git command failed: $($Arguments[0])"
    }

    $Output | ForEach-Object { [string]$_ }
}

try {
    if ((Get-FileHash -LiteralPath $PSCommandPath).Hash -ne $ExpectedHash) {
        throw 'Source hash mismatch.'
    }

    if ((Get-FileHash -LiteralPath $Git).Hash -ne
        'C470D205517C7A53CECA321DF16A6E4549FCD52B576AB4D09536D36F26FDA5A9') {
        throw 'Git executable identity changed.'
    }

    foreach ($Path in @($InputDir, $InputFile)) {
        $Item = Get-Item -LiteralPath $Path -Force
        if ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw 'Unsafe inventory input path.'
        }
    }

    $InputHash = (Get-FileHash -LiteralPath $InputFile).Hash

    if ($InputHash -ne
        '4F2605098B7BB77E3306A7DFAD4D0A6C711294A64B5EEBAFBAFF7E38924F8354') {
        throw 'Original inventory hash mismatch.'
    }

    $Result.ORIGINAL_INVENTORY_VERIFIED = 'YES'

    Set-Location -LiteralPath $Root

    if (((Invoke-Git @('rev-parse', '--show-toplevel')) -join '').Replace('/', '\') -ne $Root) {
        throw 'Unexpected repository root.'
    }

    if ((Invoke-Git @('branch', '--show-current')) -ne 'main') {
        throw 'Current branch is not main.'
    }

    if ((Invoke-Git @('rev-parse', 'HEAD')) -ne $Main) {
        throw 'Local main changed.'
    }

    if (@(Invoke-Git @('status', '--porcelain', '--untracked-files=no')).Count -ne 0) {
        throw 'Tracked working tree is not clean.'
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

    $RemoteLines = @(Invoke-Git @('ls-remote', '--heads', 'origin'))

    $Result.REMOTE_BRANCHES = $RemoteLines.Count

    if ($RemoteLines -notcontains "$Main`trefs/heads/main") {
        throw 'Remote main changed.'
    }

    $Heads = @(
        foreach ($Line in $RemoteLines) {
            if ($Line -match '^([0-9a-f]{40})\s+refs/heads/.+$') {
                $Matches[1]
            }
            else {
                throw 'Unexpected remote ref format.'
            }
        }
    ) | Sort-Object -Unique

    $Checks = @(
        $Heads | & $Git cat-file '--batch-check=%(objectname) %(objecttype)' 2>&1
    )

    if ($LASTEXITCODE -ne 0 -or
        $Checks.Count -ne @($Heads).Count -or
        @($Checks | Where-Object {
            [string]$_ -notmatch '^[0-9a-f]{40} commit$'
        }).Count -ne 0) {
        throw 'Remote commit objects unavailable.'
    }

    $MainBlobs = [System.Collections.Generic.HashSet[string]]::new()
    $RemoteObjects = [System.Collections.Generic.HashSet[string]]::new()

    foreach ($Line in (Invoke-Git @('ls-tree', '-r', $Main))) {
        if ($Line -match '^\d+ blob ([0-9a-f]{40})\s') {
            [void]$MainBlobs.Add($Matches[1])
        }
    }

    $History = @($Heads | & $Git rev-list --objects --stdin 2>&1)

    if ($LASTEXITCODE -ne 0) {
        throw 'Remote history enumeration failed.'
    }

    foreach ($Line in $History) {
        if ([string]$Line -match '^([0-9a-f]{40})(?:\s|$)') {
            [void]$RemoteObjects.Add($Matches[1])
        }
    }

    $Inventory = @(Import-Csv -LiteralPath $InputFile)

    if ($Inventory.Count -ne 3309) {
        throw 'Original inventory row count mismatch.'
    }

    $Excluded = @(
        $Inventory | Where-Object Classification -eq 'EXCLUDED_SCOPE'
    )

    $Result.ORIGINAL_EXCLUDED = $Excluded.Count

    if ($Excluded.Count -ne 2469) {
        throw 'Excluded row count mismatch.'
    }

    foreach ($Old in ($Inventory | Where-Object Classification -eq 'UNMATCHED_REVIEW_REQUIRED')) {
        $Combined.Add([pscustomobject]@{
            Path = $Old.Path
            Size = $Old.Size
            SHA256 = $Old.SHA256
            GitBlob = $Old.GitBlob
            Origin = 'R1_INVENTORY_REUSED'
        })
    }

    $Result.ORIGINAL_UNMATCHED_PATHS = $Combined.Count

    foreach ($Old in $Excluded) {
        $Relative = $Old.Path
        $Name = ($Relative -split '/')[-1]
        $Extension = [IO.Path]::GetExtension($Name).ToLowerInvariant()

        $Row = [ordered]@{
            Path = $Relative
            Size = ''
            SHA256 = ''
            GitBlob = ''
            Classification = ''
            Error = ''
        }

        try {
            if ($Relative.EndsWith('/')) {
                $Row.Classification = 'DIRECTORY_REVIEW'
                $Result.DIRECTORY_REVIEW++
                continue
            }

            if ($Extension -eq '.zip') {
                $Row.Classification = 'ARCHIVE_REVIEW'
                $Result.ARCHIVE_REVIEW++
                continue
            }

            if ($Relative -match '(^|/)[^/]*\.git(/|$)') {
                $Row.Classification = 'GIT_INTERNAL_LOCAL'
                $Result.GIT_INTERNAL_LOCAL++
                continue
            }

            if (
                $Relative.StartsWith('Testing/Scripts/CJ_L3_P1F_R2_CHECKPOINT_TOOL_R3_OWNER/Testing/') -or
                $Extension -in @(
                    '.stdout', '.stderr', '.issued', '.consumed',
                    '.verified', '.failed', '.exit', '.check', '.argv'
                ) -or
                $Name -match '^(stdout|stderr|exit)\.txt$'
            ) {
                $Row.Classification = 'RUNTIME_LOCAL'
                $Result.RUNTIME_LOCAL++
                continue
            }

            $Eligible = (
                $Extension -in @(
                    '.scss', '.ini', '.mako', '.conf',
                    '.png', '.json', '.sha256'
                ) -or
                $Name -match '^(Dockerfile(?:\..+)?|\.dockerignore|requirements.*\.txt|.*sha256.*\.txt|.*diff\.txt|test-only-source\.txt)$'
            )

            if (-not $Eligible) {
                $Row.Classification = 'OTHER_REVIEW'
                $Result.OTHER_REVIEW++
                continue
            }

            $Result.SUPPLEMENT_TARGETS++

            $FullPath = [IO.Path]::GetFullPath(
                (Join-Path $Root $Relative)
            )

            if (-not $FullPath.StartsWith(
                "$Root\",
                [StringComparison]::OrdinalIgnoreCase
            )) {
                throw 'Path outside project root.'
            }

            $File = Get-Item -LiteralPath $FullPath -Force

            if ($File.PSIsContainer -or
                ($File.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw 'Unsafe file or link.'
            }

            $Parent = $File.Directory

            while ($null -ne $Parent -and $Parent.FullName -ne $Root) {
                if (($Parent.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
                    (Test-Path -LiteralPath (Join-Path $Parent.FullName '.git'))) {
                    throw 'Nested repository or linked directory.'
                }
                $Parent = $Parent.Parent
            }

            if ($null -eq $Parent -or $File.Length -gt 10MB) {
                throw 'File outside permitted scope.'
            }

            $Bytes = [IO.File]::ReadAllBytes($FullPath)

            $After = Get-Item -LiteralPath $FullPath -Force

            if ($File.Length -ne $Bytes.Length -or
                $File.LastWriteTimeUtc -ne $After.LastWriteTimeUtc -or
                $File.Length -ne $After.Length) {
                throw 'File changed during hashing.'
            }

            $SHA256 = [Convert]::ToHexString(
                [Security.Cryptography.SHA256]::HashData($Bytes)
            ).ToLowerInvariant()

            $SHA1 = [Security.Cryptography.IncrementalHash]::CreateHash(
                [Security.Cryptography.HashAlgorithmName]::SHA1
            )

            try {
                $Header = "blob $($Bytes.Length)" + [char]0

                $SHA1.AppendData(
                    [Text.Encoding]::ASCII.GetBytes($Header)
                )

                $SHA1.AppendData($Bytes)

                $Blob = [Convert]::ToHexString(
                    $SHA1.GetHashAndReset()
                ).ToLowerInvariant()
            }
            finally {
                $SHA1.Dispose()
            }

            $Row.Size = $Bytes.Length
            $Row.SHA256 = $SHA256
            $Row.GitBlob = $Blob

            $Result.SUPPLEMENT_HASHED++

            if ($MainBlobs.Contains($Blob)) {
                $Row.Classification = 'MATCH_MAIN'
                $Result.SUPPLEMENT_MATCH_MAIN++
            }
            elseif ($RemoteObjects.Contains($Blob)) {
                $Row.Classification = 'MATCH_REMOTE_HISTORY'
                $Result.SUPPLEMENT_MATCH_HISTORY++
            }
            else {
                $Row.Classification = 'UNMATCHED_REVIEW_REQUIRED'
                $Result.SUPPLEMENT_UNMATCHED++

                $Combined.Add([pscustomobject]@{
                    Path = $Relative
                    Size = $Bytes.Length
                    SHA256 = $SHA256
                    GitBlob = $Blob
                    Origin = 'SUPPLEMENT_R1'
                })
            }
        }
        catch {
            $Row.Classification = 'READ_ERROR'
            $Row.Error = $_.Exception.Message
            $Result.READ_ERRORS++
        }
        finally {
            $Rows.Add([pscustomobject]$Row)
        }
    }

    $Result.COMBINED_UNMATCHED_PATHS = $Combined.Count

    $Unique = @(
        $Combined |
            Group-Object SHA256 |
            ForEach-Object { $_.Group[0] }
    )

    $Result.COMBINED_UNIQUE_CONTENT = $Unique.Count

    $Result.COMBINED_DUPLICATES =
        $Combined.Count - $Unique.Count

    if ((Invoke-Git @('rev-parse', 'HEAD')) -ne $Main) {
        throw 'Local main changed during review.'
    }

    if (@(Invoke-Git @('status', '--porcelain', '--untracked-files=no')).Count -ne 0) {
        throw 'Tracked working tree changed.'
    }

    $RemoteAfter = @(Invoke-Git @('ls-remote', '--heads', 'origin'))

    if (@(Compare-Object ($RemoteLines | Sort-Object) ($RemoteAfter | Sort-Object)).Count -ne 0) {
        throw 'Remote branches changed during comparison.'
    }

    if ($Result.READ_ERRORS -eq 0) {
        $Result.STATUS = 'PASS_SCOPED_SUPPLEMENT'
        $Result.RESULT_CODE = 0
    }
    else {
        $Result.STATUS = 'PARTIAL_REVIEW_REQUIRED'
    }
}
catch {
    $Result.STATUS = 'BLOCKED_OR_FAILED'
    $Result.ERROR = $_.Exception.Message
}
finally {
    $ReportHash = 'NOT_VERIFIED'
    $CombinedHash = 'NOT_VERIFIED'
    $SupplementHash = 'NOT_VERIFIED'

    try {
        if (Test-Path -LiteralPath $RunDir) {
            throw 'Run directory already exists.'
        }

        New-Item -ItemType Directory -Path $RunDir | Out-Null

        $Rows | Export-Csv -LiteralPath (
            Join-Path $RunDir 'SUPPLEMENT.csv'
        ) -NoTypeInformation -Encoding utf8

        $Combined | Export-Csv -LiteralPath (
            Join-Path $RunDir 'COMBINED_UNMATCHED.csv'
        ) -NoTypeInformation -Encoding utf8

        $Combined |
            Group-Object SHA256 |
            ForEach-Object { $_.Group[0] } |
            Export-Csv -LiteralPath (
                Join-Path $RunDir 'UNIQUE_REVIEW.csv'
            ) -NoTypeInformation -Encoding utf8

        $Logs | Set-Content -LiteralPath (
            Join-Path $RunDir 'GIT_CALLS.txt'
        ) -Encoding utf8

        $ReportPath = Join-Path $RunDir 'RESULT.json'

        $Result | ConvertTo-Json -Depth 5 |
            Set-Content -LiteralPath $ReportPath -Encoding utf8

        $ReportHash = (Get-FileHash -LiteralPath $ReportPath).Hash

        $CombinedHash = (Get-FileHash -LiteralPath (
            Join-Path $RunDir 'COMBINED_UNMATCHED.csv'
        )).Hash

        $SupplementHash = (Get-FileHash -LiteralPath (
            Join-Path $RunDir 'SUPPLEMENT.csv'
        )).Hash
    }
    catch {
        $Result.STATUS = 'EVIDENCE_FAILED'
        $Result.RESULT_CODE = 1
        $Result.ERROR += " Evidence: $($_.Exception.Message)"
    }

    Write-Host "`n===== COUPLEJUDGE SUPPLEMENT FINAL REPORT =====" -ForegroundColor Cyan

    foreach ($Key in $Result.Keys) {
        Write-Host "$Key = $($Result[$Key])"
    }

    Write-Host "EVIDENCE_DIR = $RunDir"
    Write-Host "REPORT_SHA256 = $ReportHash"
    Write-Host "SUPPLEMENT_SHA256 = $SupplementHash"
    Write-Host "COMBINED_SHA256 = $CombinedHash"
    Write-Host "ARCHIVES_EXTRACTED = NO"
    Write-Host "FILES_DELETED = NO"
    Write-Host "PRIVATE_DATA_UPLOAD = NO"
    Write-Host "PRODUCT_TESTS = NOT_EXECUTED"
    Write-Host "===== END FINAL REPORT =====" -ForegroundColor Cyan
}