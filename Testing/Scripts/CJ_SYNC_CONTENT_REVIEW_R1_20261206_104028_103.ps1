param([string]$RunId, [string]$ExpectedHash)

$ErrorActionPreference = 'Stop'
$Root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$Git = 'D:\Program Files\Git\cmd\git.exe'
$Main = '52dbf83421ed1de4021e38ce3dceb5d05bcada81'

$InputDir = Join-Path $Root 'Testing\Runs\CJ_SYNC_SUPPLEMENT_R1_20261206_103610_850'
$InputFile = Join-Path $InputDir 'UNIQUE_REVIEW.csv'
$RunDir = Join-Path $Root "Testing\Runs\$RunId"
$ReviewDir = Join-Path $RunDir 'LOCAL_REVIEW_ONLY'

$Result = [ordered]@{
    RUN_ID = $RunId
    STATUS = 'PENDING'
    SOURCE_PATH = $PSCommandPath
    SOURCE_SHA256 = $ExpectedHash
    REVIEWED_MAIN = $Main
    REGISTRY_BLOB = 'acb6b2ad8f5a7e1c9d5b81c7b9559b3005219828'
    LL_BLOB = '1fe3478103285946ef95881619edc2158f83e3ab'
    INPUT_VERIFIED = 'NO'
    UNIQUE_CONTENT = 0
    REVIEW_TARGETS = 0
    VERIFIED_COPIES = 0
    HELD_FOR_SEPARATE_REVIEW = 0
    HASH_MISMATCH = 0
    READ_ERRORS = 0
    CONTENT_APPROVAL = 'PENDING'
    ORIGINAL_FILES_DELETED = 'NO'
    PUSH = 'NOT_EXECUTED'
    MERGE = 'NOT_EXECUTED'
    ERROR = ''
    RESULT_CODE = 1
}

$Rows = [System.Collections.Generic.List[object]]::new()

function Assert-SafeFile {
    param([string]$Path)

    $FullPath = [IO.Path]::GetFullPath($Path)

    if (-not $FullPath.StartsWith(
        "$Root\",
        [StringComparison]::OrdinalIgnoreCase
    )) {
        throw 'Path outside project root.'
    }

    $Item = Get-Item -LiteralPath $FullPath -Force

    if ($Item.PSIsContainer -or
        ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Unsafe file.'
    }

    $Parent = $Item.Directory

    while ($null -ne $Parent -and $Parent.FullName -ne $Root) {
        if (($Parent.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
            (Test-Path -LiteralPath (Join-Path $Parent.FullName '.git'))) {
            throw 'Nested repository or linked directory.'
        }

        $Parent = $Parent.Parent
    }

    if ($null -eq $Parent) {
        throw 'Invalid parent directory.'
    }

    return $FullPath
}

$RunCreated = $false

try {
    if ((Get-FileHash -LiteralPath $PSCommandPath).Hash -ne $ExpectedHash) {
        throw 'Source hash mismatch.'
    }

    if ((Get-FileHash -LiteralPath $Git).Hash -ne
        'C470D205517C7A53CECA321DF16A6E4549FCD52B576AB4D09536D36F26FDA5A9') {
        throw 'Git executable identity changed.'
    }

    Set-Location -LiteralPath $Root

    $Head = & $Git rev-parse HEAD

    if ($LASTEXITCODE -ne 0 -or $Head -ne $Main) {
        throw 'Local main baseline changed.'
    }

    $InputFile = Assert-SafeFile $InputFile

    $InputHash = (Get-FileHash -LiteralPath $InputFile).Hash

    if ($InputHash -ne
        'DD5E5618EEDD1C3A9688BDE179D145E8626532E7319440F559D6A00E52ACF42E') {
        throw 'Review inventory hash mismatch.'
    }

    $Result.INPUT_VERIFIED = 'YES'

    $Inventory = @(Import-Csv -LiteralPath $InputFile)
    $Result.UNIQUE_CONTENT = $Inventory.Count

    if ($Inventory.Count -ne 188 -or
        @($Inventory.SHA256 | Sort-Object -Unique).Count -ne 188) {
        throw 'Unexpected unique inventory.'
    }

    if (Test-Path -LiteralPath $RunDir) {
        throw 'Run directory already exists.'
    }

    New-Item -ItemType Directory -Path $RunDir | Out-Null
    $RunCreated = $true

    New-Item -ItemType Directory -Path $ReviewDir | Out-Null

    foreach ($Entry in $Inventory) {
        $Relative = $Entry.Path
        $Name = ($Relative -split '/')[-1]

        $Row = [ordered]@{
            Path = $Relative
            SHA256 = $Entry.SHA256
            Classification = ''
            Error = ''
        }

        try {
            if (
                $Relative.StartsWith('Development/R33Evidence/') -or
                $Relative -match '/GATE_FIXTURES/|/Testing/Runs/|/Revised/' -or
                $Name -in @('results.json', 'results.sha256')
            ) {
                $Row.Classification = 'HELD_SEPARATE_REVIEW'
                $Result.HELD_FOR_SEPARATE_REVIEW++
                continue
            }

            $Result.REVIEW_TARGETS++

            if (
                $Relative -notmatch '^(Development|Documentation|Testing/Scripts)/' -or
                $Relative -match '(^|/)\.\.(/|$)|\\|:'
            ) {
                throw 'Invalid relative source path.'
            }

            $SourceFile = Assert-SafeFile (
                Join-Path $Root $Relative
            )

            $Before = (Get-FileHash -LiteralPath $SourceFile).Hash

            if ($Before -ne $Entry.SHA256) {
                $Result.HASH_MISMATCH++
                $Row.Classification = 'SOURCE_HASH_MISMATCH'
                continue
            }

            $Destination = [IO.Path]::GetFullPath(
                (Join-Path $ReviewDir $Relative)
            )

            if (-not $Destination.StartsWith(
                "$ReviewDir\",
                [StringComparison]::OrdinalIgnoreCase
            )) {
                throw 'Invalid review destination.'
            }

            $Parent = Split-Path -Parent $Destination

            [IO.Directory]::CreateDirectory($Parent) | Out-Null

            [IO.File]::Copy($SourceFile, $Destination, $false)

            $CopiedHash = (Get-FileHash -LiteralPath $Destination).Hash
            $SourceAfter = (Get-FileHash -LiteralPath $SourceFile).Hash

            if ($CopiedHash -ne $Entry.SHA256 -or
                $SourceAfter -ne $Entry.SHA256) {
                $Result.HASH_MISMATCH++
                $Row.Classification = 'COPY_HASH_MISMATCH'
                continue
            }

            $Row.Classification = 'VERIFIED_LOCAL_COPY'
            $Result.VERIFIED_COPIES++
        }
        catch {
            $Row.Classification = 'READ_OR_COPY_ERROR'
            $Row.Error = $_.Exception.Message
            $Result.READ_ERRORS++
        }
        finally {
            $Rows.Add([pscustomobject]$Row)
        }
    }

    if (
        $Result.VERIFIED_COPIES -eq 159 -and
        $Result.HELD_FOR_SEPARATE_REVIEW -eq 29 -and
        $Result.HASH_MISMATCH -eq 0 -and
        $Result.READ_ERRORS -eq 0
    ) {
        $Result.STATUS = 'PASS_SCOPED_REVIEW_COLLECTION'
        $Result.RESULT_CODE = 0
    }
    else {
        $Result.STATUS = 'PARTIAL_REVIEW_COLLECTION'
    }
}
catch {
    $Result.STATUS = 'BLOCKED_OR_FAILED'
    $Result.ERROR = $_.Exception.Message
}
finally {
    $ReportHash = 'NOT_VERIFIED'
    $ManifestHash = 'NOT_VERIFIED'

    try {
        if (-not $RunCreated) {
            throw 'Evidence directory was not created.'
        }

        $ManifestPath = Join-Path $RunDir 'REVIEW_MANIFEST.csv'

        $Rows | Export-Csv -LiteralPath $ManifestPath `
            -NoTypeInformation -Encoding utf8

        $ReportPath = Join-Path $RunDir 'RESULT.json'

        $Result | ConvertTo-Json -Depth 5 |
            Set-Content -LiteralPath $ReportPath -Encoding utf8

        $ReportHash = (Get-FileHash -LiteralPath $ReportPath).Hash
        $ManifestHash = (Get-FileHash -LiteralPath $ManifestPath).Hash
    }
    catch {
        $Result.STATUS = 'EVIDENCE_FAILED'
        $Result.RESULT_CODE = 1
        $Result.ERROR += " Evidence: $($_.Exception.Message)"
    }

    Write-Host "`n===== COUPLEJUDGE CONTENT REVIEW FINAL REPORT =====" -ForegroundColor Cyan

    foreach ($Key in $Result.Keys) {
        Write-Host "$Key = $($Result[$Key])"
    }

    Write-Host "REVIEW_DIRECTORY = $ReviewDir"
    Write-Host "EVIDENCE_DIR = $RunDir"
    Write-Host "REPORT_SHA256 = $ReportHash"
    Write-Host "MANIFEST_SHA256 = $ManifestHash"
    Write-Host "ARCHIVE_CREATED = NO"
    Write-Host "PRIVATE_DATA_UPLOAD = NO"
    Write-Host "HISTORICAL_SCRIPTS_EXECUTED = NO"
    Write-Host "PRODUCT_TESTS = NOT_EXECUTED"
    Write-Host "===== END FINAL REPORT =====" -ForegroundColor Cyan
}