#Requires -Version 7.6.10
param([Parameter(Mandatory)][string]$BuildDirectory,[Parameter(Mandatory)][string]$Evidence,
      [Parameter(Mandatory)][ValidatePattern('\A[0-9a-f]{40}\z')][string]$ExpectedHead)
$ErrorActionPreference='Stop'
$null=New-Item -ItemType Directory -Path $Evidence -ErrorAction Stop
$results=[Collections.Generic.List[object]]::new()
$real=[IO.File]::ReadAllBytes((Join-Path $BuildDirectory 'statement.json'))
$build=[Text.Encoding]::UTF8.GetString($real)|ConvertFrom-Json -AsHashtable
if($build.Candidate -cne $ExpectedHead){throw 'unexpected build evidence'}
$issuer=[Security.Cryptography.ECDsa]::Create([Security.Cryptography.ECCurve+NamedCurves]::nistP256)
$other=[Security.Cryptography.ECDsa]::Create([Security.Cryptography.ECCurve+NamedCurves]::nistP256)
$command=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'Installed-Command.ps1'))
$verifier=Join-Path $PSScriptRoot 'Verify-Launcher.ps1'
function Bytes($obj){return ,[Text.Encoding]::UTF8.GetBytes(($obj|ConvertTo-Json -Depth 8 -Compress))}
function Digest([byte[]]$raw){[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($raw))}
$good='[IO.File]::AppendAllText($env:R33_MARKER,"approved");exit 0'
$replacement='[IO.File]::AppendAllText($env:R33_MARKER,"replacement");exit 0'
$cases=[ordered]@{
    'generated-launcher'=''
    'admitted'=''
    'replaced-launcher'='launcher digest rejected'
    'foreign-builder'='builder signature rejected'
    'altered-signature'='builder signature rejected'
    'wrong-head'='unapproved build: Candidate'
    'wrong-tree'='unapproved build: Tree'
    'wrong-recipe'='unapproved build: Recipe'
    'wrong-toolchain'='unapproved build: Toolchain'
    'wrong-manifest'='unapproved manifest'
    'replaced-bootstrap'='external bootstrap digest rejected'
    'replace-after-verification'=''
}
try {
    foreach($case in $cases.Keys){
        $dir=Join-Path $Evidence $case
        foreach($name in @('R33Trust','R33Build','R33')){$null=New-Item -Type Directory (Join-Path $dir $name) -Force}
        $copy=Join-Path $dir 'R33Trust/Verify-Launcher.ps1'
        Copy-Item -LiteralPath $verifier -Destination $copy
        $launcher=Join-Path $dir 'R33Build/Start-VerifiedIssuer.ps1'
        [IO.File]::WriteAllText($launcher,$good)
        $b=[ordered]@{};foreach($key in $build.Keys){$b[$key]=$build[$key]}
        $b.Launcher=Digest ([IO.File]::ReadAllBytes($launcher))
        $raw=Bytes $b
        if($case -in @('generated-launcher','replaced-launcher')){
            Copy-Item -LiteralPath (Join-Path $BuildDirectory 'Start-VerifiedIssuer.ps1') -Destination $launcher -Force
            $raw=$real
        }
        $keyForSignature=if($case -eq 'foreign-builder'){$other}else{$issuer}
        $sig=$keyForSignature.SignData($raw,[Security.Cryptography.HashAlgorithmName]::SHA256)
        if($case -eq 'altered-signature'){$sig[0]=$sig[0] -bxor 1}
        $manifest=[ordered]@{Candidate=$build.Candidate;CandidateTree=$build.Tree;Images=$build.Images
            SourceHashes=@{'Development/Review/B53_F06_R33/Build-Roles.ps1'=$build.Recipe}
            Build=@{Statement=[Convert]::ToBase64String($raw);Signature=[Convert]::ToBase64String($sig)}}
        $rawManifest=Bytes $manifest
        [IO.File]::WriteAllBytes((Join-Path $dir 'R33/manifest.json'),$rawManifest)
        $anchor=@{Candidate=$build.Candidate;Tree=$build.Tree;Recipe=$build.Recipe;Toolchain=$build.Toolchain
            ManifestHash=(Digest $rawManifest);BuilderSpki=[Convert]::ToBase64String($issuer.ExportSubjectPublicKeyInfo())}
        switch($case){
            'wrong-head' {$anchor.Candidate='0'*40}
            'wrong-tree' {$anchor.Tree='0'*40}
            'wrong-recipe' {$anchor.Recipe='0'*64}
            'wrong-toolchain' {$anchor.Toolchain='0'*64}
            'wrong-manifest' {$anchor.ManifestHash='0'*64}
            'replaced-bootstrap' {[IO.File]::WriteAllText($copy,$replacement)}
            'replaced-launcher' {[IO.File]::WriteAllText($launcher,$replacement)}
        }
        [IO.File]::WriteAllBytes((Join-Path $dir 'R33Trust/approved.json'),(Bytes $anchor))
        $entry=$command.Replace("'C:\Program Files\BTWN'","'"+$dir.Replace("'","''")+"'")
        $marker=Join-Path $dir 'executed'
        $race=Join-Path $dir 'replacement-written'
        if($case -eq 'generated-launcher'){
            # Stop at the verified boundary for the real artifact. No native entry.
            $entry=$entry.Replace('& $approvedLauncher',@'
if($approvedLauncher.ToString() -cne [IO.File]::ReadAllText($env:R33_LAUNCHER)){throw 'different admitted script'}
exit 0
'@)
        }
        if($case -eq 'replace-after-verification'){
            # A test-only debugger action runs on the first read after the
            # verifier returns. The production command remains intact.
            $entry=@'
$null=Set-PSBreakpoint -Variable approvedLauncher -Mode Read -Action {
    if(![IO.File]::Exists($env:R33_RACE)){
        [IO.File]::WriteAllText($env:R33_LAUNCHER,$env:R33_REPLACEMENT)
        [IO.File]::WriteAllText($env:R33_RACE,'replaced')
    }
}
'@ + "`n"+$entry
        }
        $start=[Diagnostics.ProcessStartInfo]::new([Environment]::ProcessPath)
        $start.UseShellExecute=$false
        $start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
        $start.Environment['R33_MARKER']=$marker;$start.Environment['R33_LAUNCHER']=$launcher
        $start.Environment['R33_RACE']=$race;$start.Environment['R33_REPLACEMENT']=$replacement
        foreach($arg in @('-NoLogo','-NoProfile','-NonInteractive','-EncodedCommand',
            [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($entry)))){$start.ArgumentList.Add($arg)}
        $child=[Diagnostics.Process]::Start($start)
        try {
            $stdout=$child.StandardOutput.ReadToEndAsync();$stderr=$child.StandardError.ReadToEndAsync()
            if(!$child.WaitForExit(30000)){$child.Kill($true);throw 'fixture timeout'}
            $exitCode=$child.ExitCode
            [IO.File]::WriteAllText((Join-Path $dir 'stdout.txt'),$stdout.Result)
            [IO.File]::WriteAllText((Join-Path $dir 'stderr.txt'),$stderr.Result)
        } finally {$child.Dispose()}
        $trace=if([IO.File]::Exists($marker)){[IO.File]::ReadAllText($marker)}else{'ABSENT'}
        $expected=$cases[$case]
        if($expected){$ok=$exitCode -ne 0 -and $trace -ceq 'ABSENT' -and $stderr.Result.Contains($expected)}
        elseif($case -eq 'generated-launcher'){$ok=$exitCode -eq 0 -and $trace -ceq 'ABSENT'}
        else {$ok=$exitCode -eq 0 -and $trace -ceq 'approved'}
        if($case -eq 'replace-after-verification'){
            $ok=$ok -and [IO.File]::Exists($race) -and [IO.File]::ReadAllText($launcher) -ceq $replacement
        }
        $status=if($ok){'PASS'}else{'FAIL'}
        $results.Add([ordered]@{case=$case;status=$status;exit=$exitCode;executionMarker=$trace;expectedRejection=$expected;
            replacementObserved=[IO.File]::Exists($race)})
        Write-Output "$case $status (exit $exitCode, marker $trace)"
    }
} finally {
    $issuer.Dispose();$other.Dispose()
    [IO.File]::WriteAllBytes((Join-Path $Evidence 'results.json'),(Bytes ([ordered]@{head=$ExpectedHead;
        bootstrap=(Get-FileHash $verifier).Hash;host=[Environment]::ProcessPath;pwsh=$PSVersionTable.PSVersion.ToString();results=$results})))
}
if($results.Count -ne $cases.Count -or $results.status -contains 'FAIL'){exit 1}
