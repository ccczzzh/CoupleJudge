# CoupleJudge PR53 governance-only local synchronization candidate.
# No historical evidence reads, no R3/Batch01 tests, no Docker or database.
# Exact approved local checkpoints only (PR51, PR52, PR53). No reset, force, clean, pull, source merge or push.
[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$Root='E:\Code\Unity Hub\Code\CoupleJudge'
$OldMain='5908c4b518caff90e8d814ce03a380d79a45f67b'
$IntermediateMain='3c2c18271c7e7546fc358a3278fb105e923cf235'
$PR52Head='89f6426bfa58af518d8a6fdd9de65ab2f5ca6b7b'
$Main='cad354471c676a45a0fce31aabee8b3671e2a921'
$Technical='1d3dbb63d88f4ce8c2c559178567f785d558199c'
$ReviewedHead='3c8479b6631bb85c7359d26f81a95054674422f1'
$Git='D:\Program Files\Git\cmd\git.exe'
$GitSha='c470d205517c7a53ceca321df16a6e4549fcd52b576ab4d09536d36f26fda5a9'
$PwshSha='e94166ed9f376559c1359bafb08bc49e463a494c330f67644ec1d9f1ffeb5ee5'
$RunId='CJ_A5_PR53_GOV_SYNC_'+(Get-Date -Format yyyyMMdd_HHmmss)+'_'+[guid]::NewGuid().ToString('N').Substring(0,12)
$Pins = [ordered]@{
    'AGENTS.md' = 'f416254d4d8add025fd9965a28a6bc423b480381'
    'TODOLIST.md' = '3c4f8f6137b3a24c7bb94618583b6701641e36ea'
    'docs/LESSONS_LEARNED.md' = '6d06f0e7597a157cd8fdde3b4f6edbf524d90a8b'
    'docs/BASELINE_REGISTRY.json' = '7ffed106305a012d6a84a9cc41e51f2da01ba06b'
    'docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md' = 'ebbeaccf263826656178f5c85b8854c5325d5138'
    'docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md' = '41b7377a435d3cbf95fc3c3251b7a5955c3e7e76'
    'docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md' = 'ed854d226d7c014ee4145483c6e9f5e32db4686f'
    'docs/BTWN_V1_0_Daily_Handover_2026-12-01_FINAL.md' = '6317e4c3723002a6fcf7e069c34fc250c37a9391'
    'docs/INDEX.md' = 'a30bf6e08cd66d5d6e925960e1bb27b5e0f2a98c'
    'docs/BTWN_Docker_Collector_V1_1_Layered_Baseline_Contract.md' = '1e84db578908f5cbaee0cb9179a7b22b01a27e55'
}
$Utf8=[Text.UTF8Encoding]::new($false,$true)
$Calls=[Collections.Generic.List[object]]::new()
$Gov=[Collections.Generic.List[object]]::new()
$SourceCopy=$null;$SourceHash=$null;$PwshPath=$null;$ScriptDir=$null;$RunDir=$null;$ReportDir=$null;$HookDir=$null
$Stage='INITIAL';$ExitCode=1
$Result=[ordered]@{RUN_ID=$RunId;FINAL_GATE='BLOCKED';LOCAL_SYNC='NOT_EXECUTED';REMOTE_MAIN_EXPECTED=$Main;REVIEWED_PR_HEAD=$ReviewedHead;ORIGINAL_TECHNICAL_BASELINE=$Technical;LL_VERSION_EXPECTED='3.73';REGISTRY_EXPECTED='1.88/674';CJ_LL_056_EXPECTED='RESOLVED_SCOPED';CJ_LL_057_EXPECTED='OPEN_PARTIALLY_DIAGNOSED';CJ_LL_058_EXPECTED='OPEN_DIAGNOSED';R1_1_SOURCE_REVIEW='BLOCKED';R1_2_EXECUTION='NOT_AUTHORIZED';HISTORICAL_METADATA_READS=0;HISTORICAL_CONTENT_HASHES=0;PRIMARY_FAILURE=$null;REPORT_FAILURES=@();EVIDENCE_PERSISTENCE='NOT_EXECUTED';GOVERNANCE_BLOBS='NOT_CHECKED';SOURCE_INTEGRITY='NOT_CHECKED';HISTORICAL_READS=0;OTHER_HISTORICAL_READS=0;R3_RERUN='NO';BATCH01_RERUN='NO';DOCKER_CALLS=0;DATABASE_CALLS=0;F_DRIVE_OPERATIONS=0;RECURSIVE_FILESYSTEM_SEARCH=0;HISTORICAL_SOURCE_EXECUTIONS=0;HISTORICAL_FILE_WRITES=0;BUSINESS_SOURCE_MERGE='NO';HISTORICAL_SEMANTICS='0/8_INHERITED';SIX_HISTORICAL_GATES='OPEN';OPERATIONAL_BASELINE_APPROVED='NO';P2_D_APPROVAL_READY='NO';RELEASE_GATE='V1_NO_GO';BATCH02_ACCESS='NOT_AUTHORIZED';OUTER_PROCESS_EXIT='NOT_MEASURED_BY_SCRIPT'}
function Need([bool]$Condition,[string]$Code) { if (-not $Condition) { throw $Code } }
function Sha([byte[]]$Bytes) { [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($Bytes)).ToLowerInvariant() }
function SafePath([string]$Path,[string]$AllowedRoot,[bool]$File) {
    Need ([IO.Path]::IsPathFullyQualified($Path) -and -not $Path.StartsWith('\\') -and $Path -notmatch '(^|[\\/])\.\.?([\\/]|$)') 'UNSAFE_PATH'
    $full=[IO.Path]::GetFullPath($Path); $base=[IO.Path]::GetFullPath($AllowedRoot).TrimEnd('\')
    Need ($full.Equals($base,[StringComparison]::OrdinalIgnoreCase) -or $full.StartsWith($base+'\',[StringComparison]::OrdinalIgnoreCase)) 'PATH_OUTSIDE_SCOPE'
    Need ($full.Substring(2) -notmatch ':' -and $full -notmatch '[\r\n]') 'UNSAFE_ADS_OR_CONTROL'
    $drive=[IO.Path]::GetPathRoot($full); Need ($drive -notmatch '^[Ff]:') 'F_DRIVE_FORBIDDEN'
    $cur=$drive
    $attr=[IO.File]::GetAttributes($cur); Need (($attr -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'REPARSE_POINT'
    foreach($part in $full.Substring($drive.Length).Split('\',[StringSplitOptions]::RemoveEmptyEntries)) {
        $cur=[IO.Path]::Combine($cur,$part); $attr=[IO.File]::GetAttributes($cur)
        Need (($attr -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'REPARSE_POINT'
    }
    if($File){Need ([IO.File]::Exists($full)) 'EXPECTED_FILE_MISSING'} else {Need ([IO.Directory]::Exists($full)) 'EXPECTED_DIRECTORY_MISSING'}
    return $full
}
function LocalPath([string]$Relative) {
    Need (-not [IO.Path]::IsPathRooted($Relative) -and $Relative -notmatch '(^|[\\/])\.\.?([\\/]|$)|:') 'INVALID_RELATIVE_PATH'
    return [IO.Path]::Combine($Root,$Relative.Replace('/','\'))
}
function NewDir([string]$Parent,[string]$Name) {
    $p=SafePath $Parent $Root $false; Need ($Name -match '^[A-Za-z0-9_-]+$') 'INVALID_NEW_DIRECTORY_NAME'
    $d=[IO.Path]::Combine($p,$Name); Need (-not [IO.Directory]::Exists($d) -and -not [IO.File]::Exists($d)) 'OUTPUT_ALREADY_EXISTS'
    [void][IO.Directory]::CreateDirectory($d); return (SafePath $d $Root $false)
}
function WriteNew([string]$Path,[byte[]]$Bytes) {
    [void](SafePath ([IO.Path]::GetDirectoryName($Path)) $Root $false)
    $s=[IO.File]::Open($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try {$s.Write($Bytes,0,$Bytes.Length);$s.Flush($true)} finally {$s.Dispose()}
    Need ((Sha ([IO.File]::ReadAllBytes((SafePath $Path $Root $true)))) -ceq (Sha $Bytes)) 'OUTPUT_READBACK_MISMATCH'
}
function WriteJson([string]$Path,$Data) { $s=ConvertTo-Json -InputObject $Data -Depth 50; WriteNew $Path ($Utf8.GetBytes($s+"`n")) }
function GitCall([string]$Tag,[string[]]$Argv){
    $psi=[Diagnostics.ProcessStartInfo]::new();$psi.FileName=$Git;$psi.WorkingDirectory=$Root;$psi.UseShellExecute=$false;$psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true;$psi.CreateNoWindow=$true
    $psi.Environment['GIT_TERMINAL_PROMPT']='0';$psi.Environment['GCM_INTERACTIVE']='Never'
    foreach($a in @('-c','gc.auto=0','-c','maintenance.auto=false','-c','core.fsmonitor=false','-c','core.untrackedCache=false','-c',('core.hooksPath='+$HookDir),'-c','submodule.recurse=false')+$Argv){$psi.ArgumentList.Add($a)}
    $p=[Diagnostics.Process]::new();$p.StartInfo=$psi;$started=$false;$exit=$null;$timeout=$false;$out='';$err=''
    try{
        $started=$p.Start();Need $started 'GIT_START_FAILED';$o=$p.StandardOutput.ReadToEndAsync();$e=$p.StandardError.ReadToEndAsync()
        if(-not $p.WaitForExit(60000)){$timeout=$true;$p.Kill($true);[void]$p.WaitForExit(10000);throw 'GIT_TIMEOUT'}
        $exit=$p.ExitCode;$out=$o.GetAwaiter().GetResult();$err=$e.GetAwaiter().GetResult()
        Need ($exit -eq 0 -and $err.Length -eq 0) ('GIT_CALL_FAILED_'+$Tag)
        return $out.TrimEnd("`r","`n")
    }finally{$Calls.Add([ordered]@{tag=$Tag;argv=$Argv;started=$started;exit=$exit;timeout=$timeout;stdout_chars=$out.Length;stderr_chars=$err.Length;stdout_text_sha256=(Sha ($Utf8.GetBytes($out)));stderr_text_sha256=(Sha ($Utf8.GetBytes($err)))});$p.Dispose()}
}
function GitBlob([byte[]]$Bytes){$prefix=[Text.Encoding]::ASCII.GetBytes(('blob '+$Bytes.Length)+[char]0);[byte[]]$combined=$prefix+$Bytes;return [Convert]::ToHexString([Security.Cryptography.SHA1]::HashData($combined)).ToLowerInvariant()}
function VerifyGov {
    foreach($rel in $Pins.Keys){
        $head=GitCall 'GOV_BLOB' @('rev-parse',($Main+':'+$rel));Need ($head -ceq $Pins[$rel]) 'GOV_COMMIT_BLOB_MISMATCH'
        $p=SafePath (LocalPath $rel) $Root $true;Need (([IO.FileInfo]::new($p)).Length -le 2097152) 'GOV_FILE_SIZE_LIMIT'
        $b=[IO.File]::ReadAllBytes($p);$blob=GitBlob $b
        if($blob -cne $head){$normalized=$Utf8.GetBytes($Utf8.GetString($b).Replace("`r`n","`n"));$blob=GitBlob $normalized}
        Need ($blob -ceq $head) 'GOV_WORKTREE_BLOB_MISMATCH';$Gov.Add([ordered]@{path=$rel;blob=$blob;raw_sha256=(Sha $b);status='MATCH'})
    }
}
try {
    $Stage='HOST_AND_PATH'
    Need ($IsWindows -and $PSVersionTable.PSVersion.ToString() -ceq '7.6.10') 'POWERSHELL_VERSION_MISMATCH'
    $PwshPath=[Diagnostics.Process]::GetCurrentProcess().MainModule.FileName
    Need ($PwshPath -match '^[CE]:\\' -and [IO.Path]::GetFileName($PwshPath) -ieq 'pwsh.exe') 'POWERSHELL_PATH_UNAPPROVED'
    $PwshPath=SafePath $PwshPath ([IO.Path]::GetDirectoryName($PwshPath)) $true
    Need ((Sha ([IO.File]::ReadAllBytes($PwshPath))) -ceq $PwshSha) 'POWERSHELL_HASH_MISMATCH'
    [void](SafePath $Root $Root $false);[void](SafePath $Git 'D:\Program Files\Git\cmd' $true)
    Need ((Sha ([IO.File]::ReadAllBytes($Git))) -ceq $GitSha) 'GIT_HASH_MISMATCH'
    foreach($key in @('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CONFIG','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS','GIT_CONFIG_GLOBAL','GIT_CONFIG_SYSTEM','GIT_SSL_NO_VERIFY','GIT_NAMESPACE')){Need ([string]::IsNullOrEmpty([Environment]::GetEnvironmentVariable($key))) 'GIT_ENV_OVERRIDE'}
    [void](SafePath (LocalPath '.git') $Root $false)
    foreach($rel in $Pins.Keys){[void](SafePath (LocalPath $rel) $Root $true)}
    $ScriptDir=NewDir (LocalPath 'Testing/Scripts') $RunId;$RunDir=NewDir (LocalPath 'Testing/Runs') $RunId;$ReportDir=NewDir (LocalPath 'Testing/Reports') $RunId;$HookDir=NewDir $RunDir 'empty_hooks'
    $Stage='SOURCE_SAVE';Need (-not [string]::IsNullOrWhiteSpace($PSCommandPath) -and $PSCommandPath -match '^[CE]:\\') 'RUN_FROM_SAVED_SCRIPT_REQUIRED'
    $inputPath=SafePath $PSCommandPath ([IO.Path]::GetDirectoryName($PSCommandPath)) $true
    $src=[IO.File]::ReadAllBytes($inputPath);$SourceHash=Sha $src;$SourceCopy=[IO.Path]::Combine($ScriptDir,'pr53_governance_sync.ps1');WriteNew $SourceCopy $src
    $tokens=$null;$errors=$null;[void][Management.Automation.Language.Parser]::ParseFile($SourceCopy,[ref]$tokens,[ref]$errors);Need ($errors.Count -eq 0) 'SAVED_SOURCE_SYNTAX_ERROR'
    WriteJson ([IO.Path]::Combine($ScriptDir,'SOURCE_MANIFEST.json')) ([ordered]@{run_id=$RunId;source_sha256=$SourceHash;source_bytes=$src.Length;old_main=$OldMain;intermediate_main=$IntermediateMain;pr52_reviewed_head=$PR52Head;new_main=$Main;reviewed_pr_head=$ReviewedHead;original_technical_main=$Technical;pwsh_sha256=$PwshSha;git_sha256=$GitSha;scope='GOVERNANCE_SYNC_ONLY';historical_access='NONE';test_rerun='NONE'})
    $Stage='GOVERNANCE_PREFLIGHT'
    Need ((GitCall 'GIT_VERSION' @('--version')) -ceq 'git version 2.55.0.windows.4') 'GIT_VERSION_MISMATCH'
    Need ((GitCall 'ROOT' @('rev-parse','--show-toplevel')).Replace('/','\') -ieq $Root) 'GIT_ROOT_MISMATCH'
    Need ((GitCall 'BRANCH' @('branch','--show-current')) -ceq 'main') 'LOCAL_BRANCH_NOT_MAIN'
    $origin=GitCall 'ORIGIN' @('remote','get-url','origin');$configured=GitCall 'ORIGIN_CONFIG' @('config','--local','--get','remote.origin.url');Need ($origin -ceq $configured -and $origin -cin @('https://github.com/ccczzzh/CoupleJudge.git','https://github.com/ccczzzh/CoupleJudge')) 'ORIGIN_MISMATCH'
    $attrs=GitCall 'CHANGED_PATH_FILTER_CHECK' @('check-attr','filter','--','TODOLIST.md','docs/LESSONS_LEARNED.md')
    Need ((@($attrs -split "`r?`n" | Where-Object {$_ -cmatch '^.+: filter: (unspecified|unset)$'})).Count -eq 2) 'GOVERNANCE_FILTER_UNAPPROVED'
    Need ((GitCall 'TRACKED_CLEAN' @('status','--porcelain','--untracked-files=no')) -ceq '') 'TRACKED_WORKTREE_DIRTY'
    $before=GitCall 'HEAD_BEFORE' @('rev-parse','HEAD');$Result.LOCAL_HEAD_BEFORE=$before;Need ($before -cin @($OldMain,$IntermediateMain,$Main)) 'LOCAL_HEAD_OUTSIDE_APPROVED_SET'
    Need ((GitCall 'REMOTE_BEFORE' @('ls-remote','--exit-code','origin','refs/heads/main')) -ceq ($Main+"`trefs/heads/main")) 'REMOTE_MAIN_MISMATCH'
    $Stage='GOVERNANCE_SYNC'
    if($before -cne $Main){
        [void](GitCall 'FETCH_MAIN' @('fetch','--quiet','--no-tags','--no-recurse-submodules','--no-auto-maintenance','origin','refs/heads/main:refs/remotes/origin/main'))
        Need ((GitCall 'FETCHED_REF' @('rev-parse','refs/remotes/origin/main')) -ceq $Main) 'FETCHED_REF_MISMATCH'
        [void](GitCall 'ANCESTOR' @('merge-base','--is-ancestor',$before,$Main))
        [void](GitCall 'PR52_BASE_ANCESTOR' @('merge-base','--is-ancestor',$OldMain,$IntermediateMain))
        [void](GitCall 'PR52_HEAD_ANCESTOR' @('merge-base','--is-ancestor',$PR52Head,$IntermediateMain))
        [void](GitCall 'PR52_MERGE_ANCESTOR' @('merge-base','--is-ancestor',$IntermediateMain,$Main))
        foreach($pair in @(@{base=$OldMain;head=$IntermediateMain},@{base=$IntermediateMain;head=$Main})){
            $scope=GitCall 'STEP_DIFF_SCOPE' @('diff','--name-only','--no-renames',$pair.base,$pair.head,'--');$scopeNames=@($scope -split "`r?`n" | Sort-Object)
            Need (($scopeNames -join '|') -cin @('docs/LESSONS_LEARNED.md|TODOLIST.md','TODOLIST.md|docs/LESSONS_LEARNED.md')) 'STEP_GOV_DIFF_SCOPE_MISMATCH'
        }
        [void](GitCall 'REVIEWED_HEAD_ANCESTOR' @('merge-base','--is-ancestor',$ReviewedHead,$Main))
        $diff=GitCall 'DIFF_SCOPE' @('diff','--name-only','--no-renames',$before,$Main,'--');$names=@($diff -split "`r?`n"|Sort-Object)
        Need (($names -join '|') -cin @('docs/LESSONS_LEARNED.md|TODOLIST.md','TODOLIST.md|docs/LESSONS_LEARNED.md')) 'GOV_DIFF_SCOPE_MISMATCH'
        foreach($rel in $Pins.Keys){Need ((GitCall 'TARGET_BLOB_PRE' @('rev-parse',($Main+':'+$rel))) -ceq $Pins[$rel]) 'TARGET_GOV_BLOB_MISMATCH'}
        Need ((GitCall 'HEAD_RECHECK' @('rev-parse','HEAD')) -ceq $before) 'LOCAL_HEAD_DRIFT'
        Need ((GitCall 'CLEAN_RECHECK' @('status','--porcelain','--untracked-files=no')) -ceq '') 'LOCAL_TRACKED_DRIFT'
        Need ((GitCall 'REMOTE_RECHECK' @('ls-remote','--exit-code','origin','refs/heads/main')) -ceq ($Main+"`trefs/heads/main")) 'REMOTE_DRIFT_BEFORE_FF'
        [void](GitCall 'FF_ONLY' @('merge','--quiet','--ff-only','--no-overwrite-ignore',$Main));$Result.FAST_FORWARD='EXECUTED'
    }else{$Result.FAST_FORWARD='NOT_NEEDED'}
    $Stage='GOVERNANCE_READBACK'
    Need ((GitCall 'HEAD_AFTER' @('rev-parse','HEAD')) -ceq $Main) 'LOCAL_HEAD_MISMATCH';$Result.LOCAL_HEAD_AFTER=$Main
    Need ((GitCall 'POST_CLEAN' @('status','--porcelain','--untracked-files=no')) -ceq '') 'POST_SYNC_TRACKED_DIRTY'
    [void](GitCall 'TECHNICAL_ANCESTOR' @('merge-base','--is-ancestor',$Technical,$Main))
    VerifyGov;Need ($Gov.Count -eq 10) 'GOV_COUNT_MISMATCH';$Result.GOVERNANCE_BLOBS='10/10 MATCH'
    # The exact pinned registry blob has already been verified against worktree bytes.
    $r=ConvertFrom-Json -InputObject ($Utf8.GetString([IO.File]::ReadAllBytes((SafePath (LocalPath 'docs/BASELINE_REGISTRY.json') $Root $true)))) -AsHashtable -Depth 100
    Need ($r['version'] -ceq '1.88' -and $r['records'].Count -eq 674) 'REGISTRY_VERSION_COUNT_MISMATCH'
    $ll=$Utf8.GetString([IO.File]::ReadAllBytes((SafePath (LocalPath 'docs/LESSONS_LEARNED.md') $Root $true)))
    Need ($ll.Contains('**Version:** 3.73  ') -and $ll.Contains('### CJ-LL-058 — A.5 Batch02 R1.1 metadata path race and evidence persistence state conflation (OPEN / DIAGNOSED)') -and $ll.Contains('### CJ-LL-057 — A.5 Batch02 R1 exact path failure diagnostic information loss (OPEN / PARTIALLY_DIAGNOSED)') -and $ll.Contains('### CJ-LL-049 — L3-P2 ABC R1 outer execution status discrepancy (OPEN)')) 'LL_STATUS_MISMATCH'
    $Result.LOCAL_SYNC='PASS_SCOPED';$Result.LL_VERSION='3.73';$Result.REGISTRY='1.88/674';$Result.CJ_LL_056='RESOLVED_SCOPED';$Result.CJ_LL_057='OPEN_PARTIALLY_DIAGNOSED';$Result.CJ_LL_058='OPEN_DIAGNOSED';$Result.CJ_LL_049='OPEN_UNKNOWN'
    $Stage='FINAL_INTEGRITY'
    Need ((Sha ([IO.File]::ReadAllBytes((SafePath $SourceCopy $Root $true)))) -ceq $SourceHash) 'SOURCE_POST_HASH_MISMATCH'
    Need ((Sha ([IO.File]::ReadAllBytes($PwshPath))) -ceq $PwshSha) 'POWERSHELL_POST_HASH_MISMATCH'
    Need ((Sha ([IO.File]::ReadAllBytes($Git))) -ceq $GitSha) 'GIT_POST_HASH_MISMATCH'
    Need ((GitCall 'REMOTE_FINAL' @('ls-remote','--exit-code','origin','refs/heads/main')) -ceq ($Main+"`trefs/heads/main")) 'REMOTE_MAIN_DRIFT'
    $Result.SOURCE_INTEGRITY='MATCH';$Result.FINAL_GATE='PASS_SCOPED_GOVERNANCE_SYNC_ONLY';$Result.NEXT_ACTION='PREPARE_R1_2_SOURCE_AND_LAUNCHER_NO_HISTORICAL_EXECUTION';$ExitCode=0
}catch{
    $Result.FINAL_GATE='BLOCKED';if($Result.LOCAL_SYNC -cne 'PASS_SCOPED'){$Result.LOCAL_SYNC='BLOCKED'};$Result.FAILURE_STAGE=$Stage;$Result.ERROR_TYPE=$_.Exception.GetType().Name
    $msg=$_.Exception.Message;if($msg -cmatch '^[A-Z][A-Z0-9_]{2,100}$'){$Result.ERROR_CODE=$msg}else{$Result.ERROR_CODE='REDACTED_EXCEPTION'}
    $Result.PRIMARY_FAILURE=[ordered]@{stage=$Stage;type=$Result.ERROR_TYPE;code=$Result.ERROR_CODE};$Result.NEXT_ACTION='REVIEW_FAILURE_BEFORE_RETRY_NO_ROLLBACK';$ExitCode=1
}finally{
    $Result.SOURCE_SHA256=$SourceHash;$Result.GIT_CALLS=$Calls.Count;$Result.STREAM_EVIDENCE='SEPARATE_TEXT_LENGTH_AND_HASH_ONLY_RAW_STREAMS_NOT_RETAINED'
    $failures=[Collections.Generic.List[object]]::new()
    if($null -ne $ReportDir){
        foreach($item in @(@{name='GOVERNANCE_BLOBS.json';data=$Gov.ToArray()},@{name='GIT_CALLS.json';data=$Calls.ToArray()})){
            try{WriteJson ([IO.Path]::Combine($ReportDir,$item.name)) $item.data}
            catch{$failures.Add([ordered]@{artifact=$item.name;type=$_.Exception.GetType().Name;code='WRITE_OR_READBACK_FAILED'})}
        }
        $Result.FINAL_REPORT_PATH=[IO.Path]::Combine($ReportDir,'FINAL_REPORT.json')
        $Result.EVIDENCE_PERSISTENCE=if($failures.Count -eq 0){'AUXILIARY_REPORTS_SAVED_FINAL_WRITE_PENDING'}else{'FAIL'}
        $Result.REPORT_FAILURES=$failures.ToArray()
        if($failures.Count -gt 0){$Result.FINAL_GATE='BLOCKED';$Result.NEXT_ACTION='REVIEW_REPORT_FAILURE_NO_ROLLBACK';$ExitCode=1}
        $Result.SCRIPT_EXIT=$ExitCode
        try{WriteJson $Result.FINAL_REPORT_PATH $Result}
        catch{$failures.Add([ordered]@{artifact='FINAL_REPORT.json';type=$_.Exception.GetType().Name;code='WRITE_OR_READBACK_FAILED'});$Result.FINAL_GATE='BLOCKED';$Result.NEXT_ACTION='REVIEW_REPORT_FAILURE_NO_ROLLBACK';$ExitCode=1}
        $Result.REPORT_FAILURES=$failures.ToArray()
        $Result.EVIDENCE_PERSISTENCE=if($failures.Count -eq 0){'REPORTS_WRITTEN_AND_READBACK_MATCH'}else{'FAIL'}
    }else{$Result.EVIDENCE_PERSISTENCE='NOT_EXECUTED';$Result.FINAL_GATE='BLOCKED';$ExitCode=1}
    $Result.SCRIPT_EXIT=$ExitCode
    if($Result.EVIDENCE_PERSISTENCE -ne 'REPORTS_WRITTEN_AND_READBACK_MATCH' -and $null -ne $RunDir){
        try{WriteJson ([IO.Path]::Combine($RunDir,'FAILURE_FALLBACK.json')) $Result;$Result.FALLBACK_EVIDENCE='SAVED'}
        catch{$Result.FALLBACK_EVIDENCE='FAILED_TERMINAL_ONLY'}
    }
    $header='===== CJ PR53 GOVERNANCE SYNC FINAL REPORT ====='
    if($Host.UI.SupportsVirtualTerminal -and -not [Console]::IsOutputRedirected){Write-Host ("`e[1;38;2;0;160;210m$header`e[0m")}else{Write-Host $header -ForegroundColor Cyan}
    Write-Output (ConvertTo-Json -InputObject $Result -Depth 20)
}
exit $ExitCode
