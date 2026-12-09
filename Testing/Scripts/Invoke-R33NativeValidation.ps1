#Requires -Version 7.6.10
[CmdletBinding(DefaultParameterSetName='Execute')]
param(
    [Parameter(Mandatory)][string]$CandidateRoot,
    [Parameter(Mandatory,ParameterSetName='Prepare')][string]$BuildOutput,
    [Parameter(Mandatory,ParameterSetName='Execute')][switch]$Execute
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$candidate = '3402b8bdf365e2fcfb18b7312d307a09b1279229'
$governance = '807d6df69375632bccd2276227f101aa5903aeff'
$scope = 'B53/F06/R33/native-only'
$root = 'C:\Program Files\BTWN\R33'
$utf8 = [Text.UTF8Encoding]::new($false,$true)

function Digest([byte[]]$Bytes) {
    [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($Bytes))
}

# On the isolated Windows runner, use an exact-byte checkout (core.autocrlf=false).
# BuildOutput is only needed when preparing fresh signed deployment inputs.
# Execute runs in the already provisioned dedicated issuer session. No user,
# key, credential, ACL, token privilege or billing setting is configured here.
if (!$IsWindows -or $env:RUNNER_ENVIRONMENT -cne 'github-hosted' -or $env:RUNNER_OS -cne 'Windows') {
    throw 'Requires the isolated GitHub-hosted Windows job.'
}
$dotnet = 'C:\Program Files\dotnet\dotnet.exe'
$runtimes = & $dotnet --list-runtimes
if ($LASTEXITCODE -ne 0 -or !($runtimes -cmatch '^Microsoft\.NETCore\.App 10\.0\.12 \[C:\\Program Files\\dotnet\\shared\\Microsoft\.NETCore\.App\]$')) {
    throw 'Pinned x64 .NET runtime 10.0.12 unavailable.'
}
$head = git --no-replace-objects -C $CandidateRoot rev-parse --verify HEAD
if ($LASTEXITCODE -ne 0 -or $head -cne $candidate) { throw 'Candidate HEAD mismatch.' }
if ($PSCmdlet.ParameterSetName -eq 'Prepare') {
    $recipe = Join-Path $CandidateRoot 'Development/Review/B53_F06_R33/Build-Roles.ps1'
    if ((Get-FileHash -LiteralPath $recipe).Hash -cne '3F082BF7F8C2B668F68EE19FB9E191E72CF5299C5743930FB4AF650861D3F2D3') {
        throw 'Build recipe mismatch.'
    }
    & $recipe -ExpectedHead $candidate -Output $BuildOutput
    return
}
if (!$Execute) { throw 'Explicit execution required.' }
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Issuer must be non-administrative.' }
$rights = & 'C:\Windows\System32\whoami.exe' /priv /fo csv /nh
if ($LASTEXITCODE -ne 0) { throw 'Cannot read actual issuer token.' }
foreach ($right in 'SeAssignPrimaryTokenPrivilege','SeIncreaseQuotaPrivilege') {
    if (!($rights -match ('^"' + $right + '",'))) { throw "Required issuer token privilege absent: $right" }
}

# Keep these exact inputs locked through the independent bootstrap and receipt readback.
$locks = [Collections.Generic.List[IO.FileStream]]::new()
function Read-LockedJson([string]$Name) {
    $file = [IO.File]::Open((Join-Path $root $Name),'Open','Read','Read')
    $locks.Add($file)
    if ($file.Length -gt 4194304) { throw 'Protected input exceeds size limit.' }
    [Text.Json.JsonDocument]::Parse($file).RootElement.Clone()
}
try {
    $policy = Read-LockedJson 'policy.json'
    $manifest = Read-LockedJson 'manifest.json'
    $approval = (Read-LockedJson 'approval.json').GetProperty('Approval')
    if ($policy.GetProperty('Issuer').GetString() -cne $identity.User.Value -or
        $manifest.GetProperty('Candidate').GetString() -cne $candidate -or
        $manifest.GetProperty('Governance').GetString() -cne $governance -or
        $manifest.GetProperty('Scope').GetString() -cne $scope -or
        $approval.GetProperty('Scope').GetString() -cne $scope) { throw 'Native-only issuer or signed input pins mismatch.' }
    $id = $approval.GetProperty('Id').GetGuid().ToString('N')
    $receipt = Join-Path $root "ledger/$id.verified"
    if ([IO.File]::Exists($receipt)) { throw 'Approval already verified.' }
    $command = [IO.File]::ReadAllBytes((Join-Path $CandidateRoot 'Development/Review/B53_F06_R33_Bootstrap/Installed-Command.ps1'))
    if ((Digest $command) -cne '969A6E47510471849C914F97CE70598872ECD138D7958A1B1AE8CAAC2B1C0D1F') { throw 'Bootstrap command mismatch.' }
    $start = [Diagnostics.ProcessStartInfo]::new('C:\Program Files\PowerShell\7\pwsh.exe')
    $start.UseShellExecute = $false
    $start.WorkingDirectory = $root
    $start.Environment.Clear()
    $start.Environment['SystemRoot'] = 'C:\Windows'
    $start.Environment['WINDIR'] = 'C:\Windows'
    foreach ($arg in '-NoProfile','-NonInteractive','-EncodedCommand',([Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($utf8.GetString($command))))) {
        $start.ArgumentList.Add($arg)
    }
    $child = [Diagnostics.Process]::Start($start)
    try { $child.WaitForExit(); if ($child.ExitCode -ne 0) { throw "Bootstrap/issuer exit $($child.ExitCode)." } }
    finally { $child.Dispose() }

    # GrantIssuer.Complete stores a signed JSON byte[] containing the verified record.
    $seal = Read-LockedJson "ledger/$id.verified"
    $content = $seal.GetProperty('Content').GetBytesFromBase64()
    $key = [Security.Cryptography.CngKey]::Open('BTWN-R33-Audit-v1',[Security.Cryptography.CngProvider]::MicrosoftSoftwareKeyStorageProvider)
    try {
        $audit = [Security.Cryptography.ECDsaCng]::new($key)
        try {
            if ((Digest ($audit.ExportSubjectPublicKeyInfo())) -cne $policy.GetProperty('AuditKeyId').GetString() -or
                !$audit.VerifyData($content,$seal.GetProperty('Signature').GetBytesFromBase64(),[Security.Cryptography.HashAlgorithmName]::SHA256)) {
                throw 'Native completion signature mismatch.'
            }
        } finally { $audit.Dispose() }
    } finally { $key.Dispose() }
    $record = $utf8.GetString([Convert]::FromBase64String(($utf8.GetString($content) | ConvertFrom-Json))) -split "`n"
    if ($record.Count -ne 15 -or $record[0] -cne $scope -or $record[1] -cne $policy.GetProperty('ManifestHash').GetString() -or
        $record[2] -cne 'verified' -or $record[3] -cne $id -or $record[13] -cnotmatch '^[0-9A-F]{64}$' -or
        $record[14] -cnotmatch '^[0-9a-f]{32}$') { throw 'Invalid native completion binding.' }
    [ordered]@{candidate=$candidate;governance=$governance;scope=$scope;issuerExit=0;reportSha256=$record[13];receiptSha256=(Get-FileHash -LiteralPath $receipt).Hash} | ConvertTo-Json -Compress
} finally {
    foreach ($file in $locks) { $file.Dispose() }
    $identity.Dispose()
}
