$ErrorActionPreference = 'Stop'

$Pattern = 'mysql|maria|postgres|sqlserver|mssql|docker|redis|mongo|nginx|apache|iis|w3svc|btwn|couplejudge|vmcompute|vmmem|wsl'

$Services = @(
    Get-CimInstance Win32_Service -Filter "State='Running'" |
        Where-Object {
            $_.Name -match $Pattern -or
            $_.DisplayName -match $Pattern
        } |
        Select-Object Name, State
)

$Processes = @(Get-Process)

$RelevantProcesses = @(
    $Processes |
        Where-Object { $_.ProcessName -match $Pattern } |
        Select-Object -ExpandProperty ProcessName -Unique
)

$ProcessMap = @{}

foreach ($Proc in $Processes) {
    $ProcessMap[[string]$Proc.Id] = $Proc.ProcessName
}

$Listeners = @(
    Get-NetTCPConnection -State Listen |
        ForEach-Object {
            $Scope = if (
                $_.LocalAddress -eq '::1' -or
                $_.LocalAddress -like '127.*'
            ) { 'Loopback' } else { 'NonLoopback' }

            [pscustomobject]@{
                Process = $ProcessMap[[string]$_.OwningProcess]
                Port = $_.LocalPort
                Scope = $Scope
            }
        } |
        Sort-Object Process, Port, Scope -Unique
)

try {
    $Provider = [Security.Cryptography.CngProvider]::new(
        'Microsoft Software Key Storage Provider'
    )

    $MachineAuditKeyExists = [Security.Cryptography.CngKey]::Exists(
        'BTWN-R33-Audit-v1',
        $Provider,
        [Security.Cryptography.CngKeyOpenOptions]::MachineKey
    )
}
catch {
    $MachineAuditKeyExists = 'UNKNOWN'
}

[ordered]@{
    InventoryStatus = 'COLLECTED'
    HostIsolation = 'REVIEW_REQUIRED'
    RunningRelevantServices = $Services
    RunningRelevantProcesses = $RelevantProcesses
    TCPListeners = $Listeners
    MachineAuditKeyExists = $MachineAuditKeyExists
    IssuerCredentialStore = 'NOT_VERIFIED'
    IssuerUserAuditKey = 'NOT_VERIFIED'
    IssuerProcessPrivileges = 'NOT_VERIFIED'
    SystemResourceChanges = 0
    BusinessTestsExecuted = 0
} | ConvertTo-Json -Depth 6