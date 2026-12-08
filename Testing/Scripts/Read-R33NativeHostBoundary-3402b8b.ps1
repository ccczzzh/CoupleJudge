param([Parameter(Mandatory)][string]$ProjectRoot)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $ProjectRoot
$group = 'S-1-5-11'
$assets = foreach ($path in '.', '.git', 'Testing/Evidence', 'Testing/Runs/pr75-registry-df75ff50f3ec4c15/build-a') {
    $descriptor = Get-Acl -LiteralPath $path
    $rules = $descriptor.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])
    $active = @($rules | Where-Object { -not ($_.PropagationFlags -band [Security.AccessControl.PropagationFlags]::InheritOnly) })
    $modify = [int][Security.AccessControl.FileSystemRights]::Modify
    [ordered]@{
        path = $path
        authenticatedUsersAllowModify = @($active | Where-Object { $_.IdentityReference.Value -eq $group -and $_.AccessControlType -eq 'Allow' -and (([int]$_.FileSystemRights -band $modify) -eq $modify) }).Count
        applicableDenyAceCount = @($active | Where-Object AccessControlType -eq Deny).Count
    }
}
$accountNames = 'BTWN-R33-Issuer','BTWN-R33-Observer','BTWN-R33-Controller'
$accounts = foreach ($name in $accountNames) {
    try { $null = Get-LocalUser -Name $name -ErrorAction Stop; [ordered]@{name=$name;state='PRESENT'} }
    catch { $state = if ($_.FullyQualifiedErrorId -like 'UserNotFound,*') {'ABSENT'} else {'UNKNOWN'}; [ordered]@{name=$name;state=$state} }
}
$roots = foreach ($name in 'R33','R33Trust','R33Build') {
    $path = Join-Path 'C:\Program Files\BTWN' $name
    [ordered]@{name=$name;exists=(Test-Path -LiteralPath $path -ErrorAction Stop)}
}
$prior = Get-Content -LiteralPath 'Testing/Runs/CJ_R33_HOST_CHECK_02034540a1674a3da3487747319a5a55/stdout.json' -Raw | ConvertFrom-Json
[ordered]@{
    timestamp=(Get-Date -AsUTC -Format o)
    scope='B53/F06/R33/native-only, read-only preparation'
    candidate='3402b8bdf365e2fcfb18b7312d307a09b1279229'
    governance='807d6df69375632bccd2276227f101aa5903aeff'
    powershell=$PSVersionTable.PSVersion.ToString()
    hostExecutable=(Get-Process -Id $PID).Path
    hostExecutableSha256=(Get-FileHash -LiteralPath (Get-Process -Id $PID).Path).Hash
    elevated=([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator))
    sourceSha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash
    assets=$assets
    accounts=$accounts
    roots=$roots
    priorInventoryStatus=$prior.InventoryStatus
    priorHostIsolation=$prior.HostIsolation
    actualIssuerToken='NOT_MEASURED'
    nativeValidation='NOT_EXECUTED'
} | ConvertTo-Json -Depth 5
