# CJ PR54 Governance R3 / LL3.76; documentation only; no main merge.
# Save exact reviewed source on E before running. No F2 or checkpoint execution.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$ExpectedSourceSha256)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$gitExe = 'D:\Program Files\Git\cmd\git.exe'
$gitPin = 'c470d205517c7a53ceca321df16a6e4549fcd52b576ab4d09536d36f26fda5a9'
$url = 'https://github.com/ccczzzh/CoupleJudge.git'
$branch = 'docs/2026-12-04-eod-r12-f1-closeout-r2-v2'
$oldHead = 'c7eb89e0c7e326edb3a74d291dac6fc2213b848b'
$mainPin = 'cad354471c676a45a0fce31aabee8b3671e2a921'
$registryPin = '7ffed106305a012d6a84a9cc41e51f2da01ba06b'
$indexPin = '956c112b9ec6efc176a6302d65f26fdefc7d3d9b'
$llPath = 'docs/LESSONS_LEARNED.md'
$todoPath = 'TODOLIST.md'
$handoverPath = 'docs/BTWN_V1_0_Daily_Handover_2026-12-04_EOD.md'
$pins = [ordered]@{
    'TODOLIST.md' = '4b02fc3a6f80476ad8dad35d5596b800f0915221'
    'docs/LESSONS_LEARNED.md' = '05841fd7e829e71aca4a0370488871eefa239074'
    'docs/BTWN_V1_0_Daily_Handover_2026-12-04_EOD.md' = 'e56dc7041eb58c01d95a8fb93459b4119b0226a2'
}
$utf8 = [Text.UTF8Encoding]::new($false,$true)
$stage = 'PRECHECK'; $pushAttempted = $false; $remoteVerified = $false
$newCommit = ''; $exitCode = 1; $failure = ''; $failureLine = 0
$runDir = $null; $work = $null; $gitCalls = [Collections.Generic.List[object]]::new()
function Header([string]$Title) {
    if ($Host.UI.SupportsVirtualTerminal) { Write-Host ($PSStyle.Foreground.FromRgb(0,160,210) + "===== $Title =====" + $PSStyle.Reset) }
    else { Write-Host "===== $Title =====" -ForegroundColor Cyan }
}
function Require([bool]$Condition,[string]$Code) { if (-not $Condition) { throw [InvalidOperationException]::new($Code) } }
function FileHash([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function SafeItem([string]$Path,[bool]$Directory) {
    $obj = Get-Item -LiteralPath $Path -Force
    Require (($obj.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'REPARSE_POINT_BLOCKED'
    if ($Directory) { Require ($obj -is [IO.DirectoryInfo]) 'DIRECTORY_REQUIRED' }
    else { Require ($obj -is [IO.FileInfo]) 'FILE_REQUIRED' }
}
function NewUniqueDir([string]$Path) {
    Require (-not (Test-Path -LiteralPath $Path)) 'DESTINATION_EXISTS'
    New-Item -ItemType Directory -Path $Path | Out-Null
    SafeItem $Path $true
}
function GitCall {
    param([Parameter(Mandatory)][string[]]$Argv,[string[]]$Stdin,[string]$RawOutput)
    $num = $gitCalls.Count + 1
    $errFile = Join-Path $runDir ('git_{0:D3}.stderr.txt' -f $num)
    $outFile = Join-Path $runDir ('git_{0:D3}.stdout.txt' -f $num)
    $prefix = @('-C',$work,'-c',"core.hooksPath=$hooks",'-c','core.autocrlf=false','-c','core.quotePath=true','-c','gc.auto=0')
    if ($RawOutput) {
        & $gitExe @prefix @Argv > $RawOutput 2> $errFile
        $code = $LASTEXITCODE
        $result = @()
    } elseif ($PSBoundParameters.ContainsKey('Stdin')) {
        $result = @($Stdin | & $gitExe @prefix @Argv 2> $errFile)
        $code = $LASTEXITCODE
    } else {
        $result = @(& $gitExe @prefix @Argv 2> $errFile)
        $code = $LASTEXITCODE
    }
    if (-not $RawOutput) { [IO.File]::WriteAllLines($outFile,[string[]]$result,$utf8) }
    $gitCalls.Add([ordered]@{n=$num;argv=$Argv;exit=$code;stdout= $(if ($RawOutput) { $RawOutput } else { $outFile });stderr=$errFile})
    Require ($code -eq 0) "GIT_EXIT_${code}_CALL_$num"
    return $result
}
function OneLine([object[]]$Lines) { Require ($Lines.Count -eq 1) 'EXPECTED_ONE_GIT_LINE'; return [string]$Lines[0] }
function CheckRemote([string]$ExpectedHead) {
    $lines = @(GitCall -Argv @('ls-remote','--refs',$url,'refs/heads/main',"refs/heads/$branch"))
    Require ($lines.Count -eq 2 -and $lines -ccontains "$mainPin`trefs/heads/main" -and $lines -ccontains "$ExpectedHead`trefs/heads/$branch") 'REMOTE_REF_MISMATCH'
}
function ReplaceOnce([string]$Text,[string]$Old,[string]$New) {
    $pos = $Text.IndexOf($Old,[StringComparison]::Ordinal)
    Require ($pos -ge 0) ('ANCHOR_MISSING:' + $Old)
    Require ($Text.IndexOf($Old,$pos+$Old.Length,[StringComparison]::Ordinal) -lt 0) ('ANCHOR_DUPLICATE:' + $Old)
    $edited = $Text.Substring(0,$pos) + $New + $Text.Substring($pos+$Old.Length)
    $reverse = $edited.Substring(0,$pos) + $Old + $edited.Substring($pos+$New.Length)
    Require ($reverse -ceq $Text) 'PRESERVATION_CHECK_FAILED'
    return $edited
}
function ReplaceTreeLine([string[]]$Lines,[string]$Old,[string]$New) {
    Require (@($Lines | Where-Object { $_ -ceq $Old }).Count -eq 1) 'TREE_ENTRY_MISMATCH'
    foreach ($line in $Lines) { if ($line -ceq $Old) { $New } else { $line } }
}
Header 'CJ PR54 GOVERNANCE R3 - LL3.76'
try {
    Require ($PSVersionTable.PSVersion.ToString() -ceq '7.6.10') 'POWERSHELL_VERSION_MISMATCH'
    Require ((Get-ExecutionPolicy) -eq 'RemoteSigned') 'EXECUTION_POLICY_MISMATCH'
    foreach ($policy in @(Get-ExecutionPolicy -List)) { if ($policy.Scope -in @('MachinePolicy','UserPolicy')) { Require ($policy.ExecutionPolicy -eq 'Undefined') 'GROUP_POLICY_REVIEW_REQUIRED' } }
    foreach ($dir in @('D:\','D:\Program Files','D:\Program Files\Git','D:\Program Files\Git\cmd','E:\','E:\Code','E:\Code\Unity Hub','E:\Code\Unity Hub\Code',$root,"$root\Development","$root\Development\Review","$root\Testing")) { SafeItem $dir $true }
    SafeItem $gitExe $false; SafeItem $PSCommandPath $false
    Require ($ExpectedSourceSha256 -cmatch '^[0-9a-f]{64}$' -and (FileHash $PSCommandPath) -ceq $ExpectedSourceSha256) 'SCRIPT_PIN_MISMATCH'
    Require ((FileHash $gitExe) -ceq $gitPin) 'GIT_PIN_MISMATCH'
    $vi = (Get-Item -LiteralPath $gitExe).VersionInfo
    Require ($vi.FileVersion -ceq '2.55.0.windows.4' -and $vi.ProductVersion -ceq '2.55.0.windows.4' -and $vi.FileMajorPart -eq 2 -and $vi.FileMinorPart -eq 55 -and $vi.FileBuildPart -eq 0 -and $vi.FilePrivatePart -eq 4) 'GIT_VERSION_MISMATCH'
    foreach ($envName in @('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_COMMON_DIR','GIT_CONFIG','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS','GIT_NAMESPACE','GIT_REPLACE_REF_BASE','GIT_GRAFT_FILE','GIT_SHALLOW_FILE','GIT_QUARANTINE_PATH')) {
        Require (-not [Environment]::GetEnvironmentVariable($envName)) ('UNEXPECTED_GIT_ENV:'+$envName)
    }
    $work = Split-Path -Parent $PSCommandPath
    $runId = Split-Path -Leaf $work
    Require ($runId -cmatch '^CJ_PR54_LL376_[0-9a-f]{32}$' -and (Split-Path -Parent $work) -ceq "$root\Development\Review") 'SAVED_SOURCE_PATH_MISMATCH'
    SafeItem $work $true
    $runs = Join-Path $root 'Testing\Runs'
    if (-not (Test-Path -LiteralPath $runs)) { NewUniqueDir $runs } else { SafeItem $runs $true }
    $runDir = Join-Path $runs $runId; NewUniqueDir $runDir
    $hooks = Join-Path $work 'EmptyHooks'; NewUniqueDir $hooks
    $originals = Join-Path $work 'Originals'; NewUniqueDir $originals
    $revised = Join-Path $work 'Revised'; NewUniqueDir $revised
    $repo = Join-Path $work 'Governance.git'
    Require (-not (Test-Path -LiteralPath $repo)) 'REPO_EXISTS'
    Require ((OneLine @(GitCall -Argv @('--version'))) -ceq 'git version 2.55.0.windows.4') 'GIT_RUNTIME_VERSION_MISMATCH'
    Require ((OneLine @(GitCall -Argv @('ls-remote','--get-url',$url))) -ceq $url) 'REMOTE_URL_MISMATCH'
    CheckRemote $oldHead
    Write-Host 'GIT_IDENTITY=MATCH; REMOTE_BASELINE=MATCH' -ForegroundColor Green
    $stage = 'ISOLATED_GOVERNANCE_FETCH'; Header $stage
    GitCall -Argv @('clone','--bare','--depth=1','--filter=blob:none','--single-branch','--no-tags',"--template=$hooks",'--branch',$branch,$url,$repo) | Out-Null
    SafeItem $repo $true
    Require ((OneLine @(GitCall -Argv @('-C',$repo,'rev-parse','HEAD'))) -ceq $oldHead) 'CANDIDATE_HEAD_MISMATCH'
    Require ((OneLine @(GitCall -Argv @('-C',$repo,'remote','get-url','origin'))) -ceq $url) 'ORIGIN_URL_MISMATCH'
    $documents = @{}
    foreach ($path in $pins.Keys) {
        $blob = $pins[$path]; $file = Join-Path $originals ($path.Replace('/','__'))
        Require ((OneLine @(GitCall -Argv @('-C',$repo,'rev-parse',"${oldHead}:$path"))) -ceq $blob) 'ORIGINAL_BLOB_MISMATCH'
        GitCall -Argv @('-C',$repo,'cat-file','blob',$blob) -RawOutput $file | Out-Null
        Require ((OneLine @(GitCall -Argv @('-C',$repo,'hash-object','--no-filters',$file))) -ceq $blob) 'RAW_BYTES_MISMATCH'
        $documents[$path] = $utf8.GetString([IO.File]::ReadAllBytes($file))
    }
    Write-Host 'ORIGINAL_DOCUMENTS=3/3 MATCH' -ForegroundColor Green
    $stage = 'GOVERNANCE_CORRECTIONS'; Header $stage
    $ll = $documents[$llPath]
    Require (-not $ll.Contains('CJ-LL-064')) 'CJ_LL_064_ALREADY_EXISTS'
    $ll = ReplaceOnce $ll '**Version:** 3.75' '**Version:** 3.76'
    $ll = ReplaceOnce $ll "`n`n| [CJ-LL-059]" "`n| [CJ-LL-059]"
    $ll = ReplaceOnce $ll "`n`n| [CJ-LL-063]" "`n| [CJ-LL-063]"
    $row = '| [CJ-LL-064](#cj-ll-064) | 2026-12-04 | PR54 governance index and handover consistency defects | OPEN / DIAGNOSED |'
    $ll = ReplaceOnce $ll "`n`n## 3. Detailed records / " ("`n"+$row+"`n`n## 3. Detailed records / ")
    $record = @'

<a id="cj-ll-064"></a>
### CJ-LL-064 - PR54 governance index and handover consistency defects (OPEN / DIAGNOSED)

- Same-session read-only review of exact HEAD c7eb89e0c7e326edb3a74d291dac6fc2213b848b: 12/15 PASS, 3/15 FAIL (05,10,15), 0 UNVERIFIED in the scoped document checklist. Not a separate independent account sign-off. No main merge. Preserve prior LL3.74/3.75 history and prior failures.
- G54-B01: blank lines before LL059 and LL063 break the index table. G54-B02: TODO and handover LL3.75 range 059-062 omits 063. G54-B03: handover's self-link incorrectly includes a docs/ prefix. G54-B04: resume instructions lack the exact prepared source checkpoint identity, environment and ordered governance/rebind gates.
- Candidate LL3.76 removes only those two new table separators, aligns the active 059-063 range, records 064 separately, removes the incorrect self-link and specifies the exact read-only resume entry and source-checkpoint preparation boundary. Also distinguishes the 25 pending checkpoint files from the accepted eight local files. No historical record or Registry change. Review and canonical reconciliation remain PENDING; LL_RETEST=NOT_EXECUTED for independent review of this new candidate. Prevent with exact-anchor edits, reverse preservation checks, link/format and cross-document review against the exact new HEAD.
- Existing CJ-STD-001 v1.9 section 8 legacy v1.8 wording noted; pre-existing and unchanged, not authorized for revision in this PR. Prior LL052 remains OPEN. No runtime, recovery or release gate change. DAILY_CLOSEOUT=INCOMPLETE; F2=NOT_STARTED; RELEASE_GATE=V1_NO_GO.

- Version history: 3.76 (2026-12-04), candidate documentation corrections G54-B01-B04 and new CJ-LL-064; retain original LL3.74/3.75 record history. Registry1.88/674 unchanged. Separate exact-HEAD review, owner merge and canonical readback required.
'@
    $ll += "`n" + ($record -replace "`r`n","`n") + "`n"
    $documents[$llPath] = $ll
    $dash = [char]0x2013
    $oldRange = 'LL3.75 candidate 059' + $dash + '062'
    $newRange = 'LL3.76 candidate 059' + $dash + '063 (064 governance correction separately recorded)'
    $oldAssets = '15 exact C# assets identified, approved-source checkpoint transfer/remote verification PENDING'
    $newAssets = '25 checkpoint candidates (15 C# sources, 8 supporting plans/contracts, 2 redacted indexes/notes); approved-source transfer/remote verification PENDING'
    $todo = ReplaceOnce $documents[$todoPath] $oldRange $newRange
    $todo = ReplaceOnce $todo $oldAssets $newAssets
    $notice = '- Governance R3 candidate: G54-B01-B04 corrections recorded in CJ-LL-064 OPEN/DIAGNOSED; prior exact HEAD review BLOCKED 12/15 PASS, 3/15 FAIL. Independent new-HEAD review, owner merge, canonical readback and checkpoint rebind still required. No checkpoint execution or main merge.'
    $todoAnchor = '## 2026-12-04 L3-P2 R2-A5 BATCH02' + ' ' + [char]0x2014 + ' R1.1 SOURCE REVIEW BLOCKED / CJ-LL-058 / R1.2 PENDING'
    $todo = ReplaceOnce $todo $todoAnchor ($notice+"`n`n"+$todoAnchor)
    $documents[$todoPath] = $todo
    $h = ReplaceOnce $documents[$handoverPath] 'candidate LL3.75.' 'candidate LL3.76.'
    $h = ReplaceOnce $h $oldRange $newRange
    $h = ReplaceOnce $h $oldAssets $newAssets
    $h = ReplaceOnce $h '[EOD handover](docs/BTWN_V1_0_Daily_Handover_2026-12-04_EOD.md) candidate only' 'this EOD handover candidate only'
    $h = ReplaceOnce $h '## Resume' ($notice+"`n`n## Resume")
    $resume = @'

### Exact resume entry (not authorization to execute Source Checkpoint R2)

- First, separate-session independent review of the new PR54 HEAD, then explicit owner-authorized merge and canonical readback of main/TODO/LL/Registry. LL_ERROR_RECORD=PENDING_SYNC until canonical readback; no normal retry before reconciliation.
- After that merge is authorized and completed, the next read-only command (PowerShell 7.6.10; trusted local environment, approved Git identity and credentials; do not run it as a checkpoint) is: `& 'D:\Program Files\Git\cmd\git.exe' ls-remote --refs 'https://github.com/ccczzzh/CoupleJudge.git' 'refs/heads/main'`. Confirm Git binary SHA256 c470d205517c7a53ceca321df16a6e4549fcd52b576ab4d09536d36f26fda5a9, display/product version 2.55.0.windows.4 and numeric 2.55.0.4 before invoking. Compare returned main with the separately verified merged commit; do not assume a future SHA.
- Prepared old-baseline input (NOT_EXECUTED): `CJ_20261204_Source_Checkpoint_R2.ps1`, 44965 bytes, SHA256 edda720aa6eea6587eb19e0115c87e135b213dca33066776f988d52d91be2492. Obtain exact delivered bytes, verify the pin, preserve that original and failed R1, create a separate newly bound revision for the verified canonical main/LL/Registry, calculate new source SHA256, save to the approved E project location, review exact new source and native parser before separately authorized execution. No old-baseline invocation. Full new launch command depends on the actual merge and new pin, so it is not yet an executable instruction.
- Source input already protected: `Development/Review/CJ_A5_R12_F1_CLOSEOUT_20261204_R2_7548a4ba4042452682a79e30bb625fa5/CJ_A5_R12F1_COMPLETE_A_to_E_REVIEW.zip`, 112577 bytes, SHA256 fa72b33eb5c130c7ca5d7fddd9df58b2ebdead01f5dc9913c68b162abb725026. Checkpoint branch `checkpoint/2026-12-04-r12-f1-source-only-v1` remains pending; verify it is absent before any newly authorized push. Actual remote restore 0/25; do not rerun local closeout R2 8/8 or memory6/6. No historical content access, business source execution, Docker/DB/F-drive operation, main business merge, automatic retry or rollback. Shutdown authorization not established.
'@
    $h += "`n" + ($resume -replace "`r`n","`n") + "`n"
    $documents[$handoverPath] = $h
    Require (-not $ll.Contains("`n`n| [CJ-LL-059]") -and -not $ll.Contains("`n`n| [CJ-LL-063]")) 'INDEX_FORMAT_RECHECK_FAILED'
    Require (-not $todo.Contains($oldRange) -and -not $h.Contains($oldRange) -and -not $h.Contains('[EOD handover](docs/')) 'DOCUMENT_RECHECK_FAILED'
    Write-Host 'G54_B01_B04=CORRECTIONS_PREPARED' -ForegroundColor Green
    $stage = 'EXACT_TREE_COMMIT'; Header $stage
    $newBlobs = @{}
    foreach ($path in $pins.Keys) {
        $out = Join-Path $revised ($path.Replace('/','__'))
        [IO.File]::WriteAllText($out,$documents[$path],$utf8)
        $newBlobs[$path] = OneLine @(GitCall -Argv @('-C',$repo,'hash-object','-w','--no-filters',$out))
    }
    # Replace only three entries via tree plumbing; no checkout, full index, or worktree.
    $docsTree = OneLine @(GitCall -Argv @('-C',$repo,'rev-parse',"${oldHead}:docs"))
    $docLines = @(GitCall -Argv @('-C',$repo,'ls-tree',$docsTree))
    foreach ($path in @($llPath,$handoverPath)) {
        $name = $path.Substring(5)
        $docLines = @(ReplaceTreeLine $docLines ("100644 blob " + $pins[$path] + "`t" + $name) ("100644 blob " + $newBlobs[$path] + "`t" + $name))
    }
    $newDocs = OneLine @(GitCall -Argv @('-C',$repo,'mktree','--missing') -Stdin $docLines)
    $rootLines = @(GitCall -Argv @('-C',$repo,'ls-tree',$oldHead))
    $rootLines = @(ReplaceTreeLine $rootLines ("040000 tree $docsTree`tdocs") ("040000 tree $newDocs`tdocs"))
    $rootLines = @(ReplaceTreeLine $rootLines ("100644 blob " + $pins[$todoPath] + "`t" + $todoPath) ("100644 blob " + $newBlobs[$todoPath] + "`t" + $todoPath))
    $tree = OneLine @(GitCall -Argv @('-C',$repo,'mktree','--missing') -Stdin $rootLines)
    $newCommit = OneLine @(GitCall -Argv @('-C',$repo,'commit-tree',$tree,'-p',$oldHead,'-m','docs: correct PR54 review findings G54-B01-B04 (LL 3.76)'))
    Require ($newCommit -cmatch '^[0-9a-f]{40}$') 'INVALID_COMMIT_ID'
    $changed = @(GitCall -Argv @('-C',$repo,'diff-tree','--no-commit-id','--name-only','-r',$oldHead,$newCommit))
    Require ($changed.Count -eq 3) 'CHANGED_COUNT_MISMATCH'
    foreach ($path in $changed) { Require ($pins.Contains($path)) 'UNAUTHORIZED_CHANGED_PATH' }
    foreach ($path in $pins.Keys) { Require ((OneLine @(GitCall -Argv @('-C',$repo,'rev-parse',"${newCommit}:$path"))) -ceq $newBlobs[$path]) 'CANDIDATE_BLOB_MISMATCH' }
    Require ((OneLine @(GitCall -Argv @('-C',$repo,'rev-parse',"${newCommit}:docs/BASELINE_REGISTRY.json"))) -ceq $registryPin) 'REGISTRY_CHANGED'
    Require ((OneLine @(GitCall -Argv @('-C',$repo,'rev-parse',"${newCommit}:docs/INDEX.md"))) -ceq $indexPin) 'INDEX_CHANGED'
    Write-Host 'CHANGED_DOCUMENTS=3/3; REGISTRY_UNCHANGED=PASS; INDEX_UNCHANGED=PASS' -ForegroundColor Green
    $stage = 'PR54_PUSH'; Header $stage
    CheckRemote $oldHead
    Require ((FileHash $gitExe) -ceq $gitPin -and (FileHash $PSCommandPath) -ceq $ExpectedSourceSha256) 'PRE_PUSH_PIN_MISMATCH'
    $pushAttempted = $true
    GitCall -Argv @('-C',$repo,'push','--porcelain','--no-follow-tags','--recurse-submodules=no','origin',"${newCommit}:refs/heads/$branch") | Out-Host
    $stage = 'REMOTE_REF_READBACK'; CheckRemote $newCommit
    $remoteVerified = $true
    Require ((FileHash $gitExe) -ceq $gitPin -and (FileHash $PSCommandPath) -ceq $ExpectedSourceSha256) 'FINAL_PIN_MISMATCH'
    $stage = 'COMPLETE_SCOPED'; $exitCode = 0
} catch {
    $failure = $_.Exception.Message; $failureLine = $_.InvocationInfo.ScriptLineNumber
    Write-Host "BLOCKED: $failure; LINE=$failureLine" -ForegroundColor Red
} finally {
    Header 'FINAL GOVERNANCE UPDATE REPORT'
    $report = [ordered]@{pr=54;candidate_head=$newCommit;reviewed_old_head=$oldHead;reviewed_main=$mainPin;stage=$stage;push_attempted=$pushAttempted;remote_head_verified=$remoteVerified;source_sha256=$ExpectedSourceSha256;exit=$exitCode;error=$failure;error_line=$failureLine;candidate_ll='3.76';registry='1.88/674';ll_error_record='PENDING_SYNC';independent_review='PENDING';main_merge='NOT_EXECUTED';checkpoint_r2='NOT_EXECUTED';f2='NOT_STARTED';daily_closeout='INCOMPLETE';release_gate='V1_NO_GO';shutdown_authorization='NOT_ESTABLISHED';git_calls=@($gitCalls.ToArray());limitations=@('Local path guards are point-in-time, not native race-safe.','Remote ref readback only; separate connector content review pending.','Git may transfer additional necessary objects; no explicit historical content read or working-tree checkout.','Prior local R2 and historical tests not rerun.')}
    if ($runDir -and (Test-Path -LiteralPath $runDir)) {
        try {
            $reportPath = Join-Path $runDir 'GOVERNANCE_R3_REPORT.json'
            Require (-not (Test-Path -LiteralPath $reportPath)) 'REPORT_EXISTS'
            [IO.File]::WriteAllText($reportPath,($report | ConvertTo-Json -Depth 8),$utf8)
            Write-Output "REPORT_PATH=$reportPath"
            Write-Output "REPORT_SHA256=$(FileHash $reportPath)"
        } catch { $exitCode=1; Write-Output 'REPORT_PERSISTENCE=BLOCKED' }
    }
    Write-Output "CANDIDATE_HEAD=$newCommit"
    Write-Output "STAGE=$stage; PUSH_ATTEMPTED=$pushAttempted; REMOTE_HEAD_VERIFIED=$remoteVerified"
    if ($exitCode -eq 0) {
        Write-Output 'GOVERNANCE_UPDATE=PASS_SCOPED; CANDIDATE_LL=3.76; REGISTRY=1.88_674_UNCHANGED'
    } else { Write-Output 'GOVERNANCE_UPDATE=BLOCKED; NO_AUTOMATIC_RETRY' }
    Write-Output 'LL_ERROR_RECORD=PENDING_SYNC; INDEPENDENT_REVIEW=PENDING; MAIN_MERGE=NOT_EXECUTED'
    Write-Output 'CHECKPOINT_R2=NOT_EXECUTED; F2=NOT_STARTED; DAILY_CLOSEOUT=INCOMPLETE; RELEASE_GATE=V1_NO_GO'
    Write-Output 'SHUTDOWN_AUTHORIZATION=NOT_ESTABLISHED'
}
exit $exitCode
