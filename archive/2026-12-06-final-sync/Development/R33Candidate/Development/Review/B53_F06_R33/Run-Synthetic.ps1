#Requires -Version 7.6.10
param([Parameter(Mandatory)][ValidatePattern('^pr75-[a-z0-9-]{1,40}$')][string]$Run,
    [switch]$Worker,[switch]$Contender)
$ErrorActionPreference='Stop'
$root='E:\Code\Unity Hub\Code\CoupleJudge\Development\R33Evidence'
$evidence=Join-Path $root $Run
$files=@('GrantIssuer.cs','GrantChannel.cs','Manifest.cs','ObservedRun.cs','WindowsGrantSession.cs',
    'WindowsLaunchBoundary.cs','ProtectedStore.cs','Release.cs','WindowsLauncher.cs','SyntheticTests.cs','ReviewCases.cs')
$names=@('valid grant and audit','foreign signer','signed field modification','owner scope and ID',
    'validity boundaries','source and governing file drift','registry binding','issuer principal',
    'observer authentication','child SID and PID','process generation','exact job membership',
    'observer lifetime','invalid capability','repeat redemption','restart approval replay',
    'concurrent redemption','audit fault burns grant','protected root substitution and rotation',
    'verified Git objects and complete source set','two-role Job policy','storage descriptor rejection',
    'authenticated report and replay binding','signed audit tamper rejection','cross-process exclusive grant and restart')
function Write-New([string]$Name,[string]$Text) {
    $path=Join-Path $evidence $Name
    $stream=[IO.FileStream]::new($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
    try { $stream.Write([Text.Encoding]::UTF8.GetBytes($Text)); $stream.Flush($true) } finally {$stream.Dispose()}
}
# Evidence storage only. Directory handles deny rename through process exit.
# No enumeration, account lookup, ACL operation or candidate native API.
Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.IO;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;
public static class R33EvidencePath {
    [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)]
    static extern SafeFileHandle CreateFileW(string p,uint a,uint s,IntPtr sa,int d,int f,IntPtr t);
    [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)]
    static extern bool CreateDirectoryW(string p,IntPtr sa);
    [DllImport("kernel32",SetLastError=true)]
    static extern bool GetFileInformationByHandleEx(SafeFileHandle f,int c,out Attr data,int size);
    [StructLayout(LayoutKind.Sequential)] struct Attr {public uint flags,tag;}
    public static SafeFileHandle Hold(string p) {
        var h=CreateFileW(p,128,3,IntPtr.Zero,3,0x02200000,IntPtr.Zero);
        try {
            if(h.IsInvalid || !GetFileInformationByHandleEx(h,9,out var a,8)) throw new Win32Exception();
            if((a.flags&0x410)!=0x10) throw new IOException("evidence directory alias");
            return h;
        } catch {h.Dispose();throw;}
    }
    public static void Create(string p) { if(!CreateDirectoryW(p,IntPtr.Zero)) throw new Win32Exception(); }
}
'@
$holds=[Collections.Generic.List[IDisposable]]::new()
try {
    $chain=[Collections.Generic.Stack[string]]::new()
    $part=[IO.DirectoryInfo]::new($root)
    while($null -ne $part){$chain.Push($part.FullName);$part=$part.Parent}
    foreach($p in $chain){$holds.Add([R33EvidencePath]::Hold($p))}
    if(-not ($Worker -or $Contender)){[R33EvidencePath]::Create($evidence)}
    $holds.Add([R33EvidencePath]::Hold($evidence))
    if(-not ($Worker -or $Contender)){
        $psi=[Diagnostics.ProcessStartInfo]::new([Environment]::ProcessPath)
        $psi.UseShellExecute=$false
        $psi.RedirectStandardOutput=$true
        $psi.RedirectStandardError=$true
        foreach($arg in @('-NoProfile','-NonInteractive','-File',$PSCommandPath,'-Run',$Run,'-Worker')){$psi.ArgumentList.Add($arg)}
        $process=[Diagnostics.Process]::Start($psi)
        $out=$process.StandardOutput.ReadToEndAsync()
        $err=$process.StandardError.ReadToEndAsync()
        $process.WaitForExit()
        Write-New 'stdout.txt' $out.Result
        Write-New 'stderr.txt' $err.Result
        Write-New 'exit.txt' ([string]$process.ExitCode)
        [Console]::Out.Write($out.Result);[Console]::Error.Write($err.Result)
        exit $process.ExitCode
    }
    $repo=(Get-Item -LiteralPath $PSScriptRoot).Parent.Parent.Parent.FullName
    $head=git -C $repo rev-parse HEAD
    if($LASTEXITCODE -ne 0){throw 'source HEAD unavailable'}
    $hashes=foreach($name in ($files+'Run-Synthetic.ps1')){
        $path=Join-Path $PSScriptRoot $name
        $blob=git -C $repo rev-parse "${head}:Development/Review/B53_F06_R33/$name"
        if($LASTEXITCODE -ne 0){throw 'missing committed source'}
        $actual=git -C $repo hash-object --no-filters -- $path
        if($LASTEXITCODE -ne 0 -or $actual -cne $blob){throw "source differs from HEAD: $name"}
        [ordered]@{file=$name;sha256=(Get-FileHash -LiteralPath $path).Hash;blob=$blob}
    }
    $compiled=$false
    $results=@()
    $failure=$null
    try {
        $paths=$files | ForEach-Object {Join-Path $PSScriptRoot $_}
        Add-Type -Path $paths -ErrorAction Stop
        if($Contender){exit ([B53.R33.SyntheticTests]::Contend($evidence))}
        $compiled=$true
        Write-Output 'Add-Type compiled all candidate and synthetic C# sources.'
        for ($i=1;$i -le $names.Count;$i++){
            $detail=$null
            try {
                if($i -le 18){[B53.R33.SyntheticTests]::Run($i,$evidence)}
                elseif($i -lt 25){[B53.R33.ReviewCases]::Run($i)}
                else {
                    [B53.R33.SyntheticTests]::PrepareContenders($evidence)
                    $start=[Diagnostics.ProcessStartInfo]::new([Environment]::ProcessPath)
                    $start.UseShellExecute=$false
                    foreach($a in @('-NoProfile','-NonInteractive','-File',$PSCommandPath,'-Run',$Run,'-Contender')){$start.ArgumentList.Add($a)}
                    $left=[Diagnostics.Process]::Start($start)
                    $right=[Diagnostics.Process]::Start($start)
                    $left.WaitForExit();$right.WaitForExit()
                    $later=[Diagnostics.Process]::Start($start);$later.WaitForExit()
                    $codes=@($left.ExitCode,$right.ExitCode) | Sort-Object
                    if(($codes -join ',') -ne '0,17' -or $later.ExitCode -ne 17){throw "contender outcomes $codes, restart $($later.ExitCode)"}
                    Write-Output "Contenders $($left.ExitCode), $($right.ExitCode). Fresh process $($later.ExitCode)."
                }
            }
            catch {$detail=$_.Exception.GetBaseException().Message}
            $status=if($null -eq $detail){'PASS'}else{'FAIL'}
            $results+=[ordered]@{id=$i;name=$names[$i-1];status=$status;detail=$detail}
            Write-Output "$i $($names[$i-1]) $status $detail"
        }
    } catch {$failure=$_.Exception.Message;[Console]::Error.WriteLine($failure)}
    $exitCode=[int](-not $compiled -or $results.Count -ne $names.Count -or @($results|Where-Object status -eq FAIL).Count -gt 0)
    $compile=[ordered]@{operation='Add-Type -Path (11 named C# sources) -ErrorAction Stop';success=$compiled;error=$failure}
    Write-New 'compile.json' ($compile|ConvertTo-Json)
    $report=[ordered]@{head=$head;sources=$hashes;compile=$compile;exit=$exitCode;results=$results;
        scope='Synthetic only. No candidate native calls, accounts, ACL changes, key deployment or runtime.';
        os=[Environment]::OSVersion.VersionString;arch=[Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture.ToString();
        pwsh=$PSVersionTable.PSVersion.ToString();dotnet=[Environment]::Version.ToString();git=(git --version)}
    Write-New 'results.json' ($report|ConvertTo-Json -Depth 8)
    exit $exitCode
} finally {foreach($h in $holds){$h.Dispose()}}
