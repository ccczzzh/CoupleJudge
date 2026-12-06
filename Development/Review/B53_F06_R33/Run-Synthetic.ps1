#Requires -Version 7.6.10
param([Parameter(Mandatory)][string]$Evidence)
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Evidence) { throw 'New evidence path required' }
$null = New-Item -ItemType Directory -Path $Evidence
$names = @('valid grant and audit','foreign signer','signed field modification','owner scope and ID',
    'validity boundaries','source and governing file drift','registry binding','issuer principal',
    'observer authentication','child SID and PID','process generation','exact job membership',
    'observer lifetime','invalid capability','repeat redemption','restart approval replay',
    'concurrent redemption','audit fault burns grant')
$paths = @('GrantIssuer.cs','GrantChannel.cs','Manifest.cs','ObservedRun.cs','WindowsGrantSession.cs','WindowsLaunchBoundary.cs','SyntheticTests.cs') |
    ForEach-Object { Join-Path $PSScriptRoot $_ }
$hashes = @($paths + $PSCommandPath | Get-FileHash | Select-Object @{n='file';e={Split-Path $_.Path -Leaf}},Hash)
$results = @()
$failure = $null
try {
    Add-Type -Path $paths
    for ($i=0; $i -lt $names.Count; $i++) {
        $status = 'PASS'
        $detail = $null
        try { [B53.R33.SyntheticTests]::Run($i+1, $Evidence) }
        catch { $status = 'FAIL'; $detail = $_.Exception.GetBaseException().Message }
        $results += [ordered]@{id=$i+1; name=$names[$i]; status=$status; detail=$detail}
    }
} catch { $failure = $_.Exception.Message }
$exitCode = [int]($null -ne $failure -or $results.Count -ne 18 -or @($results | Where-Object status -eq FAIL).Count -gt 0)
[ordered]@{scope='Reconstructed synthetic coverage; ephemeral keys, modeled peers and Job; no native calls';
    pwsh=$PSVersionTable.PSVersion.ToString(); dotnet=[Environment]::Version.ToString(); sources=$hashes;
    results=$results; failure=$failure; exit=$exitCode} | ConvertTo-Json -Depth 6 |
    Set-Content -LiteralPath (Join-Path $Evidence 'results.json') -Encoding utf8NoBOM
$results | ForEach-Object { Write-Output "$($_.id) $($_.name) $($_.status) $($_.detail)" }
if ($failure) { Write-Output $failure }
exit $exitCode

