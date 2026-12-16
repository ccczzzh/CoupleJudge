# CoupleJudge: synchronize local main to the already integrated exact GitHub main.
# No push, cleanup, stash, reset, Docker operation or database operation.
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($PSVersionTable.PSVersion.Major -lt 7 -or -not $IsWindows) { throw 'Windows pwsh 7 required.' }
Write-Host "$([char]27)[38;2;0;160;210m===== COUPLEJUDGE LOCAL MAIN FAST-FORWARD =====$([char]27)[0m"
$root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$old = 'bba25393c68d2e105fe1032b90cda017c3719878'
$target = 'd01b4da92be3a94a982e32eff4f84088fb0bf6be'
$expectedPaths = @('TODOLIST.md','docs/BASELINE_REGISTRY.json','docs/LESSONS_LEARNED.md')
$commands = [System.Collections.Generic.List[object]]::new()
$report = [ordered]@{utc=[DateTime]::UtcNow.ToString('o');source_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant();expected_old=$old;expected_target=$target;status='HOLD';commands=$commands;merge_attempted=$false;push='NOT_EXECUTED';docker='NOT_EXECUTED';database='NOT_EXECUTED'}
function Invoke-Git([string[]]$Arguments) {
    $path = (Get-Command git.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
    $p = [System.Diagnostics.Process]::new()
    try {
        $p.StartInfo.FileName = $path
        $p.StartInfo.UseShellExecute = $false
        $p.StartInfo.RedirectStandardOutput = $true
        $p.StartInfo.RedirectStandardError = $true
        foreach ($arg in (@('--no-optional-locks','-C',$root) + $Arguments)) { $p.StartInfo.ArgumentList.Add($arg) }
        if (-not $p.Start()) { throw 'Unable to start Git.' }
        $out = $p.StandardOutput.ReadToEndAsync()
        $err = $p.StandardError.ReadToEndAsync()
        if (-not $p.WaitForExit(120000)) {
            $p.Kill($true)
            $commands.Add([ordered]@{arguments=$Arguments;status='TIMEOUT'})
            throw 'Git timeout; preserve actual state, do not retry automatically.'
        }
        $stdout = $out.GetAwaiter().GetResult()
        $stderr = $err.GetAwaiter().GetResult()
        $commands.Add([ordered]@{arguments=$Arguments;exit_code=$p.ExitCode;stderr_present=([bool]$stderr.Trim())})
        if ($p.ExitCode -ne 0) { throw "Git exit $($p.ExitCode): $($Arguments[0]); inspect locally before retry." }
        return $stdout.TrimEnd("`r","`n")
    } finally { $p.Dispose() }
}
function Get-LocalStatus {
    return Invoke-Git @('status','--porcelain=v1','--untracked-files=normal')
}
function Assert-UntrackedOnly([string]$StatusText) {
    foreach ($line in ($StatusText -split '\r?\n')) {
        if ($line -and -not $line.StartsWith('?? ')) { throw 'Tracked/staged change detected; stop without changing main.' }
    }
}
try {
    if (-not (Test-Path -LiteralPath (Join-Path $root 'AGENTS.md') -PathType Leaf)) { throw 'Project root missing.' }
    $top = Invoke-Git @('rev-parse','--show-toplevel')
    if ([IO.Path]::GetFullPath($top) -ne [IO.Path]::GetFullPath($root)) { throw 'Git root mismatch.' }
    $remote = Invoke-Git @('remote','get-url','origin')
    if ($remote -notmatch '^(https://github\.com/|git@github\.com:|ssh://git@github\.com/)ccczzzh/CoupleJudge(\.git)?/?$') { throw 'Unexpected origin URL (not displayed).' }
    $report.before_head = Invoke-Git @('rev-parse','HEAD')
    if ($report.before_head -ne $old -or (Invoke-Git @('branch','--show-current')) -ne 'main') { throw 'Unexpected local main; no sync performed.' }
    $before = Get-LocalStatus
    Assert-UntrackedOnly $before
    $report.before_untracked_entries = @($before -split '\r?\n' | Where-Object { $_ }).Count
    $null = Invoke-Git @('fetch','--no-tags','--no-recurse-submodules','--no-auto-maintenance','origin','refs/heads/main:refs/remotes/origin/main')
    $report.fetched_origin_main = Invoke-Git @('rev-parse','refs/remotes/origin/main')
    if ($report.fetched_origin_main -ne $target) { throw 'Remote main changed; stop before fast-forward.' }
    $null = Invoke-Git @('merge-base','--is-ancestor',$old,$target)
    $paths = @((Invoke-Git @('diff','--name-only',$old,$target)) -split '\r?\n' | Where-Object { $_ })
    if (@(Compare-Object ($expectedPaths | Sort-Object) ($paths | Sort-Object)).Count -ne 0) { throw 'Unexpected incoming paths.' }
    $report.incoming_paths = $paths
    foreach ($relative in $paths) {
        # Also reject a pre-existing ignored/untracked file at either newly added path.
        if ($relative -in @('RELEASE_EFFORT_ESTIMATE.md','docs/BTWN_V1_0_Daily_Handover_2026-12-14_EOD.md') -and (Test-Path -LiteralPath (Join-Path $root $relative))) { throw 'Incoming added path already exists; preserve it.' }
    }
    if ((Get-LocalStatus) -cne $before -or (Invoke-Git @('rev-parse','HEAD')) -ne $old) { throw 'Local state changed during preparation.' }
    $report.merge_attempted = $true
    $null = Invoke-Git @('merge','--ff-only','--no-overwrite-ignore','--no-autostash','--no-edit',$target)
    $report.after_head = Invoke-Git @('rev-parse','HEAD')
    $after = Get-LocalStatus
    Assert-UntrackedOnly $after
    $report.after_untracked_entries = @($after -split '\r?\n' | Where-Object { $_ }).Count
    $report.untracked_status_unchanged = ($after -ceq $before)
    if ($report.after_head -ne $target -or -not $report.untracked_status_unchanged) { throw 'Post-sync verification mismatch; do not reset or retry.' }
    $report.status = 'LOCAL_MAIN_FAST_FORWARD_VERIFIED'
} catch {
    $report.failure = $_.Exception.Message
} finally {
    $report | ConvertTo-Json -Depth 8
}
if ($report.status -ne 'LOCAL_MAIN_FAST_FORWARD_VERIFIED') { exit 1 }
