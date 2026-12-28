#Requires -Version 7.6.10
param([Parameter(Mandatory)][ValidatePattern('^pr75-[a-z0-9-]{1,40}$')][string]$Run,
    [Parameter(Mandatory)][ValidatePattern('\A[0-9a-f]{40}\z')][string]$ExpectedHead,
    [ValidatePattern('\A(?:[1-9][0-9]*)(?:,[1-9][0-9]*)*\z')][string]$Cases,
    [switch]$Worker,[switch]$Contender)
$ErrorActionPreference='Stop'
$root='E:\Code\Unity Hub\Code\CoupleJudge\Testing\Runs'
$evidence=Join-Path $root $Run
$files=@('GrantIssuer.cs','GrantChannel.cs','Manifest.cs','ObservedRun.cs','WindowsGrantSession.cs',
    'WindowsLaunchBoundary.cs','ProtectedStore.cs','Release.cs','WindowsLauncher.cs','SyntheticTests.cs','ReviewCases.cs','ReviewedRoles.cs')
$names=@('valid grant and audit','foreign signer','signed field modification','owner scope and ID',
    'validity boundaries','source and governing file drift','registry binding','issuer principal',
    'observer authentication','child SID and PID','process generation','exact job membership',
    'observer lifetime','invalid capability','repeat redemption','restart approval replay',
    'concurrent redemption','audit fault burns grant','protected root substitution and rotation',
    'verified Git objects and complete source set','two-role Job policy','storage descriptor rejection',
    'authenticated report and replay binding','signed audit tamper rejection','cross-process exclusive grant and restart','independent build statement and substituted images',
    'reviewed observer input and archived evidence checks','signed native-only dispatch, observation and replay',
    'compile changed roles and verify signed build and image bindings')
function Test-ObserverEvidence {
    $tokens=$null;$errors=$null
    $ast=[Management.Automation.Language.Parser]::ParseFile((Join-Path $PSScriptRoot 'Observe.ps1'),[ref]$tokens,[ref]$errors)
    if($errors.Count){throw 'adapter syntax'}
    $def=$ast.Find({param($a) $a -is [Management.Automation.Language.FunctionDefinitionAst] -and $a.Name -ceq 'Read-ObserverBundle'},$true)
    . ([scriptblock]::Create($def.Extent.Text))
    $binding=[ordered]@{Approval='a';Instance='b';Manifest='c'}
    $data=@{Binding=$binding;Files=@{'controller.stdout'='YWJj'};Record=@{}}
    $req=@{Binding=$binding;Exit=0;Evidence=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes(($data|ConvertTo-Json -Depth 8)))}
    $null=Read-ObserverBundle $req @('controller.stdout')
    foreach($change in @('exit','instance','file','report')){
        $bad=$req.Clone();$name='controller.stdout'
        switch($change){
            'exit' {$bad.Exit=1}
            instance {$bad.Binding=@{Instance='old'}}
            file {$name='missing.stderr'}
            report {$bad.Evidence=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes('{"status":"PASS"}'))}
        }
        $caught=$false
        try {$null=Read-ObserverBundle $bad @($name)}catch {$caught=$true}
        if(!$caught){throw "observer accepted $change"}
    }
    # Exercise the archived stream verifier against a synthetic observation.
    $archive='736bf0e596d92483593cd79ee99f501eb634c319:Development/Review/B53_INTEGRATION_RESUME_R3_2_20261205/CJ_B53_INTEGRATION_RESUME_R3_2_OBSERVER.ps1'
    $project=(Get-Item $root).Parent.Parent.FullName
    $lines=git -C $project cat-file blob $archive
    if($LASTEXITCODE){throw 'archive unavailable'}
    $text=($lines -join "`n")+"`n"
    if([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($text))) -cne '0D038ED4D891BA74EBBFE339E4064E505A0FAE2054B2A857F0A04E08B878CA36'){throw 'archived validator identity'}
    $source=$text
    $def=$ast.Find({param($a) $a -is [Management.Automation.Language.FunctionDefinitionAst] -and $a.Name -ceq 'Section'},$true)
    . ([scriptblock]::Create($def.Extent.Text))
    foreach($bounds in @(
        @('$ObserverSourceSha256=','$outerRun=$null;'),
        @('$envCopy=[Collections.Generic.Dictionary','    $controllerReport=Join-Path'),
        @('    Assert-CallEvidence $outerRecord','    Lock-Directory $controllerRun'),
        @('    $controllerReport=Join-Path','    foreach($pair in @(@($controller,$SourceHash)'),
        @('    $report=[ordered]@{status=','    $reportHash=Publish-Report')
    )){$null=Section $bounds[0] $bounds[1]}
    $archiveAst=[Management.Automation.Language.Parser]::ParseInput($text,[ref]$tokens,[ref]$errors)
    $fn=$archiveAst.Find({param($a) $a -is [Management.Automation.Language.FunctionDefinitionAst] -and $a.Name -ceq 'Assert-ExactArgv'},$true)
    . ([scriptblock]::Create($fn.Extent.Text))
    Assert-ExactArgv @('git','status') @('git','status')
    $caught=$false
    try {Assert-ExactArgv @('git','other') @('git','status')}catch {$caught=$true}
    if(!$caught){throw 'archived observer accepted changed command'}
    $fn=$archiveAst.Find({param($a) $a -is [Management.Automation.Language.FunctionDefinitionAst] -and $a.Name -ceq 'Assert-CallEvidence'},$true)
    . ([scriptblock]::Create($fn.Extent.Text))
    # Substitute only the file-handle provider for this synthetic observation.
    # Exercise the archived verifier on real bytes and its actual digest check.
    Add-Type 'public static class B53R31Native { public static string Sha256(System.IO.Stream s) {s.Position=0;return System.Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(s)).ToLowerInvariant();} }'
    $memory=[IO.MemoryStream]::new([byte[]](1,2,3))
    function Lock-File($path){return ,$memory}
    try {
        $record=@{started=$true;tree_empty=$true;exit_code=0;timed_out=$false;primary_failure=$null;cleanup_failure=$null;evidence_failure=$null}
        foreach($stream in @('stdout','stderr')){
            $record[$stream]=@{file="fixture.$stream";bytes=3;sha256=[B53R31Native]::Sha256($memory)}
        }
        Assert-CallEvidence $record $evidence 'fixture'
        $memory.Position=0;$memory.WriteByte(99)
        $caught=$false
        try {Assert-CallEvidence $record $evidence 'fixture'}catch {$caught=$_.Exception.Message -eq 'STREAM_EVIDENCE_MISMATCH'}
        if(!$caught){throw 'archived observer accepted substituted stream'}
    } finally {$memory.Dispose()}
}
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
    if(-not ($Worker -or $Contender)){[R33EvidencePath]::Create($evidence);$created=$true}
    $holds.Add([R33EvidencePath]::Hold($evidence))
    $lease=Join-Path $evidence 'active-run'
    if($Worker -or $Contender){
        # DeleteOnClose makes the lease absent in completed runs. Opening read
        # only with shared access requires the live parent's original handle.
        $holds.Add([IO.File]::Open($lease,'Open','Read',([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete)))
    } else {
        $holds.Add([IO.FileStream]::new($lease,'CreateNew','ReadWrite',([IO.FileShare]::Read -bor [IO.FileShare]::Delete),1,[IO.FileOptions]::DeleteOnClose))
    }
    $repo=(Get-Item -LiteralPath $PSScriptRoot).Parent.Parent.Parent.FullName
    $head=git -c "safe.directory=$($repo.Replace('\','/'))" -C $repo rev-parse --verify HEAD
    if($LASTEXITCODE -ne 0){throw 'source HEAD unavailable'}
    if($head -cne $ExpectedHead){throw 'source HEAD differs from external approval'}
    $hashes=foreach($name in ($files+@('Run-Synthetic.ps1','Build-Roles.ps1','RoleMain.cs','Observe.ps1','global.json','Roles.csproj'))){
        $path=Join-Path $PSScriptRoot $name
        $holds.Add([IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read))
        $blob=git -c "safe.directory=$($repo.Replace('\','/'))" -C $repo rev-parse "${head}:Development/Review/B53_F06_R33/$name"
        if($LASTEXITCODE -ne 0){throw 'missing committed source'}
        $actual=git -c "safe.directory=$($repo.Replace('\','/'))" -C $repo hash-object --no-filters -- $path
        if($LASTEXITCODE -ne 0 -or $actual -cne $blob){throw "source differs from HEAD: $name"}
        [ordered]@{file=$name;sha256=(Get-FileHash -LiteralPath $path).Hash;blob=$blob}
    }
    $selected=if($Cases){@($Cases.Split(',') | ForEach-Object {[int]$_})}else{1..$names.Count}
    if(@($selected | Where-Object {$_ -gt $names.Count}).Count){throw 'unknown case'}
    if(-not ($Worker -or $Contender)){
        $psi=[Diagnostics.ProcessStartInfo]::new([Environment]::ProcessPath)
        $psi.UseShellExecute=$false
        $psi.RedirectStandardOutput=$true
        $psi.RedirectStandardError=$true
        foreach($arg in @('-NoProfile','-NonInteractive','-File',$PSCommandPath,'-Run',$Run,'-ExpectedHead',$ExpectedHead,'-Cases',($selected -join ','),'-Worker')){$psi.ArgumentList.Add($arg)}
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
    $compiled=$false
    $results=@()
    $failure=$null
    try {
        $paths=$files | ForEach-Object {Join-Path $PSScriptRoot $_}
        Add-Type -Path $paths -ErrorAction Stop
        if($Contender){exit ([B53.R33.SyntheticTests]::Contend($evidence))}
        $compiled=$true
        Write-Output 'Add-Type compiled all candidate and synthetic C# sources.'
        foreach ($i in $selected){
            $detail=$null
            try {
                if($i -le 18){[B53.R33.SyntheticTests]::Run($i,$evidence)}
                elseif($i -lt 25){[B53.R33.ReviewCases]::Run($i)}
                elseif($i -eq 25) {
                    [B53.R33.SyntheticTests]::PrepareContenders($evidence)
                    $start=[Diagnostics.ProcessStartInfo]::new([Environment]::ProcessPath)
                    $start.UseShellExecute=$false
                    foreach($a in @('-NoProfile','-NonInteractive','-File',$PSCommandPath,'-Run',$Run,'-ExpectedHead',$ExpectedHead,'-Cases','25','-Contender')){$start.ArgumentList.Add($a)}
                    $left=[Diagnostics.Process]::Start($start)
                    $right=[Diagnostics.Process]::Start($start)
                    $left.WaitForExit();$right.WaitForExit()
                    $later=[Diagnostics.Process]::Start($start);$later.WaitForExit()
                    $codes=@($left.ExitCode,$right.ExitCode) | Sort-Object
                    if(($codes -join ',') -ne '0,17' -or $later.ExitCode -ne 17){throw "contender outcomes $codes, restart $($later.ExitCode)"}
                    Write-Output "Contenders $($left.ExitCode), $($right.ExitCode). Fresh process $($later.ExitCode)."
                } elseif($i -in @(26,29)) {
                    $buildNames=if($i -eq 26){@('build-a','build-b')}else{@('build-a')}
                    foreach($build in $buildNames){
                        $dest=Join-Path $evidence $build
                        & ([Environment]::ProcessPath) -NoProfile -NonInteractive -File (Join-Path $PSScriptRoot 'Build-Roles.ps1') -ExpectedHead $ExpectedHead -Output $dest
                        if($LASTEXITCODE){throw "build failed in $build"}
                        [B53.R33.ReviewCases]::VerifyBuiltRoles($dest,$ExpectedHead)
                    }
                    if($i -eq 26 -and ((Get-FileHash (Join-Path $evidence 'build-a/statement.json')).Hash -cne
                        (Get-FileHash (Join-Path $evidence 'build-b/statement.json')).Hash)){throw 'independent build outputs differ'}
                } elseif($i -eq 27) {
                    Test-ObserverEvidence
                } else {
                    [B53.R33.SyntheticTests]::Run($i,$evidence)
                }
            }
            catch {$detail=$_.Exception.GetBaseException().Message}
            $status=if($null -eq $detail){'PASS'}else{'FAIL'}
            $results+=[ordered]@{id=$i;name=$names[$i-1];status=$status;detail=$detail}
            Write-Output "$i $($names[$i-1]) $status $detail"
        }
    } catch {$failure=$_.Exception.Message;[Console]::Error.WriteLine($failure)}
    $exitCode=[int](-not $compiled -or $results.Count -ne @($selected).Count -or @($results|Where-Object status -eq FAIL).Count -gt 0)
    $compile=[ordered]@{operation='Add-Type -Path (12 named C# sources) -ErrorAction Stop';success=$compiled;error=$failure}
    Write-New 'compile.json' ($compile|ConvertTo-Json)
    $report=[ordered]@{expectedHead=$ExpectedHead;head=$head;sources=$hashes;compile=$compile;exit=$exitCode;results=$results;
        scope='Synthetic only. No candidate native calls, accounts, ACL changes, key deployment or runtime.';
        os=[Environment]::OSVersion.VersionString;arch=[Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture.ToString();
        pwsh=$PSVersionTable.PSVersion.ToString();dotnet=[Environment]::Version.ToString();git=(git --version)}
    Write-New 'results.json' ($report|ConvertTo-Json -Depth 8)
    exit $exitCode
} catch {
    if($created){Write-New 'failure.txt' $_.Exception.Message;Write-New 'failure-exit.txt' '1'}
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
} finally {foreach($h in $holds){$h.Dispose()}}
