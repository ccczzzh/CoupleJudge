param([Parameter(Mandatory)][string]$ProjectRoot)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $ProjectRoot
$admin = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if ($admin) { throw 'Requires non-elevated execution' }
$result = [ordered]@{utc=(Get-Date -AsUTC -Format o); elevated=$admin; candidate='3402b8bdf365e2fcfb18b7312d307a09b1279229'; governed='807d6df69375632bccd2276227f101aa5903aeff'; powershell=$PSVersionTable.PSVersion.ToString(); hostSha256=(Get-FileHash (Get-Process -Id $PID).Path).Hash; scriptSha256=(Get-FileHash $PSCommandPath).Hash}
$pattern = 'VMware|VirtualBox|QEMU|^Parallels|Virtual Machine Manager|^Xen'
$result.installRecords = @(foreach ($base in 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall','HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall','HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall') {
    try {
        $matchesFound = @(if(Test-Path -LiteralPath $base){foreach($item in Get-ChildItem -LiteralPath $base){$name=$item.GetValue('DisplayName'); if ($name -match $pattern) { [ordered]@{name=$name;version=$item.GetValue('DisplayVersion')} }}})
        [ordered]@{key=$base; result='READ'; matches=$matchesFound}
    } catch { [ordered]@{key=$base;result='UNKNOWN';error=$_.Exception.GetType().Name} }
})
$result.standardExecutables = @(foreach($file in 'VMware\VMware Workstation\vmware.exe','VMware\VMware Workstation\vmrun.exe','VMware\VMware Player\vmplayer.exe','Oracle\VirtualBox\VBoxManage.exe','qemu\qemu-system-x86_64.exe'){
    foreach ($root in @($env:ProgramFiles, [Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) | Select-Object -Unique) {
        try {[ordered]@{file=(Join-Path $root $file);present=(Test-Path -LiteralPath (Join-Path $root $file) -PathType Leaf -ErrorAction Stop)}}catch{[ordered]@{file=$file;state='UNKNOWN'}}
    }
})
$result.pathCommands=@(Get-Command -CommandType Application -Name vmware.exe,vmplayer.exe,vmrun.exe,VBoxManage.exe,qemu-system-x86_64.exe -ErrorAction SilentlyContinue | Select-Object Name,Version)
$result.providerServices=@(foreach($name in 'VMAuthdService','VMwareHostd','VBoxSDS','VBoxSup','vmms'){
    try {$k="HKLM:\SYSTEM\CurrentControlSet\Services\$name";[ordered]@{name=$name;registered=(Test-Path -LiteralPath $k -ErrorAction Stop)}}catch{[ordered]@{name=$name;state='UNKNOWN'}}
})
$result.edition=Get-ItemPropertyValue 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' EditionID
try {$result.hypervisorPresent=(Get-CimInstance Win32_ComputerSystem -Property HypervisorPresent -ErrorAction Stop).HypervisorPresent}catch{$result.hypervisorPresent='UNKNOWN ('+$_.Exception.GetType().Name+')'}
$result.vmConfigRegistries=@(foreach ($entry in @(
    @{name='VMware Workstation user';path=(Join-Path $env:APPDATA 'VMware\inventory.vmls')},
    @{name='VMware shared inventory';path=(Join-Path $env:ProgramData 'VMware\hostd\vmInventory.xml')},
    @{name='VirtualBox user';path=(Join-Path ([Environment]::GetFolderPath('UserProfile')) '.VirtualBox\VirtualBox.xml')}
)){
    try {
        $path=$entry.path
        if($entry.name -eq 'VirtualBox user' -and $env:VBOX_USER_HOME){$path=Join-Path $env:VBOX_USER_HOME 'VirtualBox.xml'}
        if($path -notmatch '^[A-Za-z]:\\' -or ([IO.DriveInfo]::new([IO.Path]::GetPathRoot($path))).DriveType -ne 'Fixed'){throw 'Nonlocal or unknown path'}
        $node=[IO.FileInfo]::new($path)
        while($node){if($node.Exists -and ($node.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Redirected inventory'}; $node=if($node -is [IO.FileInfo]){$node.Directory}else{$node.Parent}}
        if(!(Test-Path -LiteralPath $path -ErrorAction Stop)){[ordered]@{name=$entry.name;state='NOT_FOUND_IN_CURRENT_CONTEXT'};continue}
        if((Get-Item -LiteralPath $path).Length -gt 8MB){throw 'Unbounded inventory'}
        $data=[IO.File]::ReadAllText($path)
        $count=if($entry.name -like 'VirtualBox*'){[regex]::Matches($data,'<MachineEntry\b').Count}elseif($entry.name -like '*shared*'){[regex]::Matches($data,'<vmxCfgPath\b').Count}else{[regex]::Matches($data,'(?im)^\s*vmlist\d+\.config\s*=').Count}
        [ordered]@{name=$entry.name;state='READ';registeredEntries=$count}
    } catch {[ordered]@{name=$entry.name;state='UNKNOWN';error=$_.Exception.GetType().Name}}
})
$result | ConvertTo-Json -Depth 7
