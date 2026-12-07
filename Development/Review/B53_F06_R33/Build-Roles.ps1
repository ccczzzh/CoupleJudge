#Requires -Version 7.6.10
param([Parameter(Mandatory)][ValidatePattern('\A[0-9a-f]{40}\z')][string]$ExpectedHead,
      [Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$repo=(Get-Item $PSScriptRoot).Parent.Parent.Parent.FullName
$git=@('--no-replace-objects','-c',"safe.directory=$($repo.Replace('\','/'))",'-C',$repo)
$folder='Development/Review/B53_F06_R33'
$head=git @git rev-parse --verify HEAD
if($LASTEXITCODE -or $head -cne $ExpectedHead){throw 'unapproved build HEAD'}
$tree=git @git rev-parse "${ExpectedHead}^{tree}"
if($LASTEXITCODE){throw 'missing source tree'}
$dest=[IO.Path]::GetFullPath($Output)
# Create a fresh build directory. Never merge with earlier outputs.
$null=New-Item -ItemType Directory -Path $dest -ErrorAction Stop
$src=Join-Path $dest 'src'
$null=New-Item -ItemType Directory -Path $src
$inputs=@('Build-Roles.ps1','global.json','Roles.csproj','RoleMain.cs','ReviewedRoles.cs','Observe.ps1',
    'GrantIssuer.cs','GrantChannel.cs','ObservedRun.cs','ProtectedStore.cs','Release.cs',
    'WindowsGrantSession.cs','WindowsLaunchBoundary.cs','WindowsLauncher.cs')
$inputHashes=[ordered]@{}
foreach($name in $inputs){
    $path=Join-Path $src $name
    git @git cat-file blob "${ExpectedHead}:${folder}/$name" > $path
    if($LASTEXITCODE){throw "missing build input $name"}
    $inputHashes[$name]=(Get-FileHash -LiteralPath $path).Hash
}
if((Get-FileHash -LiteralPath $PSCommandPath).Hash -cne $inputHashes['Build-Roles.ps1']){throw 'unapproved build recipe'}
$dotnetRoot='C:\Program Files\dotnet'
$dotnet=Join-Path $dotnetRoot 'dotnet.exe'
$sdk='10.0.401'
$runtime='10.0.12'
$tools=[ordered]@{}
foreach($relative in @('dotnet.exe',"sdk/$sdk/Roslyn/bincore/csc.dll","sdk/$sdk/Roslyn/bincore/Microsoft.CodeAnalysis.CSharp.dll",
    "sdk/$sdk/Roslyn/bincore/Microsoft.CodeAnalysis.dll","sdk/$sdk/MSBuild.dll","sdk/$sdk/Microsoft.NET.HostModel.dll",
    "packs/Microsoft.NETCore.App.Host.win-x64/$runtime/runtimes/win-x64/native/apphost.exe")){
    $tools[$relative]=(Get-FileHash -LiteralPath (Join-Path $dotnetRoot $relative)).Hash
}
$toolBytes=[Text.Encoding]::UTF8.GetBytes(($tools|ConvertTo-Json -Compress))
[IO.File]::WriteAllBytes((Join-Path $dest 'toolchain.json'),$toolBytes)
$inputHashes|ConvertTo-Json|Set-Content (Join-Path $dest 'inputs.json')
$images=[ordered]@{}
# Emit a standalone verifier for provisioning outside the measured package.
# Its trust comes from the externally pinned builder output, before issuer.exe
# can execute. Embed the already exported sources so Add-Type never reopens
# mutable source paths at launch.
$usingLines=[Collections.Generic.SortedSet[string]]::new([StringComparer]::Ordinal)
$bodies=foreach($name in $inputs){
    if(!$name.EndsWith('.cs') -or $name -eq 'RoleMain.cs'){continue}
    $body=foreach($line in [IO.File]::ReadAllLines((Join-Path $src $name))){
        if($line -cmatch '^using [\w.]+;$'){$null=$usingLines.Add($line)}
        elseif($line -cne 'namespace B53.R33;'){$line}
    }
    $body -join "`n"
}
$code=(@($usingLines)+@('namespace B53.R33;')+@($bodies)) -join "`n"
Add-Type -TypeDefinition $code -ErrorAction Stop
$encoded=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($code))
$launcher="#Requires -Version 7.6.10`n`$ErrorActionPreference='Stop'`nAdd-Type -TypeDefinition ([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('$encoded')))`nexit ([B53.R33.WindowsGrantSession]::StartVerifiedIssuer('$ExpectedHead').GetAwaiter().GetResult())`n"
$launcherPath=Join-Path $dest 'Start-VerifiedIssuer.ps1'
[IO.File]::WriteAllText($launcherPath,$launcher)
$env:DOTNET_NOLOGO='1'
$env:DOTNET_CLI_HOME=$dest
$env:DOTNET_CLI_TELEMETRY_OPTOUT='1'
$env:DOTNET_GENERATE_ASPNET_CERTIFICATE='false'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false'
$env:MSBuildEnableWorkloadResolver='false'
Push-Location $src
try {
    if((& $dotnet --version) -cne $sdk -or $LASTEXITCODE){throw 'SDK mismatch'}
    foreach($role in @('issuer','observer','controller')){
        $out=Join-Path $dest $role
        $argsList=@('publish','Roles.csproj','--disable-build-servers','-c','Release','-o',$out,
            "-p:Role=$role","-p:BaseIntermediateOutputPath=obj/$role/","-p:RestoreSources=$src",
            '-p:NuGetAudit=false','-p:ImportDirectoryBuildProps=false','-p:ImportDirectoryBuildTargets=false',
            '-p:UseSharedCompilation=false')
        & $dotnet @argsList
        if($LASTEXITCODE){throw "publish failed for $role"}
        $name="$role.exe"
        $outputs=@(Get-ChildItem -LiteralPath $out)
        if($outputs.Count -ne 1 -or $outputs[0].Name -cne $name){throw 'unexpected publish outputs'}
        $images[$name]=(Get-FileHash -LiteralPath $outputs[0].FullName).Hash
    }
} finally {Pop-Location}
# A trusted offline builder signs these exact statement bytes. The owner
# manifest carries that signature and pins a separately provisioned builder.
$statement=[ordered]@{Candidate=$ExpectedHead;Tree=$tree;Sdk=$sdk;Runtime=$runtime;Target='win-x64';
    Recipe=$inputHashes['Build-Roles.ps1'];Toolchain=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($toolBytes));
    Launcher=(Get-FileHash -LiteralPath $launcherPath).Hash;Images=$images}
[IO.File]::WriteAllText((Join-Path $dest 'statement.json'),($statement|ConvertTo-Json -Compress))
