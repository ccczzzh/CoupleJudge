Write-Host "`e[48;2;0;105;148m`e[97m  CoupleJudge PR75 | 双源码树与 native-only 范围 · 合成测试  `e[0m"
#Requires -Version 7.6.10
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$candidate='0aba977789a7cc1e876374dd772050cd325e9daa'
$previous='9943a79c5e7f6e3d5eff962f7c5f081ff751d872'
$main='807d6df69375632bccd2276227f101aa5903aeff'
$branch='ai/windows/b53-f06-r33'
$project='E:\Code\Unity Hub\Code\CoupleJudge'
$repo=Join-Path $project 'Development/R33Candidate'
$folder='Development/Review/B53_F06_R33'
$runs=Join-Path $project 'Testing/Runs'
$git='D:\Program Files\Git\cmd\git.exe'
$pwsh='C:\Program Files\PowerShell\7\pwsh.exe'
$gitArgs=@('--no-replace-objects','-c',"safe.directory=$($repo.Replace('\','/'))",'-C',$repo)
$ids=@(1,2,3,4,15,16,18,19,20,23,28,29)
$out=$null;$runDir=$null;$runnerExit=$null
function Check($ok,[string]$message){if(!$ok){throw $message}}
function Git([string[]]$argv){$value=& $git @gitArgs @argv;if($LASTEXITCODE){throw "git $($argv[0]) failed: $LASTEXITCODE"};return $value}
function SaveJson($obj,[string]$name){[IO.File]::WriteAllText((Join-Path $out $name),($obj|ConvertTo-Json -Depth 12))}
try {
    Check ($PSVersionTable.PSVersion.ToString() -ceq '7.6.10') '需要 PowerShell 7.6.10'
    Check ((Get-FileHash $git).Hash -ceq 'C470D205517C7A53CECA321DF16A6E4549FCD52B576AB4D09536D36F26FDA5A9') 'Git 指纹不符'
    Check ((Get-FileHash $pwsh).Hash -ceq 'E94166ED9F376559C1359BAFB08BC49E463A494C330F67644EC1D9F1FFEB5EE5') 'PowerShell 指纹不符'
    Check ((Git @('rev-parse','HEAD')) -ceq $candidate -and (Git @('branch','--show-current')) -ceq $branch) '候选身份变化'
    Check (@(Git @('status','--porcelain')).Count -eq 0) '已有未提交修改'
    $refs=@(Git @('ls-remote','--heads','https://github.com/ccczzzh/CoupleJudge.git','main',$branch))
    Check (($refs -ccontains "$main`trefs/heads/main") -and ($refs -ccontains "$previous`trefs/heads/$branch")) '远端治理或单写者分支已变化'
    $ancestor=[IO.DirectoryInfo]::new($runs)
    while($null -ne $ancestor){
        Check ($ancestor.Exists -and !($ancestor.Attributes -band [IO.FileAttributes]::ReparsePoint)) "证据路径异常 $ancestor"
        $ancestor=$ancestor.Parent
    }
    $suffix=[Guid]::NewGuid().ToString('N').Substring(0,16)
    $out=(New-Item -Type Directory (Join-Path $runs "pr75-delivery-$suffix")).FullName
    $run="pr75-isolated-$suffix"
    $runDir=Join-Path $runs $run
    Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $out 'runner-source.ps1')
    $gitTree=Git @('rev-parse',"${candidate}^{tree}")
    $govTree=& $git --no-replace-objects -C $project rev-parse "${main}^{tree}"
    Check ($LASTEXITCODE -eq 0 -and $govTree -ceq '61ea83aa340ea52a8a5ec3c9c4641d1ad69521b4') '治理树不符'
    Check ($gitTree -ceq 'fc237d8f433724bfaac42c73e249e8e8206e5d7e') '技术树不符'
    $runner=Join-Path $repo "$folder/Run-Synthetic.ps1"
    $invoke=@('-NoProfile','-NonInteractive','-File',$runner,'-Run',$run,'-ExpectedHead',$candidate,'-Cases',($ids -join ','))
    SaveJson ([ordered]@{started=[DateTimeOffset]::UtcNow;candidate=$candidate;candidateTree=$gitTree;
        governance=$main;governanceTree=$govTree;previous=$previous;refs=$refs;host=$pwsh;arguments=$invoke;runDirectory=$runDir}) 'inputs.json'
    & $git @gitArgs diff --full-index --binary $previous $candidate > (Join-Path $out 'increment.patch')
    Check ($LASTEXITCODE -eq 0) '保存差异失败'
    $changed=@(Git @('diff','--name-only',$previous,$candidate))
    $fingerprints=foreach($file in $changed){
        $blob=Git @('rev-parse',"${candidate}:$file")
        $path=Join-Path $repo $file
        Check ((Git @('hash-object','--no-filters','--',$path)) -ceq $blob) "候选工作文件不符 $file"
        [ordered]@{path=$file;blob=$blob;sha256=(Get-FileHash $path).Hash}
    }
    SaveJson $fingerprints 'changed-sources.json'
    # Preserve exact governance blobs and provenance from the approved main,
    # including files that do not exist in the historical technical checkout.
    $release=[IO.File]::ReadAllText((Join-Path $repo "$folder/Release.cs"))
    $set=[regex]::Match($release,'(?s)string\[\] GovernanceFiles = \{(.*?)\};')
    Check $set.Success '未找到治理路径集合'
    $governance=foreach($match in [regex]::Matches($set.Groups[1].Value,'"([^"]+)"')){
        $name=$match.Groups[1].Value
        $blob=& $git --no-replace-objects -C $project rev-parse "${main}:$name"
        Check ($LASTEXITCODE -eq 0 -and $blob -cmatch '^[0-9a-f]{40}$') "缺失治理对象 $name"
        $saved=Join-Path $out "governance/$name"
        $null=[IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($saved))
        & $git --no-replace-objects -C $project cat-file blob $blob > $saved
        Check ($LASTEXITCODE -eq 0 -and (Git @('hash-object','--no-filters','--',$saved)) -ceq $blob) "治理原始字节不符 $name"
        [ordered]@{path=$name;blob=$blob;sha256=(Get-FileHash $saved).Hash}
    }
    Check (@($governance).Count -eq 14) '治理文件集合不完整'
    SaveJson $governance 'governance-fingerprints.json'
    & $pwsh @invoke > (Join-Path $out 'stdout.txt') 2> (Join-Path $out 'stderr.txt')
    $runnerExit=$LASTEXITCODE
    [IO.File]::WriteAllText((Join-Path $out 'exit.txt'),[string]$runnerExit)
    Check ($runnerExit -eq 0) "合成 Runner 退出 $runnerExit"
    $results=Get-Content -Raw -LiteralPath (Join-Path $runDir 'results.json')|ConvertFrom-Json -AsHashtable
    Check ($results.expectedHead -ceq $candidate -and $results.head -ceq $candidate -and
        $results.compile.success -and $results.exit -eq 0 -and ($results.results.id -join ',') -ceq ($ids -join ',') -and
        @($results.results|Where-Object status -cne 'PASS').Count -eq 0) '实际结果与请求用例不符'
    $statement=Get-Content -Raw -LiteralPath (Join-Path $runDir 'build-a/statement.json')|ConvertFrom-Json -AsHashtable
    Check ($statement.Candidate -ceq $candidate -and $statement.Tree -ceq $gitTree) '构建声明身份不符'
    $records=@(Get-ChildItem -LiteralPath $runDir -Directory | Where-Object Name -Match '^[0-9a-f]{32}$' |
        ForEach-Object {Join-Path $_.FullName 'native-report.json'}|Where-Object {[IO.File]::Exists($_)})
    Check ($records.Count -eq 1) '缺失或重复 native-only 合成报告'
    $observation=Get-Content -Raw -LiteralPath $records[0]|ConvertFrom-Json -AsHashtable
    Check ($observation.scope -ceq 'B53/F06/R33/native-only' -and $observation.business_acceptance -ceq 'NOT_EXECUTED' -and
        $observation.full_integration -ceq 'BLOCKED' -and $observation.release_gate -ceq 'V1_NO_GO') '合成报告范围不符'
    $files=@((Join-Path $out 'inputs.json'),(Join-Path $out 'increment.patch'),(Join-Path $out 'stdout.txt'),(Join-Path $out 'stderr.txt'),
        (Join-Path $out 'exit.txt'),(Join-Path $runDir 'results.json'),(Join-Path $runDir 'compile.json'),(Join-Path $runDir 'build-a/statement.json'))
    $files+=@(Get-ChildItem -LiteralPath ([IO.Path]::GetDirectoryName($records[0])) -File|ForEach-Object FullName)
    $hashes=foreach($path in $files){[ordered]@{path=$path;sha256=(Get-FileHash -LiteralPath $path).Hash}}
    SaveJson $hashes 'evidence-sha256.json'
    $status=[ordered]@{status='READY_FOR_PR75_REVIEW_DELIVERY';head=$candidate;tests=$ids.Count;runnerExit=$runnerExit;
        evidence=$out;syntheticRun=$runDir;resultsSha256=(Get-FileHash (Join-Path $runDir 'results.json')).Hash;
        windowsNativeValidation='NOT_EXECUTED'}
    SaveJson $status 'return.json'
    $status|ConvertTo-Json -Compress
    exit 0
} catch {
    $status=[ordered]@{status='FAIL';head=$candidate;message=$_.Exception.Message;line=$_.InvocationInfo.ScriptLineNumber;
        evidence=$out;syntheticRun=$runDir;runnerExit=$runnerExit}
    if($out){SaveJson $status 'failure.json'}
    [Console]::Error.WriteLine(($status|ConvertTo-Json -Compress))
    exit 1
}
