# F06 R3 same-user offline bootstrap environment comparison; no issuer account or workflow execution.
# Exact bootstrap literal copied from reviewed workflow blob fe04ffc4fa72ba1a93c35b70b489268dd1af4719.
# Reuse existing R3 synthetic success payload; isolate only inherited vs minimal environment.
[CmdletBinding()]
param([Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string]$ExpectedScriptBlob)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($PSVersionTable.PSEdition -ne 'Core' -or $PSVersionTable.PSVersion.Major -lt 7 -or !$IsWindows) { throw 'Windows PowerShell 7 (pwsh) required' }
if ([Console]::IsOutputRedirected) { Write-Host '===== F06 R3 OFFLINE ENVIRONMENT DIAGNOSTIC =====' }
elseif ($env:COLORTERM -in @('truecolor','24bit')) { Write-Host "$([char]27)[1;38;2;0;160;210m===== F06 R3 OFFLINE ENVIRONMENT DIAGNOSTIC =====$([char]27)[0m" }
else { Write-Host '===== F06 R3 OFFLINE ENVIRONMENT DIAGNOSTIC =====' -ForegroundColor Cyan }
$root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$runRoot = Join-Path $root 'Testing\Runs'
$run = Split-Path -Parent $PSCommandPath
if ((Split-Path -Parent $run) -ine $runRoot -or (Split-Path -Leaf $run) -cnotmatch '^F06-R3-ENV-[0-9A-Za-z-]+$') { throw 'Save source in a new isolated F06-R3-ENV run directory first' }
foreach ($p in @($root,(Join-Path $root 'Testing'),$runRoot,$run,$PSCommandPath)) {
    if ((Get-Item -LiteralPath $p).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected reparse point' }
}
$relative = 'Testing/Runs/' + (Split-Path -Leaf $run) + '/'
$repo = & git -C $root rev-parse --show-toplevel
if ($LASTEXITCODE -ne 0 -or ($repo -replace '/','\') -ine $root) { throw 'Repository identity mismatch' }
& git -C $root check-ignore -q -- $relative
if ($LASTEXITCODE -ne 0) { throw 'Unique run directory must be Git-ignored' }
$tracked = @(& git -C $root ls-files -- $relative)
if ($LASTEXITCODE -ne 0 -or $tracked.Count -ne 0) { throw 'Run directory contains tracked files' }
$reportPath = Join-Path $run 'result.json'
if (Test-Path -LiteralPath $reportPath) { throw 'Refuse to overwrite existing result' }
$bytes = [IO.File]::ReadAllBytes($PSCommandPath)
$header = [Text.Encoding]::ASCII.GetBytes(('blob ' + $bytes.Length + [char]0))
$blob = [Convert]::ToHexString([Security.Cryptography.SHA1]::HashData([byte[]]($header + $bytes))).ToLowerInvariant()
if ($blob -cne $ExpectedScriptBlob) { throw 'Exact source blob mismatch' }
$sha = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
try {
    if (([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Refuse elevated parent; use ordinary non-elevated pwsh' }
} finally { $identity.Dispose() }
$exe = 'C:\Program Files\PowerShell\7\pwsh.exe'
if (!(Test-Path -LiteralPath $exe -PathType Leaf) -or !(Test-Path -LiteralPath 'C:\Windows\System32' -PathType Container) -or $env:SystemRoot -ine 'C:\Windows' -or $env:WINDIR -ine 'C:\Windows') { throw 'Local executable or Windows root differs from pinned fixture' }
$bootstrap = '$ErrorActionPreference=''Stop'';try{$s=[ScriptBlock]::Create([Text.Encoding]::Unicode.GetString([Convert]::FromBase64String([Console]::In.ReadToEnd())))}catch{[Console]::Error.WriteLine(''ISSUER_BOOTSTRAP_FAILED'');exit 1};try{& $s}catch{[Console]::Error.WriteLine(''ISSUER_CHILD_FAILED'');exit 1}'
$encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($bootstrap))
$payload = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes("'fixture-ok'"))
$commandLength = ('"' + $exe + '" -NoProfile -NonInteractive -EncodedCommand ' + $encoded).Length
if ($commandLength -ne 860 -or $payload.Length -gt 8192) { throw 'Pinned bootstrap or input bound changed' }
function Invoke-EnvironmentCase {
    param([bool]$Minimal)
    $result = [ordered]@{ mode=$(if ($Minimal) {'SYSTEMROOT_WINDIR_ONLY'} else {'INHERITED'}); stage='SETUP'; exitCode=$null; stdoutChars=$null; stderrChars=$null; stderrNonblank=$null; phase='UNDETERMINED'; stdoutMatchesFixture=$false; cleanup='NO_PROCESS'; outcome='HARNESS_FAILURE' }
    $p = $null
    try {
        $start = [Diagnostics.ProcessStartInfo]::new($exe)
        $start.UseShellExecute = $false
        $start.WorkingDirectory = 'C:\Windows\System32'
        if ($Minimal) {
            $start.Environment.Clear()
            $start.Environment['SystemRoot'] = 'C:\Windows'
            $start.Environment['WINDIR'] = 'C:\Windows'
        }
        $start.RedirectStandardInput = $true
        $start.StandardInputEncoding = [Text.UTF8Encoding]::new($false)
        $start.RedirectStandardOutput = $true
        $start.RedirectStandardError = $true
        foreach ($arg in '-NoProfile','-NonInteractive','-EncodedCommand',$encoded) { $start.ArgumentList.Add($arg) }
        $result.stage = 'LAUNCH'
        $p = [Diagnostics.Process]::Start($start)
        if ($null -eq $p) { throw 'Process not started' }
        $result.stage = 'OUTPUT_SETUP'
        $outBuffer = [char[]]::new(8193)
        $errBuffer = [char[]]::new(8193)
        $o = $p.StandardOutput.ReadBlockAsync($outBuffer,0,$outBuffer.Length)
        $e = $p.StandardError.ReadBlockAsync($errBuffer,0,$errBuffer.Length)
        $result.stage = 'INPUT_WRITE'
        if (!$p.StandardInput.WriteAsync($payload).Wait(5000)) { throw 'Write timeout' }
        $result.stage = 'INPUT_FLUSH'
        if (!$p.StandardInput.FlushAsync().Wait(5000)) { throw 'Flush timeout' }
        $p.StandardInput.Close()
        $result.stage = 'CHILD_WAIT'
        if (!$p.WaitForExit(30000)) { throw 'Child timeout' }
        $result.exitCode = $p.ExitCode
        $result.stage = 'OUTPUT_READ'
        if (![Threading.Tasks.Task]::WaitAll([Threading.Tasks.Task[]]@($o,$e),5000)) { throw 'Read timeout' }
        $result.stdoutChars = $o.Result
        $result.stderrChars = $e.Result
        if ($o.Result -gt 8192 -or $e.Result -gt 8192) { throw 'Output bound exceeded' }
        $out = [string]::new($outBuffer,0,$o.Result)
        $err = [string]::new($errBuffer,0,$e.Result)
        $result.stderrNonblank = ![string]::IsNullOrWhiteSpace($err)
        $result.stdoutMatchesFixture = $out.Trim() -ceq 'fixture-ok'
        if ($err.Trim() -ceq 'ISSUER_BOOTSTRAP_FAILED') { $result.phase = 'BOOTSTRAP' }
        elseif ($err.Trim() -ceq 'ISSUER_CHILD_FAILED') { $result.phase = 'CHILD_SCRIPT' }
        $result.stage = 'RESULT_GUARD'
        $result.outcome = if ($result.exitCode -eq 0 -and !$result.stderrNonblank -and $result.stdoutMatchesFixture) {'FIXTURE_PASS'} else {'FIXTURE_FAIL'}
    } catch {
        # Do not emit exception, raw streams, identity or inherited environment values.
        $result.outcome = 'HARNESS_FAILURE'
    } finally {
        if ($null -ne $p) {
            $result.cleanup = 'FAILED'
            try {
                if (!$p.HasExited) { $p.Kill($true); if (!$p.WaitForExit(10000)) { throw 'Cleanup timeout' } }
                $result.cleanup = 'EXIT_VERIFIED'
            } catch { $result.cleanup = 'FAILED' }
            finally { try { $p.Dispose() } catch { $result.cleanup = 'FAILED' } }
        }
    }
    return $result
}
$cases = [Collections.Generic.List[object]]::new()
$cases.Add((Invoke-EnvironmentCase -Minimal $false))
if ($cases[0].cleanup -eq 'EXIT_VERIFIED' -and $cases[0].outcome -ne 'HARNESS_FAILURE') { $cases.Add((Invoke-EnvironmentCase -Minimal $true)) }
$verdict = 'INCONCLUSIVE'
if ($cases.Count -eq 2 -and @($cases | Where-Object { $_.cleanup -ne 'EXIT_VERIFIED' -or $_.outcome -eq 'HARNESS_FAILURE' }).Count -eq 0) {
    if ($cases[0].outcome -eq 'FIXTURE_PASS' -and $cases[1].outcome -eq 'FIXTURE_FAIL') { $verdict = 'CONTROL_PASS_MINIMAL_FAIL' }
    elseif ($cases[0].outcome -eq 'FIXTURE_PASS' -and $cases[1].outcome -eq 'FIXTURE_PASS') { $verdict = 'NO_REPRODUCTION' }
    else { $verdict = 'CONTROL_FAILED' }
}
$exit = if ($verdict -in @('CONTROL_PASS_MINIMAL_FAIL','NO_REPRODUCTION')) { 0 } else { 1 }
$report = [ordered]@{ result=$verdict; scope='same-user non-elevated synthetic bootstrap only'; base='1d5422c0c6ebefb348581081b28dd13fb8fb8177'; workflowBlob='fe04ffc4fa72ba1a93c35b70b489268dd1af4719'; registry='2.02'; lessons='4.02'; scriptBlob=$blob; scriptSha256=$sha; scriptBytes=$bytes.Length; powershell=$PSVersionTable.PSVersion.ToString(); childFileVersion=(Get-Item -LiteralPath $exe).VersionInfo.FileVersion; commandLength=$commandLength; payload='fixture-ok'; outputLimit=8192; cases=@($cases.ToArray()); rawChildStreams='NOT_RETAINED_REDACTED_METRICS_ONLY'; hostedExecution='NOT_EXECUTED'; nativeExecution='NOT_EXECUTED'; issuerIdentityMeasured=$false; rootCause='OPEN'; exitCode=$exit; utc=[DateTime]::UtcNow.ToString('o') }
$json = $report | ConvertTo-Json -Depth 6
$stream = [IO.File]::Open($reportPath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
try { $data = [Text.UTF8Encoding]::new($false).GetBytes($json); $stream.Write($data,0,$data.Length) } finally { $stream.Dispose() }
Write-Output $json
Write-Host '===== FINAL REPORT ====='
Write-Host ('Result: ' + $verdict + '; exit: ' + $exit)
Write-Host ('Evidence: ' + $relative + 'result.json')
Write-Host ('Evidence SHA256: ' + (Get-FileHash -LiteralPath $reportPath -Algorithm SHA256).Hash.ToLowerInvariant())
Write-Host 'CJ-STD-001 sections 9/10: failure record integrated; no baseline promotion. Hosted/native not executed; root cause OPEN.'
exit $exit
