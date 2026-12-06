param([string]$RunId, [string]$ExpectedHash)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false

$ProjectRoot = 'E:\Code\Unity Hub\Code\CoupleJudge'
$Git = 'D:\Program Files\Git\cmd\git.exe'

$ExpectedLocal = 'fa5334f3b8c70ded5f8afbbc963fde4638067831'
$ExpectedRemote = '52dbf83421ed1de4021e38ce3dceb5d05bcada81'

$RunDir = Join-Path $ProjectRoot "Testing\Runs\$RunId"

$Result = [ordered]@{
    RUN_ID = $RunId
    STATUS = 'PENDING'
    POWERSHELL = $PSVersionTable.PSVersion.ToString()
    SOURCE_PATH = $PSCommandPath
    SOURCE_SHA256 = ''
    REVIEWED_MAIN = $ExpectedRemote
    REGISTRY_BLOB = 'acb6b2ad8f5a7e1c9d5b81c7b9559b3005219828'
    LL_BLOB = '1fe3478103285946ef95881619edc2158f83e3ab'
    GIT_VERSION = ''
    GIT_SHA256 = ''
    LOCAL_BEFORE = ''
    REMOTE_MAIN = ''
    LOCAL_AFTER = ''
    AHEAD_BEFORE = ''
    BEHIND_BEFORE = ''
    TRACKED_CHANGES = ''
    UNTRACKED_ROOTS = ''
    COLLISION_COUNT = ''
    SYNC_RESULT = 'NOT_EXECUTED'
    FINAL_MATCH = 'NOT_VERIFIED'
    PUSH = 'NOT_EXECUTED'
    ERROR = ''
    EXIT_STATUS = 1
}

$Log = [System.Collections.Generic.List[string]]::new()

function Invoke-Git {
    param([string[]]$Arguments)

    $Output = @(& $Git @Arguments 2>&1)
    $Code = $LASTEXITCODE

    $Log.Add("git $($Arguments -join ' ')")
    foreach ($Line in $Output) {
        $Log.Add([string]$Line)
    }
    $Log.Add("EXIT=$Code")

    if ($Code -ne 0) {
        throw "Git command failed: $($Arguments[0]); EXIT=$Code"
    }

    $Output | ForEach-Object { [string]$_ }
}

try {
    $Result.SOURCE_SHA256 = (
        Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256
    ).Hash

    if ($Result.SOURCE_SHA256 -ne $ExpectedHash) {
        throw 'Source hash mismatch.'
    }

    Set-Location -LiteralPath $ProjectRoot

    if (-not (Test-Path -LiteralPath $Git -PathType Leaf)) {
        throw 'Expected Git executable not found.'
    }

    $Result.GIT_VERSION = (Invoke-Git @('--version')) -join ''
    $Result.GIT_SHA256 = (
        Get-FileHash -LiteralPath $Git -Algorithm SHA256
    ).Hash

    $Root = (Invoke-Git @('rev-parse', '--show-toplevel')) -join ''
    $Root = $Root.Replace('/', '\')

    if ($Root -ne $ProjectRoot) {
        throw 'Unexpected Git repository root.'
    }

    if ((Invoke-Git @('branch', '--show-current')) -ne 'main') {
        throw 'Current branch is not main.'
    }

    $RemoteUrl = (Invoke-Git @('remote', 'get-url', 'origin')) -join ''

    $AllowedUrls = @(
        'https://github.com/ccczzzh/CoupleJudge.git'
        'https://github.com/ccczzzh/CoupleJudge'
        'git@github.com:ccczzzh/CoupleJudge.git'
        'git@github.com:ccczzzh/CoupleJudge'
    )

    if ($RemoteUrl -notin $AllowedUrls) {
        throw 'Unexpected origin repository URL.'
    }

    $Result.LOCAL_BEFORE = (
        Invoke-Git @('rev-parse', 'HEAD')
    ) -join ''

    if ($Result.LOCAL_BEFORE -notin @($ExpectedLocal, $ExpectedRemote)) {
        throw 'Local HEAD changed since precheck.'
    }

    $Tracked = @(Invoke-Git @(
        'status', '--porcelain=v1', '--untracked-files=no'
    ))

    $Result.TRACKED_CHANGES = $Tracked.Count

    if ($Tracked.Count -ne 0) {
        throw 'Tracked working tree is not clean.'
    }

    $Untracked = @(Invoke-Git @(
        'ls-files', '--others', '--exclude-standard', '--directory'
    ))

    $ProtectedRoots = @(
        'Backups', 'Development', 'Documentation', 'Testing'
    )

    $Result.UNTRACKED_ROOTS = $Untracked.Count

    $RemoteLine = (
        Invoke-Git @('ls-remote', 'origin', 'refs/heads/main')
    ) -join ''

    $Result.REMOTE_MAIN = ($RemoteLine -split '\s+')[0]

    if ($Result.REMOTE_MAIN -ne $ExpectedRemote) {
        throw 'Remote main changed. Reconcile before updating.'
    }

    Invoke-Git @(
        'fetch', '--no-tags', 'origin',
        'refs/heads/main:refs/remotes/origin/main'
    ) | Out-Null

    $Fetched = (
        Invoke-Git @('rev-parse', 'refs/remotes/origin/main')
    ) -join ''

    if ($Fetched -ne $ExpectedRemote) {
        throw 'Fetched remote HEAD mismatch.'
    }

    $Counts = (
        (Invoke-Git @(
            'rev-list', '--left-right', '--count',
            "HEAD...$ExpectedRemote"
        )) -join ''
    ).Trim() -split '\s+'

    $Result.AHEAD_BEFORE = [int]$Counts[0]
    $Result.BEHIND_BEFORE = [int]$Counts[1]

    if ($Result.AHEAD_BEFORE -ne 0) {
        throw 'Local main contains divergent commits.'
    }

    $Incoming = @(Invoke-Git @(
        'diff', '--name-only', '--no-renames',
        'HEAD', $ExpectedRemote
    ))

    $Collisions = @(
        foreach ($File in $Incoming) {
            foreach ($RootName in $ProtectedRoots) {
                if ($File -ieq $RootName -or
                    $File.StartsWith(
                        "$RootName/",
                        [StringComparison]::OrdinalIgnoreCase
                    )) {
                    $File
                }
            }
        }
    )

    $Result.COLLISION_COUNT = $Collisions.Count

    if ($Collisions.Count -gt 0) {
        throw 'Incoming changes overlap protected directories.'
    }

    if ($Result.LOCAL_BEFORE -eq $ExpectedRemote) {
        $Result.SYNC_RESULT = 'ALREADY_CURRENT'
    }
    else {
        Invoke-Git @(
            'merge', '--ff-only', '--no-overwrite-ignore',
            '--no-edit', $ExpectedRemote
        ) | Out-Null

        $Result.SYNC_RESULT = 'FAST_FORWARD_COMPLETED'
    }

    $Result.LOCAL_AFTER = (
        Invoke-Git @('rev-parse', 'HEAD')
    ) -join ''

    $RemoteAfter = (
        Invoke-Git @('ls-remote', 'origin', 'refs/heads/main')
    ) -join ''

    $RemoteAfter = ($RemoteAfter -split '\s+')[0]

    if ($Result.LOCAL_AFTER -ne $RemoteAfter) {
        throw 'Final local and remote HEAD mismatch.'
    }

    $AfterChanges = @(Invoke-Git @(
        'status', '--porcelain=v1', '--untracked-files=no'
    ))

    if ($AfterChanges.Count -ne 0) {
        throw 'Tracked working tree changed unexpectedly.'
    }

    $Result.FINAL_MATCH = 'YES'
    $Result.STATUS = 'PASS_SCOPED_MAIN_SYNC'
    $Result.EXIT_STATUS = 0
}
catch {
    $Result.STATUS = 'BLOCKED_OR_FAILED'
    $Result.ERROR = $_.Exception.Message
}
finally {
    try {
        if (Test-Path -LiteralPath $RunDir) {
            throw 'Run directory already exists.'
        }

        New-Item -ItemType Directory -Path $RunDir |
            Out-Null

        $ReportPath = Join-Path $RunDir 'RESULT.json'
        $LogPath = Join-Path $RunDir 'GIT_OUTPUT.txt'

        $Log | Set-Content -LiteralPath $LogPath -Encoding utf8

        $Result | ConvertTo-Json -Depth 5 |
            Set-Content -LiteralPath $ReportPath -Encoding utf8

        $ReportHash = (
            Get-FileHash -LiteralPath $ReportPath -Algorithm SHA256
        ).Hash
    }
    catch {
        $Result.STATUS = 'EVIDENCE_FAILED'
        $Result.EXIT_STATUS = 1
        $Result.ERROR += " Evidence error: $($_.Exception.Message)"
        $ReportHash = 'NOT_VERIFIED'
    }

    Write-Host "`n===== COUPLEJUDGE MAIN SYNC FINAL REPORT =====" -ForegroundColor Cyan

    foreach ($Key in $Result.Keys) {
        Write-Host "$Key = $($Result[$Key])"
    }

    Write-Host "EVIDENCE_DIR = $RunDir"
    Write-Host "REPORT_SHA256 = $ReportHash"
    Write-Host "PRIVATE_ASSET_UPLOAD = NOT_EXECUTED"
    Write-Host "BRANCH_DELETION = NOT_EXECUTED"
    Write-Host "DOCKER_DATABASE = NOT_REQUESTED"
    Write-Host "PRODUCT_TESTS = NOT_EXECUTED"

    Write-Host "===== END FINAL REPORT =====" -ForegroundColor Cyan
}