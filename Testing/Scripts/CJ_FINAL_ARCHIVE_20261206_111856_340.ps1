param([string]$RunId, [string]$ExpectedHash)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false

$Root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$Git = 'D:\Program Files\Git\cmd\git.exe'
$Main = 'b77938e05ddfabf3009fbff61179fec05bb7965c'
$Archive = Join-Path $Root 'archive\2026-12-06-final-sync'
$RunDir = Join-Path $Root "Testing\Runs\$RunId"

$Rows = [System.Collections.Generic.List[object]]::new()
$KnownBlobs = [System.Collections.Generic.HashSet[string]]::new()
$Status = 'PENDING'
$Failure = ''

function Invoke-Git {
    param([string[]]$Arguments)

    $Output = @(& $Git @Arguments 2>&1)

    if ($LASTEXITCODE -ne 0) {
        throw "Git command failed: $($Arguments[0])"
    }

    $Output | ForEach-Object { [string]$_ }
}

function Record-Asset {
    param($Path, $Result, $Hash = '')

    $Rows.Add([pscustomobject]@{
        Path = $Path
        Classification = $Result
        SHA256 = $Hash
    })
}

function Scan-Folder {
    param([string]$Folder)

    $RelativeFolder = $Folder.Substring($Root.Length + 1)

    try {
        $Item = Get-Item -LiteralPath $Folder -Force

        if ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            Record-Asset $RelativeFolder 'LINK_HELD'
            return
        }

        if (
            (Test-Path -LiteralPath (Join-Path $Folder 'HEAD') -PathType Leaf) -and
            (Test-Path -LiteralPath (Join-Path $Folder 'objects') -PathType Container) -and
            (Test-Path -LiteralPath (Join-Path $Folder 'refs') -PathType Container)
        ) {
            Record-Asset $RelativeFolder 'BARE_GIT_REPOSITORY_HELD'
            return
        }

        foreach ($File in (Get-ChildItem -LiteralPath $Folder -Force)) {

            $Relative = $File.FullName.Substring($Root.Length + 1)

            if ($File.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                Record-Asset $Relative 'LINK_HELD'
                continue
            }

            if ($File.Name -eq '.git') {
                Record-Asset $Relative 'GIT_METADATA_EXCLUDED'
                continue
            }

            if ($File.PSIsContainer) {
                if ($File.Name -in @(
                    'node_modules', '.venv', '__pycache__',
                    'bin', 'obj', 'logs', 'Backups',
                    '.cache', 'dist', 'Evidence'
                )) {
                    Record-Asset $Relative 'LOCAL_DIRECTORY_HELD'
                }
                else {
                    Scan-Folder $File.FullName
                }

                continue
            }

            try {
                $Allowed = @(
                    '.py', '.ps1', '.psm1', '.cs',
                    '.js', '.jsx', '.ts', '.tsx',
                    '.cjs', '.mjs', '.css', '.scss',
                    '.html', '.md', '.ini', '.conf',
                    '.yaml', '.yml', '.toml', '.mako',
                    '.sh', '.bat', '.cmd', '.xml'
                )

                if (
                    $File.Name -match '(?i)(credential|secret|password|private|\.env|token|dump)' -or
                    $File.Length -gt 10MB
                ) {
                    Record-Asset $Relative 'MANUAL_REVIEW_REQUIRED'
                    continue
                }

                if (
                    $File.Extension -notin $Allowed -and
                    $File.Name -notmatch '^(Dockerfile|package\.json|package-lock\.json|tsconfig.*\.json|requirements.*\.txt)$'
                ) {
                    Record-Asset $Relative 'OTHER_FILE_HELD'
                    continue
                }

                $Text = [IO.File]::ReadAllText($File.FullName)

                if (
                    $Text -match '-----BEGIN .*PRIVATE KEY-----' -or
                    $Text -match '(?i)gh[pousr]_[a-z0-9]{20,}' -or
                    $Text -match '(?i)github_pat_[a-z0-9_]+' -or
                    $Text -match '(?i)AKIA[A-Z0-9]{16}' -or
                    $Text -match '(?i)https?://[^/\s]+:[^@\s]+@' -or
                    $Text -match '(?i)(password|api_key|secret|token)\s*[:=]\s*["''][^"''\r\n]+["'']'
                ) {
                    Record-Asset $Relative 'POSSIBLE_SENSITIVE_CONTENT'
                    continue
                }

                $Blob = (
                    Invoke-Git @(
                        'hash-object', '--no-filters', '--',
                        $File.FullName
                    )
                ) -join ''

                if ($KnownBlobs.Contains($Blob)) {
                    Record-Asset $Relative 'IDENTICAL_CONTENT_EXISTS'
                    continue
                }

                $Hash = (Get-FileHash -LiteralPath $File.FullName).Hash

                $Destination = Join-Path $Archive $Relative

                [IO.Directory]::CreateDirectory(
                    (Split-Path -Parent $Destination)
                ) | Out-Null

                [IO.File]::Copy(
                    $File.FullName,
                    $Destination,
                    $false
                )

                if ((Get-FileHash -LiteralPath $Destination).Hash -ne $Hash) {
                    throw 'Copied file hash mismatch.'
                }

                [void]$KnownBlobs.Add($Blob)

                Record-Asset $Relative 'COPIED_FOR_REVIEW' $Hash
            }
            catch {
                Record-Asset $Relative 'FILE_ERROR'
            }
        }
    }
    catch {
        Record-Asset $RelativeFolder 'DIRECTORY_ERROR'
    }
}

try {
    Set-Location -LiteralPath $Root

    if ((Get-FileHash -LiteralPath $PSCommandPath).Hash -ne $ExpectedHash) {
        throw 'Script hash mismatch.'
    }

    if ((Get-FileHash -LiteralPath $Git).Hash -ne
        'C470D205517C7A53CECA321DF16A6E4549FCD52B576AB4D09536D36F26FDA5A9') {
        throw 'Git identity changed.'
    }

    if ((Invoke-Git @('branch', '--show-current')) -ne 'main') {
        throw 'Current branch is not main.'
    }

    if ((Invoke-Git @('rev-parse', 'HEAD')) -ne $Main) {
        throw 'Local main changed.'
    }

    $Remote = Invoke-Git @(
        'ls-remote', 'origin', 'refs/heads/main'
    )

    if (($Remote -split '\s+')[0] -ne $Main) {
        throw 'Remote main changed.'
    }

    if (Test-Path -LiteralPath $Archive) {
        throw 'Archive directory already exists.'
    }

    $Targets = @(
        Invoke-Git @('status', '--short', '--untracked-files=normal') |
            Where-Object {
                $_ -match '^\?\? (Development|Testing)/.+/$'
            } |
            ForEach-Object {
                $_.Substring(3)
            }
    )

    if ($Targets.Count -ne 14) {
        throw "Expected 14 directories; found $($Targets.Count)."
    }

    foreach ($Line in (Invoke-Git @('ls-tree', '-r', 'HEAD'))) {
        if ($Line -match '^\d+ blob ([0-9a-f]{40})\s') {
            [void]$KnownBlobs.Add($Matches[1])
        }
    }

    foreach ($Relative in $Targets) {
        $Folder = [IO.Path]::GetFullPath(
            (Join-Path $Root $Relative)
        )

        if (-not $Folder.StartsWith(
            "$Root\",
            [StringComparison]::OrdinalIgnoreCase
        )) {
            throw 'Unsafe folder path.'
        }

        Scan-Folder $Folder
    }

    if (@($Rows | Where-Object {
        $_.Classification -like '*ERROR'
    }).Count -gt 0) {
        $Status = 'PARTIAL_REVIEW_REQUIRED'
    }
    else {
        $Status = 'COLLECTION_COMPLETE_REVIEW_REQUIRED'
    }
}
catch {
    $Status = 'BLOCKED_OR_FAILED'
    $Failure = $_.Exception.Message
}
finally {
    $ManifestHash = 'NOT_VERIFIED'

    try {
        New-Item -ItemType Directory -Path $RunDir |
            Out-Null

        $Manifest = Join-Path $RunDir 'ARCHIVE_MANIFEST.csv'

        $Rows | Export-Csv -LiteralPath $Manifest `
            -NoTypeInformation -Encoding utf8

        $ManifestHash = (Get-FileHash -LiteralPath $Manifest).Hash
    }
    catch {
        $Status = 'EVIDENCE_FAILED'
        $Failure += " $($_.Exception.Message)"
    }

    Write-Host "`n===== COUPLEJUDGE FINAL ARCHIVE REPORT =====" -ForegroundColor Cyan

    Write-Host "STATUS = $Status"
    Write-Host "SOURCE_SHA256 = $ExpectedHash"
    Write-Host "REVIEWED_MAIN = $Main"
    Write-Host "ARCHIVE = $Archive"
    Write-Host "MANIFEST_SHA256 = $ManifestHash"

    $Rows |
        Group-Object Classification |
        ForEach-Object {
            Write-Host "$($_.Name) = $($_.Count)"
        }

    Write-Host "EVIDENCE_DIR = $RunDir"
    Write-Host "ERROR = $Failure"
    Write-Host 'ORIGINAL_FILES_DELETED = NO'
    Write-Host 'BRANCH_CREATED = NO'
    Write-Host 'CONTENT_APPROVAL = PENDING'
    Write-Host 'PUSH = NOT_EXECUTED'
    Write-Host "===== END FINAL REPORT =====" -ForegroundColor Cyan
}