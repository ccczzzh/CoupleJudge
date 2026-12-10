# Offline parser and synthetic diagnostic regression (R3 + R4). Never runs the workflow or creates accounts.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$WorkflowPath,
    [Parameter(Mandatory)][string]$ExpectedWorkflowBlob
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($PSVersionTable.PSEdition -ne 'Core' -or $PSVersionTable.PSVersion.Major -lt 7) { throw 'PowerShell 7 required' }
$checks = [System.Collections.Generic.List[string]]::new()
function Assert-Check {
    param([string]$Name,[bool]$Condition)
    if (!$Condition) { throw "FAIL $Name" }
    $checks.Add($Name)
    Write-Host "PASS $Name"
}
function Parse-Checked {
    param([string]$Text,[string]$Name)
    $tokens = $null
    $errors = $null
    $ast = [System.Management.Automation.Language.Parser]::ParseInput($Text,[ref]$tokens,[ref]$errors)
    Assert-Check $Name ($errors.Count -eq 0)
    return $ast
}
$bytes = [IO.File]::ReadAllBytes((Resolve-Path -LiteralPath $WorkflowPath).Path)
$header = [Text.Encoding]::ASCII.GetBytes(('blob ' + $bytes.Length + [char]0))
$blob = [Convert]::ToHexString([Security.Cryptography.SHA1]::HashData([byte[]]($header + $bytes))).ToLowerInvariant()
Assert-Check 'workflow exact Git blob' ($blob -ceq $ExpectedWorkflowBlob)
$workflowHash = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes))
$lines = [Text.Encoding]::UTF8.GetString($bytes) -split '\r?\n'
$starts = @(for ($i=0; $i -lt $lines.Count; $i++) { if ($lines[$i] -ceq '        run: |') { $i } })
Assert-Check 'single literal run block' ($starts.Count -eq 1)
$outer = @(for ($i=$starts[0]+1; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -eq '') { '' }
    elseif ($lines[$i].StartsWith('          ')) { $lines[$i].Substring(10) }
    else { throw 'Unexpected YAML block indentation' }
}) -join [Environment]::NewLine
$ast = Parse-Checked $outer 'outer PowerShell parser'
function Get-Literal {
    param([string]$Name)
    $nodes = @($ast.FindAll({param($n) $n -is [System.Management.Automation.Language.AssignmentStatementAst] -and
        $n.Left -is [System.Management.Automation.Language.VariableExpressionAst] -and
        $n.Left.VariablePath.UserPath -ceq $Name},$true))
    Assert-Check "$Name one assignment" ($nodes.Count -eq 1)
    $literals = @($nodes[0].Right.FindAll({param($n) $n -is [System.Management.Automation.Language.StringConstantExpressionAst]},$true))
    Assert-Check "$Name literal only" ($literals.Count -eq 1 -and
        $nodes[0].Right.Extent.Text.Trim() -ceq $literals[0].Extent.Text.Trim() -and
        $literals[0].StringConstantType -in @('SingleQuoted','SingleQuotedHereString'))
    return $literals[0].Value
}
$bootstrap = Get-Literal 'bootstrap'
$child = Get-Literal 'child'
$null = Parse-Checked $bootstrap 'bootstrap PowerShell parser'
$null = Parse-Checked $child 'child PowerShell parser'
$encodedBootstrap = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($bootstrap))
$commandLength = ('"C:\Program Files\PowerShell\7\pwsh.exe" -NoProfile -NonInteractive -EncodedCommand ' + $encodedBootstrap).Length
Assert-Check 'credential launch length below 1024' ($commandLength -lt 1024)

# Load only the pure result-validation function AST from the pinned workflow, not the host script.
$helpers = @($ast.FindAll({param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq 'Read-IssuerResult'},$true))
Assert-Check 'one pure result helper' ($helpers.Count -eq 1)
. ([scriptblock]::Create($helpers[0].Extent.Text))
$sid = 'S-1-5-21-111-222-333-1001'
$secret = 'SYNTHETIC_ONLY_SECRET_MARKER'
$valid = '{"sid":"S-1-5-21-111-222-333-1001","administrator":false,"privileges":{"SeAssignPrimaryTokenPrivilege":{"present":true,"state":"Enabled"},"SeIncreaseQuotaPrivilege":{"present":false,"state":"Absent"}}}'
function Test-ResultFixture {
    param([string]$Name,[int]$Code,[string]$Out,[string]$Err,[string]$Stage,[string]$Category,
        [string]$Phase='UNDETERMINED',[bool]$ExpectedOk=$false,[string]$ExpectedShape='AUTO')
    $diagnostic = [ordered]@{stage='OUTPUT_READ';category='STAGE_FAILURE';reportedChildPhase='UNDETERMINED';
        childExitCode=$Code;stdoutCharsRead=$Out.Length;stderrCharsRead=$Err.Length;stderrNonblank=$null;stderrShape='UNDETERMINED';outputLimit=8192}
    $ok = $false
    $probe = $null
    try {
        $probe = Read-IssuerResult -ChildExitCode $Code -OutputText $Out -ErrorText $Err -ExpectedSid $sid -Diagnostic $diagnostic
        $ok = $true
    } catch {}
    $json = $diagnostic | ConvertTo-Json -Compress
    if ($ExpectedShape -ceq 'AUTO') {
        $ExpectedShape = $(if ([string]::IsNullOrWhiteSpace($Err)) { 'EMPTY' } else { 'TEXT' })
    }
    $matches = $ok -eq $ExpectedOk -and $diagnostic.stage -ceq $Stage -and
        $diagnostic.category -ceq $Category -and $diagnostic.reportedChildPhase -ceq $Phase -and
        $diagnostic.stderrShape -ceq $ExpectedShape -and
        $diagnostic.stderrNonblank -eq (![string]::IsNullOrWhiteSpace($Err)) -and
        $diagnostic.childExitCode -eq $Code -and !$json.Contains($secret) -and !$json.Contains($sid)
    if ($ExpectedOk) { $matches = $matches -and $null -ne $probe -and $probe.sid -ceq $sid }
    Assert-Check $Name $matches
}
Test-ResultFixture 'valid result' 0 $valid '' 'RESULT_VERIFIED' 'NONE' 'UNDETERMINED' $true
Test-ResultFixture 'whitespace stderr permitted' 0 $valid '   ' 'RESULT_VERIFIED' 'NONE' 'UNDETERMINED' $true
Test-ResultFixture 'nonzero exit only' 7 '' '' 'RESULT_GUARD' 'CHILD_EXIT_NONZERO'
Test-ResultFixture 'nonblank stderr only' 0 $valid $secret 'RESULT_GUARD' 'CHILD_STDERR_NONBLANK'
Test-ResultFixture 'exit and stderr' 7 '' $secret 'RESULT_GUARD' 'CHILD_EXIT_NONZERO_AND_STDERR'
Test-ResultFixture 'bootstrap failure marker' 1 '' 'ISSUER_BOOTSTRAP_FAILED' 'RESULT_GUARD' 'CHILD_EXIT_NONZERO_AND_STDERR' 'BOOTSTRAP'
Test-ResultFixture 'child failure marker' 1 '' 'ISSUER_CHILD_FAILED' 'RESULT_GUARD' 'CHILD_EXIT_NONZERO_AND_STDERR' 'CHILD_SCRIPT'
Test-ResultFixture 'marker with exit zero is not phase evidence' 0 $valid 'ISSUER_CHILD_FAILED' 'RESULT_GUARD' 'CHILD_STDERR_NONBLANK'
Test-ResultFixture 'identity phase marker' 1 '' 'ISSUER_CHILD_FAILED:IDENTITY' 'RESULT_GUARD' 'CHILD_EXIT_NONZERO_AND_STDERR' 'CHILD_IDENTITY'
Test-ResultFixture 'privilege phase marker' 1 '' 'ISSUER_CHILD_FAILED:PRIVILEGES' 'RESULT_GUARD' 'CHILD_EXIT_NONZERO_AND_STDERR' 'CHILD_PRIVILEGES'
Test-ResultFixture 'result phase marker' 1 '' 'ISSUER_CHILD_FAILED:RESULT' 'RESULT_GUARD' 'CHILD_EXIT_NONZERO_AND_STDERR' 'CHILD_RESULT'
Test-ResultFixture 'mixed standalone marker redacted' 1 '' ($secret + [Environment]::NewLine + 'ISSUER_CHILD_FAILED:IDENTITY') 'RESULT_GUARD' 'CHILD_EXIT_NONZERO_AND_STDERR' 'CHILD_IDENTITY'
Test-ResultFixture 'CLIXML header only is not a phase' 1 '' ('#< CLIXML' + [Environment]::NewLine + '<S>' + $secret + '</S>') 'RESULT_GUARD' 'CHILD_EXIT_NONZERO_AND_STDERR' 'UNDETERMINED' $false 'CLIXML_HEADER'
Test-ResultFixture 'CLIXML header and standalone marker' 1 '' ('#< CLIXML' + [Environment]::NewLine + 'ISSUER_BOOTSTRAP_FAILED') 'RESULT_GUARD' 'CHILD_EXIT_NONZERO_AND_STDERR' 'BOOTSTRAP' $false 'CLIXML_HEADER'
Test-ResultFixture 'marker substring not accepted' 1 '' ('prefix ISSUER_CHILD_FAILED:IDENTITY ' + $secret) 'RESULT_GUARD' 'CHILD_EXIT_NONZERO_AND_STDERR'
Test-ResultFixture 'marker in XML text not accepted' 1 '' ('#< CLIXML' + [Environment]::NewLine + '<S>ISSUER_CHILD_FAILED:IDENTITY</S>') 'RESULT_GUARD' 'CHILD_EXIT_NONZERO_AND_STDERR' 'UNDETERMINED' $false 'CLIXML_HEADER'
Test-ResultFixture 'duplicate markers not accepted' 1 '' ("ISSUER_CHILD_FAILED:IDENTITY`nISSUER_CHILD_FAILED:IDENTITY") 'RESULT_GUARD' 'CHILD_EXIT_NONZERO_AND_STDERR'
Test-ResultFixture 'conflicting markers not accepted' 1 '' ("ISSUER_CHILD_FAILED:IDENTITY`nISSUER_CHILD_FAILED:RESULT") 'RESULT_GUARD' 'CHILD_EXIT_NONZERO_AND_STDERR'
Test-ResultFixture 'case mismatch not accepted' 1 '' 'issuer_child_failed:identity' 'RESULT_GUARD' 'CHILD_EXIT_NONZERO_AND_STDERR'
Test-ResultFixture 'staged marker exit zero still rejected' 0 $valid 'ISSUER_CHILD_FAILED:PRIVILEGES' 'RESULT_GUARD' 'CHILD_STDERR_NONBLANK'

Test-ResultFixture 'malformed JSON redacted' 0 ('{' + $secret) '' 'RESULT_JSON' 'RESULT_JSON_INVALID'
Test-ResultFixture 'missing JSON' 0 '' '' 'RESULT_JSON' 'RESULT_JSON_INVALID'
Test-ResultFixture 'non-object JSON' 0 'null' '' 'RESULT_JSON' 'RESULT_JSON_INVALID'
Test-ResultFixture 'SID mismatch' 0 ($valid.Replace($sid,'S-1-5-21-111-222-333-1002')) '' 'RESULT_IDENTITY' 'RESULT_IDENTITY_INVALID'
Test-ResultFixture 'administrator mismatch' 0 ($valid.Replace('"administrator":false','"administrator":true')) '' 'RESULT_IDENTITY' 'RESULT_IDENTITY_INVALID'
Test-ResultFixture 'invalid privilege type' 0 ($valid.Replace('"present":true','"present":"true"')) '' 'RESULT_PRIVILEGES' 'RESULT_PRIVILEGES_INVALID'

# Exercise the exact timeout/bound/completion guards with synthetic variables; no actual issuer process.
function Get-Guard {
    param([string]$Prefix)
    $found = @($ast.FindAll({param($n) $n -is [System.Management.Automation.Language.IfStatementAst] -and $n.Extent.Text.StartsWith($Prefix)},$true))
    if ($found.Count -ne 1) { throw 'Guard extraction not unique' }
    return [scriptblock]::Create($found[0].Extent.Text)
}
$waitGuard = Get-Guard 'if (!$process.WaitForExit(30000))'
$process = [pscustomobject]@{}
$process | Add-Member -MemberType ScriptMethod -Name WaitForExit -Value {param($Milliseconds) return $false}
$diagnostic = [ordered]@{category='STAGE_FAILURE'}
$failed = $false
try { & $waitGuard } catch { $failed = $true }
Assert-Check 'child wait timeout fails closed' ($failed -and $diagnostic.category -ceq 'CHILD_WAIT_TIMEOUT')
$boundGuard = Get-Guard 'if ($diagnostic.stdoutCharsRead -gt 8192'
$diagnostic = [ordered]@{category='STAGE_FAILURE';stdoutCharsRead=8193;stderrCharsRead=0}
$failed = $false
try { & $boundGuard } catch { $failed = $true }
Assert-Check 'output bound fails closed' ($failed -and $diagnostic.category -ceq 'OUTPUT_LIMIT_EXCEEDED')
$measurementGuard = Get-Guard 'if ($measurementFailed)'
$cleanupGuard = Get-Guard 'if ($cleanup.process -ne'
function Test-CompletionFixture {
    param([string]$Name,[bool]$measurementFailed,[string]$Profile,[bool]$ExpectedFailure)
    $cleanup = [ordered]@{process='EXIT_VERIFIED';account='ABSENCE_VERIFIED';profile=$Profile}
    $failed = $false
    try { & $measurementGuard; & $cleanupGuard } catch { $failed = $true }
    Assert-Check $Name ($failed -eq $ExpectedFailure)
}
Test-CompletionFixture 'clean success completion' $false 'ABSENCE_VERIFIED' $false
Test-CompletionFixture 'measurement failure despite cleanup' $true 'ABSENCE_VERIFIED' $true
Test-CompletionFixture 'cleanup failure despite measurement' $false 'FAILED' $true

# Execute only the pinned bootstrap with harmless synthetic payloads as the current user.
function Test-BootstrapFixture {
    param([string]$Name,[string]$Payload,[int]$ExpectedExit,[string]$ExpectedOut,[string]$ExpectedErr)
    $exe = Join-Path $PSHOME $(if ($IsWindows) {'pwsh.exe'} else {'pwsh'})
    $start = [Diagnostics.ProcessStartInfo]::new($exe)
    $start.UseShellExecute = $false
    $start.RedirectStandardInput = $true
    $start.StandardInputEncoding = [Text.UTF8Encoding]::new($false)
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    foreach ($arg in '-NoProfile','-NonInteractive','-EncodedCommand',$encodedBootstrap) { $start.ArgumentList.Add($arg) }
    $p = [Diagnostics.Process]::Start($start)
    if ($null -eq $p) { throw 'Synthetic process did not start' }
    try {
        $o = $p.StandardOutput.ReadToEndAsync()
        $e = $p.StandardError.ReadToEndAsync()
        $p.StandardInput.Write($Payload)
        $p.StandardInput.Close()
        if (!$p.WaitForExit(10000) -or ![Threading.Tasks.Task]::WaitAll([Threading.Tasks.Task[]]@($o,$e),5000)) { throw 'Synthetic fixture timed out' }
        Assert-Check $Name ($p.ExitCode -eq $ExpectedExit -and $o.Result.Trim() -ceq $ExpectedOut -and $e.Result.Trim() -ceq $ExpectedErr)
    } finally {
        if (!$p.HasExited) { $p.Kill($true); if (!$p.WaitForExit(5000)) { throw 'Synthetic fixture cleanup failed' } }
        $p.Dispose()
    }
}
function Encode-Fixture {param([string]$Text) return [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($Text))}
Test-BootstrapFixture 'bootstrap synthetic success' (Encode-Fixture "'fixture-ok'") 0 'fixture-ok' ''
Test-BootstrapFixture 'bootstrap invalid Base64' '!' 1 '' 'ISSUER_BOOTSTRAP_FAILED'
Test-BootstrapFixture 'bootstrap synthetic child throw redacted' (Encode-Fixture "throw 'SYNTHETIC_ONLY_SECRET_MARKER'") 1 '' 'ISSUER_CHILD_FAILED'

[ordered]@{result='PASS_SCOPED';scope='offline parser and synthetic diagnostic fixtures only';
    checks=$checks.Count;passed=@($checks.ToArray());workflowBlob=$blob;workflowSha256=$workflowHash;
    testSha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash;
    powershell=$PSVersionTable.PSVersion.ToString();commandLength=$commandLength;
    hostedExecution='NOT_EXECUTED';nativeExecution='NOT_EXECUTED'} | ConvertTo-Json -Depth 4
