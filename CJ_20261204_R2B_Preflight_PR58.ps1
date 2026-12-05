# CoupleJudge R2B PR58 preflight only. No push, candidate execution, or main mutation.
# Original Preflight SHA256: e6c3065e8bb942ea2912eb3ae61b6b5ce911c04636a4ec08f0ee39d8bcb3bc11; original R2B preserved.
# Save this exact source to the approved E-drive Testing/Scripts directory before invocation.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$ExpectedHelperSha256)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$git = 'D:\Program Files\Git\cmd\git.exe'
$gitSha = 'c470d205517c7a53ceca321df16a6e4549fcd52b576ab4d09536d36f26fda5a9'
$main = '9ed749cd5271e22b6891558b33aff3cbbd5b5773'
$url = 'https://github.com/ccczzzh/CoupleJudge.git'
$ref = 'refs/heads/checkpoint/2026-12-04-r12-f1-source-only-v1'
$candidateName = 'CJ_20261204_Source_Checkpoint_R2B_PR58.ps1'
$candidateSha = 'ff8cad1673b9492ea019cbd82c24825178605c66516e17d567be8d716d2f5b04'
$zipRel = 'Development\Review\CJ_A5_R12_F1_CLOSEOUT_20261204_R2_7548a4ba4042452682a79e30bb625fa5\CJ_A5_R12F1_COMPLETE_A_to_E_REVIEW.zip'
$zipSha = 'fa72b33eb5c130c7ca5d7fddd9df58b2ebdead01f5dc9913c68b162abb725026'
$id = 'CJ_20261204_R2B_PR58_PRECHECK_' + [guid]::NewGuid().ToString('N')
$stage = 'PRECHECK'
$exitCode = 1
$failure = ''
$failureLine = 0
$reportDir = $null
$saved = $null
$inventoryHash = $null
$reportHash = $null
$gitMeta = $null
$localGit = 'NOT_CHECKED'
$localHead = $null
$checks = [ordered]@{}
$gitCalls = [System.Collections.Generic.List[object]]::new()
$inventory = [System.Collections.Generic.List[object]]::new()
$missingScopes = [System.Collections.Generic.List[string]]::new()
$tracked = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
$modified = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
$staged = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
$untracked = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
$deleted = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
$scopes = @('Development/Stage','Development/Review','Development/Patches','Testing/Scripts')
function Header([string]$s) {
    if ($PSVersionTable.PSVersion.Major -ge 7 -and $null -ne $Host.UI.PSObject.Properties['SupportsVirtualTerminal'] -and $Host.UI.SupportsVirtualTerminal) { Write-Host ($PSStyle.Foreground.FromRgb(0,160,210) + $s + $PSStyle.Reset) }
    else { Write-Host $s -ForegroundColor Cyan }
}
function Require([bool]$ok,[string]$code) { if (-not $ok) { throw [InvalidOperationException]::new($code) } }
function Hash([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() }
function Guard([string]$p,[bool]$file) {
    $full = [IO.Path]::GetFullPath($p)
    Require ($full -ceq $p -and $full -match '^[CDE]:\\' -and -not $full.Substring(2).Contains(':')) 'PATH_NOT_APPROVED'
    $drive = [IO.Path]::GetPathRoot($full)
    $parts = @($full.Substring($drive.Length).Split('\',[StringSplitOptions]::RemoveEmptyEntries))
    $cur = $drive
    $entry = Get-Item -LiteralPath $cur -Force
    Require (($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'REPARSE_BLOCKED'
    for ($i=0; $i -lt $parts.Count; $i++) {
        $cur = Join-Path $cur $parts[$i]
        $entry = Get-Item -LiteralPath $cur -Force
        Require (($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'REPARSE_BLOCKED'
        if ($file -and $i -eq ($parts.Count-1)) { Require ($entry -is [IO.FileInfo]) 'NOT_A_FILE' }
        else { Require ($entry -is [IO.DirectoryInfo]) 'NOT_A_DIRECTORY' }
    }
}
function NewDir([string]$p) {
    Guard ([IO.Path]::GetDirectoryName($p)) $false
    Require (-not (Test-Path -LiteralPath $p)) 'DESTINATION_EXISTS'
    [void](New-Item -ItemType Directory -Path $p)
    Guard $p $false
}
function SaveJson([string]$p,$value) {
    Guard ([IO.Path]::GetDirectoryName($p)) $false
    $data = [Text.UTF8Encoding]::new($false).GetBytes(($value | ConvertTo-Json -Depth 12))
    $stream = [IO.File]::Open($p,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try { $stream.Write($data,0,$data.Length); $stream.Flush($true) } finally { $stream.Dispose() }
    Require ((Hash $p) -ceq [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($data)).ToLowerInvariant()) 'REPORT_READBACK_MISMATCH'
}
function GitRead([string]$tag,[string[]]$argv) {
    $errFile = Join-Path $reportDir ($tag + '.stderr.txt')
    $outFile = Join-Path $reportDir ($tag + '.stdout.txt')
    $lines = @(& $git --no-optional-locks -C $root -c core.fsmonitor=false -c core.untrackedCache=false -c core.quotepath=false @argv 2> $errFile)
    $nativeExit = $LASTEXITCODE
    Require (-not (Test-Path -LiteralPath $outFile)) 'GIT_LOG_EXISTS'
    [IO.File]::WriteAllText($outFile,($lines -join "`n"),[Text.UTF8Encoding]::new($false))
    $gitCalls.Add([ordered]@{tag=$tag;exit=$nativeExit;stdout_sha256=(Hash $outFile);stderr_sha256=(Hash $errFile)})
    Require ($nativeExit -eq 0) ('GIT_READ_FAILED_' + $tag)
    return $lines
}
function AddEntry($entry,[string]$scope,[string]$relative) {
    $reparse = ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0
    $class = 'LOCAL_ONLY_OR_IGNORED_EXCLUDED'
    if ($reparse) { $class = 'REPARSE_NOT_FOLLOWED_EXCLUDED' }
    elseif ($relative -ceq $zipRel.Replace('\','/')) { $class = 'PINNED_INPUT_ZIP_LOCAL_ONLY' }
    elseif ($relative -ceq ('Testing/Scripts/' + $id + '/' + $candidateName)) { $class = 'PINNED_R2B_LOCAL_ONLY' }
    elseif ($scope -ceq 'Downloads') { $class = 'RELEVANT_DOWNLOAD_LOCAL_ONLY' }
    elseif ($localGit -ceq 'NO_LOCAL_DOT_GIT') { $class = 'TRACKING_UNVERIFIED_EXCLUDED' }
    elseif ($deleted.Contains($relative)) { $class = 'TRACKED_MISSING_OR_REPLACED_EXCLUDED' }
    elseif ($staged.Contains($relative)) { $class = 'STAGED_CHANGED_EXCLUDED' }
    elseif ($modified.Contains($relative)) { $class = 'TRACKED_MODIFIED_EXCLUDED' }
    elseif ($tracked.Contains($relative)) { $class = 'TRACKED_EXCLUDED' }
    elseif ($untracked.Contains($relative)) { $class = 'UNTRACKED_EXCLUDED' }
    $bytes = $null
    if ($entry -is [IO.FileInfo] -and -not $reparse) { $bytes = [long]$entry.Length }
    $inventory.Add([ordered]@{scope=$scope;relative_path=$relative;bytes=$bytes;last_write_utc=$entry.LastWriteTimeUtc.ToString('o');created_utc=$entry.CreationTimeUtc.ToString('o');classification=$class;reparse=$reparse})
}
Header '===== CJ R2B PR58 READ-ONLY PREFLIGHT ====='
try {
    Require ($PSVersionTable.PSVersion.ToString() -ceq '7.6.10') 'POWERSHELL_VERSION_MISMATCH'
    Require ((Get-ExecutionPolicy).ToString() -ceq 'RemoteSigned') 'EXECUTION_POLICY_MISMATCH'
    Guard $root $false
    Guard (Join-Path $root 'Testing\Runs') $false
    Guard (Join-Path $root 'Testing\Scripts') $false
    $reportDir = Join-Path $root ('Testing\Runs\' + $id)
    NewDir $reportDir
    $stage = 'SOURCE_PRESERVATION'
    Guard $PSCommandPath $true
    Require ($PSCommandPath.StartsWith((Join-Path $root 'Testing\Scripts') + '\',[StringComparison]::OrdinalIgnoreCase)) 'HELPER_NOT_SAVED_ON_E'
    Require ($ExpectedHelperSha256 -cmatch '^[0-9a-f]{64}$' -and (Hash $PSCommandPath) -ceq $ExpectedHelperSha256) 'HELPER_PIN_MISMATCH'
    $downloads = Join-Path $env:USERPROFILE 'Downloads'
    Guard $downloads $false
    $source = Join-Path $downloads $candidateName
    Guard $source $true
    Require ((Get-Item -LiteralPath $source).Length -eq 45586 -and (Hash $source) -ceq $candidateSha) 'R2B_SOURCE_MISMATCH'
    $sourceDir = Join-Path $root ('Testing\Scripts\' + $id)
    NewDir $sourceDir
    $saved = Join-Path $sourceDir $candidateName
    [IO.File]::Copy($source,$saved,$false)
    Guard $saved $true
    Require ((Hash $saved) -ceq $candidateSha) 'SAVED_R2B_MISMATCH'
    $tokens = $null; $parseErrors = $null
    [void][Management.Automation.Language.Parser]::ParseFile($saved,[ref]$tokens,[ref]$parseErrors)
    Require (@($parseErrors).Count -eq 0) 'R2B_NATIVE_PARSER_FAILED'
    Unblock-File -LiteralPath $saved
    Require ((Hash $saved) -ceq $candidateSha) 'R2B_POST_UNBLOCK_MISMATCH'
    $checks.source_preserved = 'MATCH'; $checks.native_parser = 'PASS'; $checks.post_unblock = 'MATCH'
    $stage = 'EXACT_INPUT_AND_GIT'
    $zipPath = Join-Path $root $zipRel
    Guard $zipPath $true
    Require ((Get-Item -LiteralPath $zipPath).Length -eq 112577 -and (Hash $zipPath) -ceq $zipSha) 'INPUT_ZIP_MISMATCH'
    foreach ($sub in @('Testing\Reports','Backups')) { Guard (Join-Path $root $sub) $false }
    Guard $git $true
    Require ((Hash $git) -ceq $gitSha) 'GIT_BINARY_MISMATCH'
    $v = (Get-Item -LiteralPath $git).VersionInfo
    $gitMeta = [ordered]@{file_version=$v.FileVersion;product_version=$v.ProductVersion;numeric=('{0}.{1}.{2}.{3}' -f $v.FileMajorPart,$v.FileMinorPart,$v.FileBuildPart,$v.FilePrivatePart)}
    Require ($gitMeta.file_version -ceq '2.55.0.windows.4' -and $gitMeta.product_version -ceq '2.55.0.windows.4' -and $gitMeta.numeric -ceq '2.55.0.4') 'GIT_VERSION_METADATA_MISMATCH'
    foreach ($name in @('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CONFIG','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS','GIT_NAMESPACE','GIT_TEMPLATE_DIR','GIT_TRACE','GIT_TRACE_PACKET','GIT_TRACE_CURL','GIT_TRACE2','GIT_TRACE2_EVENT','GIT_TRACE2_PERF')) { Require ([string]::IsNullOrEmpty([Environment]::GetEnvironmentVariable($name))) 'UNEXPECTED_GIT_ENVIRONMENT' }
    $env:GIT_TERMINAL_PROMPT = '0'; $env:GCM_INTERACTIVE = 'Never'
    $dotGit = Join-Path $root '.git'
    if (Test-Path -LiteralPath $dotGit) { Guard $dotGit $false; $localGit = 'LOCAL_DOT_GIT_PRESENT' }
    else { $localGit = 'NO_LOCAL_DOT_GIT' }
    Require ((@(GitRead 'version' @('--version')) -join "`n") -ceq 'git version 2.55.0.windows.4') 'GIT_RUNTIME_VERSION_MISMATCH'
    Require ((@(GitRead 'url' @('ls-remote','--get-url',$url)) -join "`n") -ceq $url) 'GIT_URL_REWRITTEN'
    Require ((@(GitRead 'main' @('ls-remote','--refs',$url,'refs/heads/main')) -join "`n") -ceq ($main + "`trefs/heads/main")) 'REMOTE_MAIN_MISMATCH'
    Require (@(GitRead 'checkpoint' @('ls-remote','--refs',$url,$ref)).Count -eq 0) 'CHECKPOINT_ALREADY_EXISTS'
    $checks.input_zip = 'MATCH'; $checks.git_identity = 'MATCH'; $checks.remote_main = 'MATCH'; $checks.checkpoint_branch = 'ABSENT'
    $stage = 'SCOPED_LOCAL_INVENTORY'
    if ($localGit -ceq 'LOCAL_DOT_GIT_PRESENT') {
        $top = @(GitRead 'local-top' @('rev-parse','--show-toplevel')) -join "`n"
        Require ($top.Replace('/','\') -ieq $root) 'LOCAL_GIT_ROOT_MISMATCH'
        $localHead = @(GitRead 'local-head' @('rev-parse','HEAD')) -join "`n"
        Require ($localHead -cmatch '^[0-9a-f]{40}$') 'LOCAL_HEAD_INVALID'
        foreach ($p in @(GitRead 'tracked' (@('ls-files','--cached','--') + $scopes))) { [void]$tracked.Add([string]$p) }
        foreach ($p in @(GitRead 'modified' (@('ls-files','--modified','--') + $scopes))) { [void]$modified.Add([string]$p) }
        foreach ($p in @(GitRead 'staged' (@('diff','--cached','--name-only','--no-ext-diff','--no-textconv','HEAD','--') + $scopes))) { [void]$staged.Add([string]$p) }
        foreach ($p in @(GitRead 'untracked' (@('ls-files','--others','--exclude-standard','--') + $scopes))) { [void]$untracked.Add([string]$p) }
        foreach ($p in @(GitRead 'deleted' (@('ls-files','--deleted','--') + $scopes))) { [void]$deleted.Add([string]$p) }
        $localGit = 'SCOPED_INDEX_INVENTORY_READ'
    }
    foreach ($scope in $scopes) {
        $dir = Join-Path $root $scope.Replace('/','\')
        if (-not (Test-Path -LiteralPath $dir)) { $missingScopes.Add($scope); continue }
        Guard $dir $false
        $queue = [System.Collections.Generic.Stack[string]]::new()
        $queue.Push($dir)
        while ($queue.Count -gt 0) {
            $current = $queue.Pop()
            Guard $current $false
            foreach ($entry in @(Get-ChildItem -LiteralPath $current -Force)) {
                $relative = $entry.FullName.Substring($root.Length+1).Replace('\','/')
                if (($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { AddEntry $entry $scope $relative; continue }
                if ($entry -is [IO.DirectoryInfo]) { $queue.Push($entry.FullName) }
                elseif ($entry -is [IO.FileInfo]) { AddEntry $entry $scope $relative }
                else { throw [InvalidOperationException]::new('UNEXPECTED_INVENTORY_ENTRY') }
            }
        }
    }
    foreach ($entry in @(Get-ChildItem -LiteralPath $downloads -Force -File | Where-Object { $_.Name -match '^CJ_(20261204_|A5_R12)' })) { AddEntry $entry 'Downloads' $entry.Name }
    $stage = 'INVENTORY_PERSISTENCE'
    $inventoryPath = Join-Path $reportDir 'PRIVATE_INVENTORY.json'
    SaveJson $inventoryPath ([ordered]@{scope=$scopes;downloads_filter='^CJ_(20261204_|A5_R12)';metadata_only=$true;local_git=$localGit;local_head=$localHead;missing_scopes=@($missingScopes.ToArray());tracked_missing=@($deleted);staged_changed=@($staged);entries=@($inventory.ToArray());exclusions='Every inventory file is excluded from direct upload; only the 25 pinned inner ZIP/embedded assets in R2B are eligible after review. No raw inventory or Git logs upload.'})
    $inventoryHash = Hash $inventoryPath
    Require ((Hash $saved) -ceq $candidateSha -and (Hash $zipPath) -ceq $zipSha -and (Hash $git) -ceq $gitSha -and (Hash $PSCommandPath) -ceq $ExpectedHelperSha256) 'FINAL_PIN_MISMATCH'
    $checks.inventory = 'SAVED_LOCAL_REVIEW_REQUIRED'
    $stage = 'READY_FOR_OWNER_INVENTORY_REVIEW'
    $exitCode = 0
} catch {
    $failureLine = $_.InvocationInfo.ScriptLineNumber
    $failure = $_.Exception.Message
    if ($failure -cnotmatch '^[A-Z0-9_-]+$') { $failure = 'REDACTED_EXCEPTION' }
}
if ($null -ne $reportDir -and (Test-Path -LiteralPath $reportDir -PathType Container)) {
    try {
        $reportPath = Join-Path $reportDir 'PRECHECK_REPORT.json'
        $counts = [ordered]@{}
        foreach ($group in @($inventory.ToArray() | Group-Object classification)) { $counts[$group.Name] = $group.Count }
        SaveJson $reportPath ([ordered]@{run_id=$id;stage=$stage;exit=$exitCode;failure=$failure;failure_line=$failureLine;main=$main;ll='3.78';registry='1.88/674';helper_sha256=$ExpectedHelperSha256;candidate_sha256=$candidateSha;saved_candidate=$saved;input_zip_sha256=$zipSha;git_sha256=$gitSha;git_metadata=$gitMeta;local_git=$localGit;local_head=$localHead;checks=$checks;inventory_count=$inventory.Count;inventory_counts=$counts;missing_scopes=@($missingScopes.ToArray());tracked_missing_count=$deleted.Count;inventory_sha256=$inventoryHash;git_calls=@($gitCalls.ToArray());invocation='E-saved helper -ExpectedHelperSha256 <pinned SHA256>';push_attempted=$false;r2b_executed=$false;remote_restored=0;release_gate='V1_NO_GO';daily_closeout='INCOMPLETE';limitations=@('Point-in-time metadata and scoped local Git index only.','No historical file body inspection, no traversal through reparse points.','No upload, no R2B invocation, no exhaustive backup claim.','Private inventory and Git logs remain on E.','Inventory review required before checkpoint execution.')})
        $reportHash = Hash $reportPath
    } catch { $exitCode = 1; $stage = 'REPORT_PERSISTENCE_BLOCKED'; $failure = 'REPORT_WRITE_OR_READBACK_FAILED' }
}
Header '===== CJ R2B PR58 PREFLIGHT RESULT ====='
Write-Output "RUN_ID=$id"
Write-Output "STAGE=$stage; EXIT=$exitCode"
foreach ($k in $checks.Keys) { Write-Output ($k.ToUpperInvariant() + '=' + $checks[$k]) }
foreach ($g in @($inventory.ToArray() | Group-Object classification)) { Write-Output ('INVENTORY_CLASS_' + $g.Name + '=' + $g.Count) }
Write-Output "LOCAL_GIT=$localGit"
Write-Output "INVENTORY_COUNT=$($inventory.Count); TRACKED=$($tracked.Count); MODIFIED=$($modified.Count); STAGED=$($staged.Count); UNTRACKED=$($untracked.Count); TRACKED_MISSING=$($deleted.Count); MISSING_SCOPES=$($missingScopes.Count)"
if ($null -ne $inventoryHash) { Write-Output "INVENTORY_SHA256=$inventoryHash" }
if ($null -ne $saved) { Write-Output "SAVED_R2B=$saved" }
if ($null -ne $reportHash) { Write-Output "REPORT_PATH=$reportPath"; Write-Output "REPORT_SHA256=$reportHash" }
if ($exitCode -ne 0) { Write-Output "ERROR=$failure; LINE=$failureLine; NO_AUTOMATIC_RETRY" }
Write-Output 'PUSH_ATTEMPTED=False; R2B_EXECUTED=False; REMOTE_RESTORED=0/25; F2=NOT_STARTED; DAILY_CLOSEOUT=INCOMPLETE; RELEASE_GATE=V1_NO_GO'
exit $exitCode
