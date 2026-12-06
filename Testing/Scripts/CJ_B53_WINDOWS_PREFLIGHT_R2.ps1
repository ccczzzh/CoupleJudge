#Requires -Version 7.6.10

param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

Write-Host "===== B5.3 WINDOWS PREFLIGHT R2 =====" -ForegroundColor Cyan

$ProjectRoot = 'E:\Code\Unity Hub\Code\CoupleJudge'
$GitExe = 'D:\Program Files\Git\cmd\git.exe'

$ExpectedPS = '7.6.10'
$ExpectedGit = 'git version 2.55.0.windows.4'
$ExpectedMain = 'f6ff398ae7d953fe2917eb1057907285df4fb15a'
$ExpectedOrigin = 'https://github.com/ccczzzh/CoupleJudge'

$Stage = 'INITIAL'
$Result = 'BLOCKED'

function Invoke-CheckedGit {
    param(
        [Parameter(Mandatory)]
        [string[]]$Arguments
    )

    $output = & $GitExe -C $ProjectRoot @Arguments 2>$null
    $code = $LASTEXITCODE

    if ($code -ne 0) {
        throw "GIT_EXIT_$code"
    }

    return $output
}

function Assert-ExactPath {
    param(
        [Parameter(Mandatory)]
        [string]$Path
    )

    $current = [System.IO.Path]::GetFullPath($Path)

    while ($current) {
        $item = Get-Item -LiteralPath $current -Force

        if ($item.Attributes -band
            [System.IO.FileAttributes]::ReparsePoint) {
            throw 'UNEXPECTED_REPARSE_POINT'
        }

        $current = [System.IO.Path]::GetDirectoryName($current)
    }
}

try {
    $Stage = 'POWERSHELL'

    if ($PSVersionTable.PSEdition -ne 'Core' -or
        $PSVersionTable.PSVersion.ToString() -ne $ExpectedPS) {
        throw 'POWERSHELL_VERSION_MISMATCH'
    }

    if (-not $IsWindows) {
        throw 'WINDOWS_REQUIRED'
    }

    Write-Host "POWERSHELL=$($PSVersionTable.PSVersion)"
    Write-Host "PSEDITION=$($PSVersionTable.PSEdition)"
    Write-Host "EXECUTION_POLICY=$(Get-ExecutionPolicy)"

    $Stage = 'PATH_VALIDATION'

    Assert-ExactPath -Path $ProjectRoot
    Assert-ExactPath -Path $GitExe

    if (-not (Test-Path -LiteralPath $GitExe -PathType Leaf)) {
        throw 'GIT_EXECUTABLE_NOT_FOUND'
    }

    $Stage = 'SOURCE_PRESERVATION'

    if (-not $PSCommandPath) {
        throw 'SAVED_SCRIPT_REQUIRED'
    }

    $ScriptDir = Join-Path $ProjectRoot 'Testing\Scripts'
    Assert-ExactPath -Path $PSCommandPath

    $actualScriptDir = Split-Path -Parent $PSCommandPath

    if ($actualScriptDir -ne $ScriptDir) {
        throw 'SCRIPT_LOCATION_MISMATCH'
    }

    $SourceHash = (Get-FileHash -LiteralPath $PSCommandPath `
        -Algorithm SHA256).Hash

    $SourceBytes = (Get-Item -LiteralPath $PSCommandPath).Length

    $parseTokens = $null
    $parseErrors = $null

    $null = [System.Management.Automation.Language.Parser]::ParseFile(
        $PSCommandPath,
        [ref]$parseTokens,
        [ref]$parseErrors
    )

    if ($parseErrors.Count -ne 0) {
        throw 'POWERSHELL_PARSER_FAILED'
    }

    Write-Host "SOURCE_SHA256=$SourceHash"
    Write-Host "SOURCE_BYTES=$SourceBytes"
    Write-Host 'SOURCE_PARSER=PASS'

    $Stage = 'GIT_IDENTITY'

    $GitVersion = & $GitExe --version 2>$null

    if ($LASTEXITCODE -ne 0 -or
        $GitVersion -ne $ExpectedGit) {
        throw 'GIT_RUNTIME_VERSION_MISMATCH'
    }

    $GitHash = (Get-FileHash -LiteralPath $GitExe `
        -Algorithm SHA256).Hash

    Write-Host "GIT_VERSION=$GitVersion"
    Write-Host "GIT_SHA256=$GitHash"

    $Stage = 'REPOSITORY_IDENTITY'

    $actualRoot = Invoke-CheckedGit -Arguments @(
        'rev-parse', '--show-toplevel'
    )

    $actualRoot = [System.IO.Path]::GetFullPath($actualRoot)

    if ($actualRoot -ne $ProjectRoot) {
        throw 'REPOSITORY_ROOT_MISMATCH'
    }

    $origin = Invoke-CheckedGit -Arguments @(
        'config', '--get', 'remote.origin.url'
    )

    if ($origin -ne $ExpectedOrigin -and
        $origin -ne "$ExpectedOrigin.git") {
        throw 'ORIGIN_MISMATCH'
    }

    Write-Host 'PROJECT_ROOT=MATCH'
    Write-Host 'ORIGIN=MATCH'

    $Stage = 'REMOTE_BASELINE'

    $env:GIT_TERMINAL_PROMPT = '0'

    $remote = Invoke-CheckedGit -Arguments @(
        'ls-remote', '--exit-code',
        'origin', 'refs/heads/main'
    )

    if ($remote -notmatch '^([0-9a-f]{40})\s+refs/heads/main$') {
        throw 'REMOTE_HEAD_INVALID'
    }

    $RemoteMain = $Matches[1]

    Write-Host "REMOTE_MAIN=$RemoteMain"
    Write-Host "EXPECTED_MAIN=$ExpectedMain"

    if ($RemoteMain -ne $ExpectedMain) {
        throw 'REMOTE_BASELINE_CHANGED'
    }

    $Stage = 'LOCAL_STATE'

    $LocalHead = Invoke-CheckedGit -Arguments @(
        'rev-parse', 'HEAD'
    )

    $LocalBranch = Invoke-CheckedGit -Arguments @(
        'branch', '--show-current'
    )

    $tracked = @(Invoke-CheckedGit -Arguments @(
        '--no-optional-locks',
        'status', '--porcelain=v1',
        '--untracked-files=no'
    ))

    $worktrees = @(Invoke-CheckedGit -Arguments @(
        'worktree', 'list', '--porcelain'
    ))

    $worktreeCount = @(
        $worktrees | Where-Object {
            $_ -match '^worktree '
        }
    ).Count

    Write-Host "LOCAL_HEAD=$LocalHead"
    Write-Host "LOCAL_BRANCH=$LocalBranch"
    Write-Host "TRACKED_CHANGE_COUNT=$($tracked.Count)"
    Write-Host "WORKTREE_COUNT=$worktreeCount"
    Write-Host 'UNTRACKED_STATE=NOT_SCANNED'

    $Stage = 'BUILD_INPUTS'

    $RequiredFiles = @(
        'backend\requirements.txt',
        'backend\requirements-mysql.txt',
        'frontend\package.json',
        'frontend\package-lock.json'
    )

    $missingFiles = 0

    foreach ($relative in $RequiredFiles) {
        $path = Join-Path $ProjectRoot $relative

        if (Test-Path -LiteralPath $path -PathType Leaf) {
            Assert-ExactPath -Path $path
            Write-Host "MANIFEST_PRESENT=$relative"
        }
        else {
            $missingFiles++
            Write-Host "MANIFEST_MISSING=$relative"
        }
    }

    $Stage = 'DEPENDENCY_INVENTORY'

    $DependencyPaths = @(
        'frontend\node_modules\@tarojs\cli\package.json',
        'frontend\node_modules\@tarojs\runtime\package.json',
        'frontend\node_modules\@tarojs\webpack5-runner\package.json',
        'frontend\node_modules\react\package.json'
    )

    $missingDependencies = 0

    foreach ($relative in $DependencyPaths) {
        $path = Join-Path $ProjectRoot $relative

        if (Test-Path -LiteralPath $path -PathType Leaf) {
            Assert-ExactPath -Path $path
            Write-Host "DEPENDENCY_PRESENT=$relative"
        }
        else {
            $missingDependencies++
            Write-Host "DEPENDENCY_MISSING=$relative"
        }
    }

    foreach ($name in @('node.exe', 'npm.cmd', 'python.exe')) {
        $command = Get-Command $name `
            -CommandType Application `
            -ErrorAction SilentlyContinue |
            Select-Object -First 1

        if ($null -ne $command) {
            Write-Host "TOOL_${name}=FOUND"
        }
        else {
            Write-Host "TOOL_${name}=NOT_FOUND"
        }
    }

    $Stage = 'FINAL_INTEGRITY'

    $FinalSourceHash = (Get-FileHash `
        -LiteralPath $PSCommandPath `
        -Algorithm SHA256).Hash

    if ($FinalSourceHash -ne $SourceHash) {
        throw 'SCRIPT_CHANGED_DURING_PREFLIGHT'
    }

    if ($LocalHead -ne $ExpectedMain -or
        $tracked.Count -ne 0 -or
        $missingFiles -ne 0 -or
        $missingDependencies -ne 0) {

        $Result = 'INVENTORY_COMPLETE_REVIEW_REQUIRED'
    }
    else {
        $Result = 'INVENTORY_COMPLETE'
    }

    $Stage = 'COMPLETE'
}
catch {
    Write-Host "ERROR_STAGE=$Stage" -ForegroundColor Red
    Write-Host "ERROR=$($_.Exception.Message)" -ForegroundColor Red
}
finally {
    Remove-Item Env:GIT_TERMINAL_PROMPT `
        -ErrorAction SilentlyContinue

    Write-Host ''
    Write-Host '===== FINAL RESULT =====' -ForegroundColor Cyan
    Write-Host "STATUS=$Result"
    Write-Host "STAGE=$Stage"
    Write-Host 'PRODUCT_SOURCE_CHANGED=NO'
    Write-Host 'GIT_PUSH=NOT_EXECUTED'
    Write-Host 'DOCKER=NOT_ACCESSED'
    Write-Host 'DATABASE=NOT_ACCESSED'
    Write-Host 'F_DRIVE=NOT_ACCESSED'
    Write-Host 'BACKEND_TEST=NOT_EXECUTED'
    Write-Host 'TARO_BUILD=NOT_EXECUTED'
    Write-Host 'FULL_INTEGRATION=BLOCKED'
    Write-Host 'R1_2=PAUSED'
    Write-Host 'RELEASE_GATE=V1_NO_GO'
}

if ($Result -eq 'BLOCKED') {
    exit 1
}

exit 0
