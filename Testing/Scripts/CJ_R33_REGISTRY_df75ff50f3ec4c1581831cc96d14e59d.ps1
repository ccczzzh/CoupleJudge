param(
    [Parameter(Mandatory)]
    [string]$Root,

    [Parameter(Mandatory)]
    [string]$Id,

    [Parameter(Mandatory)]
    [string]$Evidence
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false

$Base = '0aba977789a7cc1e876374dd772050cd325e9daa'
$Main = 'bff9040bab625c2b0ea465e6e6e603f0afd02ba9'
$Branch = 'ai/windows/b53-f06-r33'
$Folder = 'Development/Review/B53_F06_R33'
$Wt = Join-Path $Root "Development\Stage\R33_Registry_$Id"
$TestRun = 'pr75-registry-' + $Id.Substring(0,16)
$TestDir = Join-Path $Root "Testing\Runs\$TestRun"

$NewHead = ''
$Changed = @()
$Tests = @()
$TestExit = 'NOT_EXECUTED'
$Status = 'BLOCKED'
$Failure = ''

function Require {
    param([bool]$Condition, [string]$Message)
    if (-not $Condition) {
        throw $Message
    }
}

function Invoke-Git {
    param([string]$Repo, [string[]]$Arguments)

    $Result = @(
        & $script:GitExe --no-replace-objects -C $Repo @Arguments
    )

    if ($LASTEXITCODE -ne 0) {
        throw ('GIT_FAILED: ' + ($Arguments -join ' '))
    }

    $Result
}

function Replace-ExactlyOnce {
    param(
        [string]$Text,
        [string]$Old,
        [string]$New
    )

    $First = $Text.IndexOf(
        $Old, [StringComparison]::Ordinal
    )

    Require ($First -ge 0) 'EXPECTED_SOURCE_NOT_FOUND'

    $Second = $Text.IndexOf(
        $Old,
        $First + $Old.Length,
        [StringComparison]::Ordinal
    )

    Require ($Second -lt 0) 'AMBIGUOUS_SOURCE_MATCH'

    return $Text.Substring(0,$First) +
        $New +
        $Text.Substring($First + $Old.Length)
}

try {
    $GitExe = (Get-Command git.exe -ErrorAction Stop).Source

    Require (
        $GitExe -ieq 'D:\Program Files\Git\cmd\git.exe'
    ) 'GIT_PATH_MISMATCH'

    Require (
        (Get-FileHash -LiteralPath $GitExe).Hash -ieq
        'c470d205517c7a53ceca321df16a6e4549fcd52b576ab4d09536d36f26fda5a9'
    ) 'GIT_HASH_MISMATCH'

    $GitVersion = (& $GitExe --version)

    Require (
        $LASTEXITCODE -eq 0 -and
        $GitVersion -ceq 'git version 2.55.0.windows.4'
    ) 'GIT_VERSION_MISMATCH'

    $LocalBranch = Invoke-Git $Root @(
        'branch','--show-current'
    )

    $LocalHead = Invoke-Git $Root @(
        'rev-parse','HEAD'
    )

    Require (
        $LocalBranch -ceq 'main' -and
        $LocalHead -ceq $Main
    ) 'LOCAL_MAIN_CHANGED'

    $Remote = @(Invoke-Git $Root @(
        'ls-remote','--heads','origin','main',$Branch
    ))

    Require (
        $Remote -ccontains "$Main`trefs/heads/main"
    ) 'REMOTE_MAIN_CHANGED'

    Require (
        $Remote -ccontains "$Base`trefs/heads/$Branch"
    ) 'REMOTE_CANDIDATE_CHANGED'

    # Retrieve the exact candidate object only if absent.
    & $GitExe -C $Root cat-file -e "${Base}^{commit}" 2>$null

    if ($LASTEXITCODE -ne 0) {
        Invoke-Git $Root @(
            'fetch','--no-tags','--no-write-fetch-head',
            '--refmap=','origin',"refs/heads/$Branch"
        ) | Out-Null
    }

    $Found = Invoke-Git $Root @(
        'rev-parse','--verify',"${Base}^{commit}"
    )

    Require ($Found -ceq $Base) 'CANDIDATE_UNAVAILABLE'

    $ReleasePath = "$Folder/Release.cs"
    $CasesPath = "$Folder/ReviewCases.cs"

    Require (
        (Invoke-Git $Root @(
            'rev-parse',"${Base}:$ReleasePath"
        )) -ceq 'd769cd669d81997a526d1881556b28d6d690e2b2'
    ) 'RELEASE_BLOB_MISMATCH'

    Require (
        (Invoke-Git $Root @(
            'rev-parse',"${Base}:$CasesPath"
        )) -ceq '15565d947effecf186171bb5a026fab0f8ba2c35'
    ) 'REVIEW_CASES_BLOB_MISMATCH'

    Require (
        -not (Test-Path -LiteralPath $Wt)
    ) 'WORKTREE_COLLISION'

    Require (
        -not (Test-Path -LiteralPath $TestDir)
    ) 'TEST_OUTPUT_COLLISION'

    # Isolated detached worktree; no main checkout or full archive scan.
    Invoke-Git $Root @(
        'worktree','add','--detach','--no-checkout',$Wt,$Base
    ) | Out-Null

    Invoke-Git $Wt @(
        'read-tree',$Base
    ) | Out-Null

    $Paths = @(Invoke-Git $Wt @(
        'ls-tree','-r','--name-only',$Base,'--',$Folder
    ))

    Require ($Paths.Count -eq 18) 'SOURCE_SET_MISMATCH'

    foreach ($Relative in $Paths) {
        Require (
            $Relative.StartsWith("$Folder/") -and
            $Relative -notmatch '\.\.'
        ) 'UNSAFE_SOURCE_PATH'

        $Destination = Join-Path $Wt $Relative
        $Parent = Split-Path -Parent $Destination

        [IO.Directory]::CreateDirectory($Parent) | Out-Null

        & $GitExe --no-replace-objects -C $Wt `
            cat-file blob "${Base}:$Relative" > $Destination

        Require ($LASTEXITCODE -eq 0) 'BLOB_EXPORT_FAILED'

        $Expected = Invoke-Git $Wt @(
            'rev-parse',"${Base}:$Relative"
        )

        $Actual = Invoke-Git $Wt @(
            'hash-object','--no-filters','--',$Destination
        )

        Require ($Actual -ceq $Expected) 'RAW_SOURCE_MISMATCH'
    }

    # Fix 1: require the real Registry object structure.
    $File = Join-Path $Wt $ReleasePath
    $Text = [IO.File]::ReadAllText($File)

    $Old = 'if(json.RootElement.GetProperty("records").GetArrayLength()!=r.RegistryCount) throw new InvalidDataException("registry count");'

    $New = 'var records=json.RootElement.GetProperty("records");' +
        "`n                " +
        'if(records.ValueKind!=JsonValueKind.Object || records.EnumerateObject().Count()!=r.RegistryCount) throw new InvalidDataException("registry count");'

    $Text = Replace-ExactlyOnce $Text $Old $New

    [IO.File]::WriteAllText(
        $File,$Text,[Text.UTF8Encoding]::new($false)
    )

    # Fix 2: use object-shaped test data and reject array/null.
    $File = Join-Path $Wt $CasesPath
    $Text = [IO.File]::ReadAllText($File)

    $Text = Replace-ExactlyOnce $Text `
        'internal Release Build()' `
        'internal Release Build(string registry = "{\"version\":\"1.95\",\"records\":{\"first\":{},\"second\":{}}}")'

    $Text = Replace-ExactlyOnce $Text `
        'files["docs/BASELINE_REGISTRY.json"]=Encoding.UTF8.GetBytes("{\"version\":\"1.95\",\"records\":[1,2]}");' `
        'files["docs/BASELINE_REGISTRY.json"]=Encoding.UTF8.GetBytes(registry);'

    $Old = 'var objects=new Objects(); var r=objects.Build(); var git=new GitSnapshot(id=>objects.Data[id]); git.Verify(r);'

    $New = $Old + "`n" + @"
            foreach(string invalidRegistry in new[]{
                "{`\"version`\":`\"1.95`\",`\"records`\":[1,2]}",
                "{`\"version`\":`\"1.95`\",`\"records`\":null}"}) {
                var invalidObjects=new Objects();
                var invalidRelease=invalidObjects.Build(invalidRegistry);
                var invalidGit=new GitSnapshot(id=>invalidObjects.Data[id]);
                Reject(()=>invalidGit.Verify(invalidRelease),typeof(InvalidDataException));
            }
"@

    $Text = Replace-ExactlyOnce $Text $Old $New

    [IO.File]::WriteAllText(
        $File,$Text,[Text.UTF8Encoding]::new($false)
    )

    # Stage only the two explicitly authorized source paths.
    foreach ($Relative in @($ReleasePath,$CasesPath)) {
        $FullPath = Join-Path $Wt $Relative

        $TreeEntry = Invoke-Git $Wt @(
            'ls-tree',$Base,'--',$Relative
        )

        Require (
            $TreeEntry -match '^100644 blob '
        ) 'UNEXPECTED_SOURCE_FILE_MODE'

        $Blob = Invoke-Git $Wt @(
            'hash-object','-w','--no-filters','--',$FullPath
        )

        Invoke-Git $Wt @(
            'update-index','--cacheinfo',"100644,$Blob,$Relative"
        ) | Out-Null
    }

    $Allowed = @($ReleasePath,$CasesPath) | Sort-Object

    $Changed = @(Invoke-Git $Wt @(
        'diff','--cached','--name-only',$Base
    ) | Sort-Object)

    Require (
        $Changed.Count -eq 2 -and
        ($Changed -join "`n") -ceq ($Allowed -join "`n")
    ) 'UNAUTHORIZED_DIFF'

    Invoke-Git $Wt @(
        'diff','--cached','--check',$Base
    ) | Out-Null

    $Tree = Invoke-Git $Wt @('write-tree')

    $NewHead = Invoke-Git $Wt @(
        'commit-tree',$Tree,'-p',$Base,'-m',
        'Fix F06 registry object validation and regression fixture'
    )

    Require (
        $NewHead -cmatch '^[0-9a-f]{40}$'
    ) 'INVALID_CANDIDATE_COMMIT'

    Invoke-Git $Wt @(
        'update-ref','HEAD',$NewHead,$Base
    ) | Out-Null

    $Patch = Join-Path $Evidence 'increment.patch'

    & $GitExe -C $Wt diff --binary $Base $NewHead > $Patch

    Require ($LASTEXITCODE -eq 0) 'PATCH_EXPORT_FAILED'

    # Confirm the exact committed source bytes used by the runner.
    foreach ($Relative in $Paths) {
        $Expected = Invoke-Git $Wt @(
            'rev-parse',"${NewHead}:$Relative"
        )

        $Actual = Invoke-Git $Wt @(
            'hash-object','--no-filters','--',
            (Join-Path $Wt $Relative)
        )

        Require ($Expected -ceq $Actual) 'FINAL_SOURCE_MISMATCH'
    }

    # Reuse the existing reviewed test and build harness.
    $Runner = Join-Path $Wt "$Folder/Run-Synthetic.ps1"

    & (Join-Path $PSHOME 'pwsh.exe') `
        -NoProfile -NonInteractive `
        -File $Runner `
        -Run $TestRun `
        -ExpectedHead $NewHead `
        -Cases '20,29' `
        1> (Join-Path $Evidence 'runner-stdout.txt') `
        2> (Join-Path $Evidence 'runner-stderr.txt')

    $TestExit = $LASTEXITCODE

    $ResultsFile = Join-Path $TestDir 'results.json'

    Require (
        Test-Path -LiteralPath $ResultsFile -PathType Leaf
    ) 'TEST_RESULT_MISSING'

    $Results = Get-Content -LiteralPath $ResultsFile -Raw |
        ConvertFrom-Json

    $Tests = @($Results.results)

    Require ($TestExit -eq 0) 'INCREMENTAL_TEST_FAILED'

    Require (
        $Results.head -ceq $NewHead -and
        $Results.expectedHead -ceq $NewHead -and
        $Results.compile.success -eq $true -and
        $Results.exit -eq 0 -and
        $Tests.Count -eq 2
    ) 'TEST_EVIDENCE_MISMATCH'

    Require (
        (@($Tests.id) -join ',') -eq '20,29' -and
        @($Tests | Where-Object status -ne 'PASS').Count -eq 0
    ) 'INCREMENTAL_ACCEPTANCE_FAILED'

    $StatementPath = Join-Path $TestDir 'build-a\statement.json'

    $Statement = Get-Content -LiteralPath $StatementPath -Raw |
        ConvertFrom-Json

    Require (
        $Statement.Candidate -ceq $NewHead -and
        $Statement.Tree -ceq $Tree
    ) 'BUILD_STATEMENT_MISMATCH'

    Require (
        (Invoke-Git $Root @('rev-parse','HEAD')) -ceq $Main
    ) 'MAIN_CHANGED'

    $Status = 'PASS_PENDING_INDEPENDENT_REVIEW'
}
catch {
    $Failure = $_.Exception.Message
    $Status = 'BLOCKED'
}

$BuildHash = ''
$PatchHash = ''
$ResultHash = ''
$Images = $null

$StatementPath = Join-Path $TestDir 'build-a\statement.json'
$PatchPath = Join-Path $Evidence 'increment.patch'
$ResultsPath = Join-Path $TestDir 'results.json'

if (Test-Path -LiteralPath $StatementPath -PathType Leaf) {
    $BuildHash = (Get-FileHash -LiteralPath $StatementPath).Hash

    try {
        $Images = (
            Get-Content -LiteralPath $StatementPath -Raw |
                ConvertFrom-Json
        ).Images
    }
    catch {}
}

if (Test-Path -LiteralPath $PatchPath -PathType Leaf) {
    $PatchHash = (Get-FileHash -LiteralPath $PatchPath).Hash
}

if (Test-Path -LiteralPath $ResultsPath -PathType Leaf) {
    $ResultHash = (Get-FileHash -LiteralPath $ResultsPath).Hash
}

$Report = [ordered]@{
    Status = $Status
    Base = $Base
    Candidate = $NewHead
    ChangedFiles = $Changed
    Worktree = $Wt
    TestRun = $TestRun
    TestEvidence = $TestDir
    TestExitCode = $TestExit
    Tests = $Tests
    PatchSHA256 = $PatchHash
    ResultsSHA256 = $ResultHash
    BuildStatementSHA256 = $BuildHash
    BuildImages = $Images
    RegistryVersion = '1.97'
    RegistryBlob = '9fa32057ea9a58061d442bf63bd12341dfd06772'
    LessonsLearnedVersion = '3.92'
    Failure = $Failure
    RemotePush = $false
    MainMerge = $false
    NativeValidation = 'NOT_EXECUTED'
    SecurityPolicyModified = 0
}

$Report | ConvertTo-Json -Depth 8

if ($Status -ne 'PASS_PENDING_INDEPENDENT_REVIEW') {
    exit 1
}

exit 0