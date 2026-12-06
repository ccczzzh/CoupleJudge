# Candidate v0.1. Parameterized read-only diagnostic, not independently executed.
[CmdletBinding()]
param(
    [ValidateRange(1,65535)][int]$Port = 8000,
    [string]$TargetHost = '127.0.0.1',
    [string]$HealthUri
)
$ErrorActionPreference = 'Stop'
Write-Host '===== LOCAL SERVICE CHECK ====='
Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object { $_.IPAddress -ne '127.0.0.1' -and $_.IPAddress -notlike '169.254.*' } |
    Select-Object InterfaceAlias,IPAddress | Format-Table -AutoSize
Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
    Select-Object LocalAddress,LocalPort,OwningProcess | Format-Table -AutoSize
$hosts = @('127.0.0.1',$TargetHost) | Select-Object -Unique
foreach ($h in $hosts) {
    $ok = Test-NetConnection -ComputerName $h -Port $Port -InformationLevel Quiet
    Write-Host ("TCP {0}:{1} = {2}" -f $h,$Port,$ok)
}
if ($HealthUri) {
    $uri = [uri]$HealthUri
    if (-not $uri.IsAbsoluteUri -or $uri.Scheme -notin @('http','https') -or $uri.UserInfo -or $uri.Query -or $uri.Fragment) {
        throw 'Provide an absolute HTTP(S) health URL without credentials or query/fragment.'
    }
    try {
        $res = Invoke-WebRequest -Uri $uri -UseBasicParsing -TimeoutSec 10 -MaximumRedirection 0
        Write-Host ("HTTP status = {0}" -f [int]$res.StatusCode)
    } catch {
        Write-Warning 'Health request failed; inspect locally without publishing sensitive details.'
    }
}
Write-Host '===== CHECK FINISHED (not a release gate) ====='
