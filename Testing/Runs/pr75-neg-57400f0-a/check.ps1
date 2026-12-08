param([Parameter(Mandatory)][string]$Head,[Parameter(Mandatory)][string]$Label)
$ErrorActionPreference='Stop'
$repo='E:\Code\Unity Hub\Code\CoupleJudge\Development\R33Candidate'
$root='E:\Code\Unity Hub\Code\CoupleJudge\Testing\Runs'
$source=Join-Path $repo 'Development/Review/B53_F06_R33'
$runner=Join-Path $source 'Run-Synthetic.ps1'
$pwsh='C:\Program Files\PowerShell\7\pwsh.exe'
$run="pr75-neg-$Label"
$dir=Join-Path $root $run
$null=New-Item -Type Directory -Path $dir
Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $dir 'check.ps1')
$g=@('-c',"safe.directory=$($repo.Replace('\','/'))",'-C',$repo)
if((git @g rev-parse HEAD) -cne $Head){throw 'unexpected candidate'}
git @g diff --full-index --binary 7f40f398ea216bc3dd3e8f3b181e1f9a3099bf32 $Head -- Development/Review/B53_F06_R33 > (Join-Path $dir 'increment.patch')
if($LASTEXITCODE){throw 'diff failed'}
$results=@()
function Denial($id,$scriptPath,$arguments,$message){
    $out=Join-Path $dir "$id.stdout";$err=Join-Path $dir "$id.stderr"
    & $pwsh -NoProfile -NonInteractive -File $scriptPath @arguments > $out 2> $err
    $code=$LASTEXITCODE
    $actual=[IO.File]::ReadAllText($err)
    $passed=$code -ne 0 -and $actual.Contains($message,[StringComparison]::OrdinalIgnoreCase)
    $script:results+=@{test=$id;exit=$code;status=$(if($passed){'PASS'}else{'FAIL'});expected=$message}
}
$old='7f40f398ea216bc3dd3e8f3b181e1f9a3099bf32'
$wrong="$run-wrong"
Denial 'wrong-head-parent' $runner @('-Run',$wrong,'-ExpectedHead',$old) 'source HEAD differs'
$marker=Join-Path $root "$wrong/failure.txt"
$original=(Get-FileHash $marker).Hash
Denial 'refuse-existing-run' $runner @('-Run',$wrong,'-ExpectedHead',$Head) 'already exists'
if((Get-FileHash $marker).Hash -ne $original){throw 'prior evidence changed'}
Denial 'worker-closed-run' $runner @('-Run',$wrong,'-ExpectedHead',$Head,'-Worker') 'active-run'
Denial 'traversal' $runner @('-Run',"$run/..",'-ExpectedHead',$Head) 'ValidatePattern'
$childRun="$run-child"
$childDir=New-Item -Type Directory -Path (Join-Path $root $childRun)
$lease=[IO.FileStream]::new((Join-Path $childDir.FullName 'active-run'),'CreateNew','ReadWrite',([IO.FileShare]::Read -bor [IO.FileShare]::Delete),1,[IO.FileOptions]::DeleteOnClose)
try {
    foreach($role in @('Worker','Contender')){Denial "wrong-head-$role" $runner @('-Run',$childRun,'-ExpectedHead',$old,"-$role") 'source HEAD differs'}
} finally {$lease.Dispose()}
$alias="$run-alias"
$empty=New-Item -Type Directory -Path (Join-Path $dir 'alias-target')
$junction=New-Item -Type Junction -Path (Join-Path $root $alias) -Target $empty.FullName
try {
    Denial 'reparse-directory' $runner @('-Worker','-Run',$alias,'-ExpectedHead',$Head) 'evidence directory alias'
    if(@(Get-ChildItem -Force $empty.FullName).Count){throw 'alias target touched'}
} finally {$junction.Delete()}
$fixture=Join-Path $dir 'fixture'
$code=New-Item -Type Directory -Path (Join-Path $fixture 'Development/Review/B53_F06_R33') -Force
Get-ChildItem -File $source|Copy-Item -Destination $code.FullName
[IO.File]::AppendAllText((Join-Path $code.FullName 'ObservedRun.cs'),"// changed fixture")
$env:GIT_DIR=Join-Path $repo '.git';$env:GIT_WORK_TREE=$fixture
try {Denial 'source-drift' (Join-Path $code.FullName 'Run-Synthetic.ps1') @('-Run',"$run-drift",'-ExpectedHead',$Head) 'source differs from HEAD: ObservedRun.cs'}
finally {Remove-Item Env:GIT_DIR,Env:GIT_WORK_TREE}
$result=[ordered]@{head=$Head;scope='Synthetic runner denial paths only';results=$results}
$result|ConvertTo-Json -Depth 8|Set-Content (Join-Path $dir 'results.json')
$results|ForEach-Object {"$($_.test) $($_.status)"}
if($results.status -contains 'FAIL'){exit 1}
