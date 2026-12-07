param([Collections.IDictionary]$Request)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$observerHash='0d038ed4d891ba74ebbfe339e4064e505a0fae2054b2a857f0a04e08b878ca36'
$controllerHash='2a7616682a0ec1bd22e1e8588b2cbb7ab17e44c83c17a4f9a04b040998bdcd9f'
$scripts='E:\Code\Unity Hub\Code\CoupleJudge\Testing\Scripts'
function Read-ObserverBundle($request,$names) {
    if($null -eq $request.Exit -or $request.Exit -ne 0){throw 'observer measured a failed exit'}
    $text=[Text.UTF8Encoding]::new($false,$true).GetString([Convert]::FromBase64String($request.Evidence))
    $bundle=$text|ConvertFrom-Json -AsHashtable -Depth 32 -DateKind String
    if(($bundle.Binding|ConvertTo-Json -Compress -Depth 6) -cne ($request.Binding|ConvertTo-Json -Compress -Depth 6)){throw 'stale controller evidence'}
    if($bundle.Files.Count -ne $names.Count){throw 'incomplete evidence'}
    foreach($name in $names){if(!$bundle.Files.Contains($name)){throw 'missing named stream'}}
    return $bundle
}
$controller=Join-Path $scripts 'CJ_B53_INTEGRATION_RESUME_R3_2.ps1'
$observer=Join-Path $scripts 'CJ_B53_INTEGRATION_RESUME_R3_2_OBSERVER.ps1'
function Read-Pinned([string]$path,[string]$digest) {
    $raw=[IO.File]::ReadAllBytes($path)
    if([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($raw)) -ne $digest){throw 'archive identity'}
    return [Text.UTF8Encoding]::new($false,$true).GetString($raw)
}
$source=Read-Pinned $observer $observerHash
$controllerSource=Read-Pinned $controller $controllerHash
# Select exact sections of the hash-verified R3.2 Observer. Only this immutable
# text becomes code. Controller output and copied evidence remain data.
function Section([string]$first,[string]$after) {
    $start=if($first -ceq '$ObserverSourceSha256='){0}else{$source.IndexOf('$outerRun=$null;',[StringComparison]::Ordinal)}
    $i=$source.IndexOf($first,$start,[StringComparison]::Ordinal)
    $j=$source.IndexOf($after,$i+1,[StringComparison]::Ordinal)
    if($i -lt 0 -or $j -le $i){throw 'archived observer section missing'}
    [scriptblock]::Create($source.Substring($i,$j-$i))
}
$ExpectedObserverSha256=$observerHash
$ApprovedGovernanceMain=$Request.Governance
$ApprovedRegistryBlob=$Request.RegistryBlob
$ReviewReference="$($Request.Binding.Approval)/$($Request.Binding.Instance)/$($Request.Binding.Manifest)"
. (Section '$ObserverSourceSha256=' '$outerRun=$null;')
$match=[regex]::Match($controllerSource,'(?ms)^\$NativeCode=@''\n(.*?)\n''@(?=\n)')
if(!$match.Success){throw 'archive native helper absent'}
$NativeCode=$match.Groups[1].Value
Initialize-Native
try {
    if((Get-LockedHash $controller) -ne $controllerHash -or (Get-LockedHash $observer) -ne $observerHash){throw 'archive changed'}
    $pwsh=Join-Path $PSHOME 'pwsh.exe'
    if([Environment]::ProcessPath -ne $pwsh -or (Get-LockedHash $pwsh) -ne $PwshHashExpected){throw 'host changed'}
    $runs=Join-Path $ProjectRoot 'Testing\Runs'
    $outerRun=Join-Path $runs ("pr75-"+$Request.Role+"-"+$Request.Binding.Instance)
    New-OwnedDirectory $outerRun
    $names=@('CONTROLLER_REPORT.json','SOURCE.ps1','native-helper.cs','venv-probe.py','http-fail-closed.py','migration-synthetic.py')
    foreach($stem in (@(1..40|ForEach-Object {'git-{0:D3}' -f $_})+@('venv-probe','pip-check','http-fail-closed','migration-synthetic'))){
        $names+="$stem.stdout","$stem.stderr"
    }
    if($Request.Role -ceq 'controller'){
        . (Section '$envCopy=[Collections.Generic.Dictionary' '    $controllerReport=Join-Path')
        $files=[ordered]@{}
        $size=0L
        foreach($name in ($names+@('controller.stdout','controller.stderr'))){
            $dir=if($name -cin @('controller.stdout','controller.stderr')){$outerRun}else{$controllerRun}
            $f=Lock-File (Join-Path $dir $name)
            $size+=$f.Length
            if($size -gt 45MB){throw 'controller evidence limit'}
            $f.Position=0
            $raw=[byte[]]::new($f.Length)
            $f.ReadExactly($raw)
            $files[$name]=[Convert]::ToBase64String($raw)
        }
        $bundle=@{Binding=$Request.Binding;Record=$outerRecord;Files=$files}
        [Console]::Out.Write(($bundle|ConvertTo-Json -Depth 24 -Compress))
    } elseif($Request.Role -ceq 'observer'){
        $bundle=Read-ObserverBundle $Request ($names+@('controller.stdout','controller.stderr'))
        foreach($name in ($names+@('controller.stdout','controller.stderr'))){
            Save-NewBytes (Join-Path $outerRun $name) ([Convert]::FromBase64String($bundle.Files[$name]))
        }
        $actual=$Request.Exit
        $outerRecord=$bundle.Record
        . (Section '    Assert-CallEvidence $outerRecord' '    Lock-Directory $controllerRun')
        # R3.2 checks the original argument paths. Map its locked file reads to
        # this Observer's private immutable copies, without opening caller paths.
        foreach($name in $names){
            $HeldFiles.Add((Join-Path $controllerRun $name),(Lock-File (Join-Path $outerRun $name)))
        }
        . (Section '    $controllerReport=Join-Path' '    foreach($pair in @(@($controller,$SourceHash)')
        if($wr.r32_review_reference_owner_supplied -cne $ReviewReference){throw 'controller report from another execution'}
        . (Section '    $report=[ordered]@{status=' '    $reportHash=Publish-Report')
        $report.r33_binding=$Request.Binding
        $report.r33_evidence_sha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Convert]::FromBase64String($Request.Evidence)))
        [Console]::Out.Write(($report|ConvertTo-Json -Compress -Depth 24))
    } else {throw 'unknown role'}
} finally {Release-Locks}
